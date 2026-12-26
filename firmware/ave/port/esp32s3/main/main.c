/* SPDX-License-Identifier: MIT */
/**
 * Ave on an ESP32-S3: UART1 to the ARIS module, UART2 to the autopilot, UART0 to the camera computer, one wire to the charge board, USB to configure it.
 *
 * The configuration is the same text as on a computer, kept in flash. Over USB, a line each:
 *   conf          begins; then the lines of the file; then a line with only a dot. It is checked, saved, and Ave restarts
 *   show          prints it
 *   time SECONDS  the time of day (Unix): the nest gives it to a drone without GNSS
 * It never changes with the drone armed.
 *
 * The camera computer has a port of its own, 115200 and 3.3 V, and only three things pass there: `alert ...` and `eyes ...` come in, `pose ...` goes out,
 * as in port/host/main.c. It is never on the USB: from there it could change the configuration, restart this board or feed it.
 * Whatever it does, or if it has no power, the radio, the orders and the way home go on.
 */
#include "../../../core/ave.h"
#include "../../pulses.h"
#include "driver/gpio.h"
#include "driver/rmt_rx.h"
#include "driver/uart.h"
#include "driver/usb_serial_jtag.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_rom_sys.h"
#include "esp_system.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"
#include <stdlib.h>
#include <string.h>

#define ARIS_UART UART_NUM_1
#define MAV_UART  UART_NUM_2
#define EYES_UART UART_NUM_0
#define EYES_BYTES 512                  /* at most in each turn: a computer gone mad cannot keep us here */
#define TEXT_MAX  3900                  /* a string of NVS cannot be longer than 4000 */

static const char *TAG = "ave";
static ave_t ave;
static char text[TEXT_MAX + 1], line[2500];      /* a line holds a whole no-fly zone */
static size_t text_n, line_n;
static bool running, writing, too_long;

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

/* Both ports have a buffer for sending: these do not wait, except if the other side does not listen at all */
static void w_aris(void *c, const uint8_t *p, size_t n) { (void)c; uart_write_bytes(ARIS_UART, p, n); }
static void w_mav(void *c, const uint8_t *p, size_t n) { (void)c; uart_write_bytes(MAV_UART, p, n); }
static uint32_t w_random(void *c) { (void)c; return esp_random(); }
static void w_log(void *c, const char *t) { (void)c; ESP_LOGW(TAG, "%s", t); }
static void w_signal(void *c, uint8_t bits, uint8_t message)
{
    (void)c;
    (void)message;                      /* the recorded messages of the speaker: when there is a board with one */
    if (CONFIG_AVE_LIGHT_PIN >= 0) gpio_set_level(CONFIG_AVE_LIGHT_PIN, bits & 1);
}
/* 0.8 KB a second in a port of 11: its buffer never fills, listens somebody or not */
static void w_pose(void *c, const char *t)
{
    (void)c;
    char b[132];
    int n = snprintf(b, sizeof b, "%s\n", t);
    if (ave.cfg.eyes && CONFIG_AVE_EYES_TX >= 0 && n > 0 && n < (int)sizeof b) uart_write_bytes(EYES_UART, b, (size_t)n);
}

static void hear_eyes(uint8_t *b)
{
    static char l[128];
    static size_t n;
    static bool cut;
    int k = uart_read_bytes(EYES_UART, b, EYES_BYTES, 0);
    for (int i = 0; i < k; i++) {
        if (b[i] == '\n' || b[i] == '\r') {
            l[n] = 0;
            if (n && !cut && !ave_alert_line(&ave, l)) ave_eyes_line(&ave, l);          /* what is neither is thrown away, without an answer */
            n = 0;
            cut = false;
        } else if (n < sizeof l - 1) l[n++] = (char)b[i];
        else cut = true;
    }
}

/* ---- the charge board: 9600 baud on one wire that both ends pull down. There is no serial port left, so the pulse unit measures it ---- */

#define CHARGE_PIN    CONFIG_AVE_CHARGE_PIN
#define CHARGE_BIT_US 104
#define PULSES        512               /* a line of the board has 230 at most */

static rmt_channel_handle_t charge_rx;
static DMA_ATTR rmt_symbol_word_t charge_got[PULSES];
static volatile size_t charge_n;        /* pulses that wait for the loop. 0: it is listening */

static bool on_pulses(rmt_channel_handle_t ch, const rmt_rx_done_event_data_t *e, void *c)
{
    (void)ch;
    (void)c;
    charge_n = e->num_symbols ? e->num_symbols : 1;
    return false;
}
static void charge_listen(void)
{
    const rmt_receive_config_t r = { .signal_range_min_ns = 2000, .signal_range_max_ns = 5000000 };     /* 5 ms without a change: it has finished */
    charge_n = 0;
    if (rmt_receive(charge_rx, charge_got, sizeof charge_got, &r) != ESP_OK) charge_n = 0;
}
static void charge_open(void)
{
    const rmt_rx_channel_config_t c = { .gpio_num = CHARGE_PIN, .clk_src = RMT_CLK_SRC_DEFAULT, .resolution_hz = 1000000, .mem_block_symbols = PULSES, .flags.with_dma = true };
    const rmt_rx_event_callbacks_t on = { .on_recv_done = on_pulses };
    ESP_ERROR_CHECK(rmt_new_rx_channel(&c, &charge_rx));
    ESP_ERROR_CHECK(rmt_rx_register_event_callbacks(charge_rx, &on, NULL));
    gpio_set_level(CHARGE_PIN, 1);
    gpio_set_pull_mode(CHARGE_PIN, GPIO_PULLUP_ONLY);
    gpio_set_direction(CHARGE_PIN, GPIO_MODE_INPUT_OUTPUT_OD);
    ESP_ERROR_CHECK(rmt_enable(charge_rx));
    charge_listen();
}
static void on_charge_byte(void *c, char b)
{
    static pulses_line_t l;
    (void)c;
    if (pulses_line(&l, b)) ave_charge_line(&ave, l.text);
}
static void charge_hear(void)
{
    const size_t n = charge_n;
    pulses_t p = { 0 };
    if (!n) return;
    for (size_t i = 0; i < n && i < PULSES; i++) {
        const rmt_symbol_word_t w = charge_got[i];
        pulses_in(&p, w.level0, w.duration0, CHARGE_BIT_US, on_charge_byte, NULL);
        if (!w.duration0) break;
        pulses_in(&p, w.level1, w.duration1, CHARGE_BIT_US, on_charge_byte, NULL);
        if (!w.duration1) break;
    }
    charge_listen();
}
/* One letter, 1 ms, bit by bit. If something interrupts it and it comes out wrong, the board ignores it, and Ave says it again in a second */
static void w_charge(void *c, char letter)
{
    (void)c;
    if (CHARGE_PIN < 0) return;
    for (int i = 0, bits = pulses_bits(letter); i < 10; i++, bits >>= 1) { gpio_set_level(CHARGE_PIN, bits & 1); esp_rom_delay_us(CHARGE_BIT_US); }
}
/* One load switch feeds the GNSS and the remote ID. The camera and the Wi-Fi of the board itself have no program yet: it has to look at ave.resting */
static void w_rest(void *c, bool sleeps)
{
    (void)c;
    if (CONFIG_AVE_REST_PIN >= 0) gpio_set_level(CONFIG_AVE_REST_PIN, !sleeps);
}
static const ave_ops_t ops = { w_aris, w_mav, w_random, w_signal, w_log, w_pose, w_charge, w_rest };

static void open_uart(uart_port_t u, int baud, int tx, int rx)
{
    const uart_config_t c = { .baud_rate = baud, .data_bits = UART_DATA_8_BITS, .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1, .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT };
    ESP_ERROR_CHECK(uart_driver_install(u, 8192, 2048, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(u, &c));
    ESP_ERROR_CHECK(uart_set_pin(u, tx, rx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
}

static void say(const char *s) { usb_serial_jtag_write_bytes(s, strlen(s), pdMS_TO_TICKS(20)); usb_serial_jtag_write_bytes("\r\n", 2, pdMS_TO_TICKS(20)); }

static bool load(void)
{
    nvs_handle_t h;
    size_t n = sizeof text;
    if (nvs_open("ave", NVS_READONLY, &h) != ESP_OK) return false;
    bool ok = nvs_get_str(h, "conf", text, &n) == ESP_OK;
    nvs_close(h);
    return ok;
}

static bool save(void)
{
    nvs_handle_t h;
    if (nvs_open("ave", NVS_READWRITE, &h) != ESP_OK) return false;
    bool ok = nvs_set_str(h, "conf", text) == ESP_OK && nvs_commit(h) == ESP_OK;
    nvs_close(h);
    return ok;
}

static void on_line(void)
{
    static ave_cfg_t cfg;
    static ave_t trial;                 /* in static memory: it is too big for a stack */
    if (writing) {
        if (strcmp(line, ".")) {
            if (text_n + line_n + 1 > TEXT_MAX) too_long = true;
            else { memcpy(text + text_n, line, line_n); text_n += line_n; text[text_n++] = '\n'; }
            return;
        }
        writing = false;
        text[text_n] = 0;
        int bad = too_long ? -1 : ave_conf(&cfg, text);
        char m[64];
        if (bad) { snprintf(m, sizeof m, bad < 0 ? "error: too long" : "error: line %d not understood", bad); say(m); return; }
        if (!ave_init(&trial, &cfg, &ops, NULL, 0)) { say("error: not safe to fly with this"); return; }
        if (!save()) { say("error: the flash does not take it"); return; }
        say("saved, it restarts");
        vTaskDelay(pdMS_TO_TICKS(200));
        esp_restart();
    }
    if (!strcmp(line, "conf")) {
        if (running && ave.armed) { say("error: it is armed"); return; }
        writing = true;
        too_long = false;
        text_n = 0;
        say("ready");
    } else if (!strcmp(line, "show")) say(load() ? text : "error: nothing saved");
    else if (!strncmp(line, "time ", 5) && running) { ave_set_time(&ave, (uint32_t)strtoul(line + 5, NULL, 10), now_ms()); say(ave.has_time ? "ok" : "error: not a time"); }
    else say("conf, show, time SECONDS");
}

void app_main(void)
{
    static ave_cfg_t cfg;
    static uint8_t b[1024];
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) { ESP_ERROR_CHECK(nvs_flash_erase()); e = nvs_flash_init(); }
    ESP_ERROR_CHECK(e);
    usb_serial_jtag_driver_config_t usb = { .tx_buffer_size = 1024, .rx_buffer_size = 1024 };
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
    open_uart(ARIS_UART, 115200, CONFIG_AVE_ARIS_TX, CONFIG_AVE_ARIS_RX);
    open_uart(MAV_UART, CONFIG_AVE_MAV_BAUD, CONFIG_AVE_MAV_TX, CONFIG_AVE_MAV_RX);
    if (CONFIG_AVE_EYES_TX >= 0) open_uart(EYES_UART, 115200, CONFIG_AVE_EYES_TX, CONFIG_AVE_EYES_RX);
    if (CHARGE_PIN >= 0) charge_open();
    if (CONFIG_AVE_REST_PIN >= 0) { gpio_set_level(CONFIG_AVE_REST_PIN, 1); gpio_set_direction(CONFIG_AVE_REST_PIN, GPIO_MODE_OUTPUT); }
    if (CONFIG_AVE_LIGHT_PIN >= 0) gpio_set_direction(CONFIG_AVE_LIGHT_PIN, GPIO_MODE_OUTPUT);

    running = load() && ave_conf(&cfg, text) == 0 && ave_init(&ave, &cfg, &ops, NULL, now_ms());
    if (!running) ESP_LOGE(TAG, "no good configuration: it obeys nobody until there is one");
    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));                /* if this loop stops, the board restarts and the autopilot goes on */

    for (;;) {
        int n;
        esp_task_wdt_reset();
        while ((n = uart_read_bytes(ARIS_UART, b, sizeof b, 0)) > 0) if (running) ave_aris_rx(&ave, b, (size_t)n, now_ms());
        for (int k = 0; k < 8 && (n = uart_read_bytes(MAV_UART, b, sizeof b, 0)) > 0; k++) if (running) ave_mav_rx(&ave, b, (size_t)n, now_ms());
        if (running && CONFIG_AVE_EYES_TX >= 0) hear_eyes(b);
        if (running && CHARGE_PIN >= 0) charge_hear();
        if (running) ave_tick(&ave, now_ms());
        n = usb_serial_jtag_read_bytes(b, 64, 0);
        for (int i = 0; i < n; i++) {
            if (b[i] == '\n' || b[i] == '\r') { line[line_n] = 0; if (line_n) on_line(); line_n = 0; }
            else if (line_n < sizeof line - 1) line[line_n++] = (char)b[i];
            else too_long = true;                       /* a zone that is cut would be another zone */
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
}
