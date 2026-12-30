/* SPDX-License-Identifier: MIT */
/**
 * The controller of a Nest: ESP32-S3, spec/NEST.md. COMPILED, NEVER RUN: there is no board yet.
 *
 * Core 1 has only the safety loop: every millisecond it reads everything, asks nest_step() what to do, sends the orders and moves the beat. Nothing there waits
 * for anybody. **No timer and no interrupt moves the beat**: if the loop stops, the strip board is dark in 82 ms. Core 0 has the network and the USB.
 *
 * Over USB, a line each:
 *   conf          begins; then the lines of the file; then a line with only a dot. It is checked, everything goes dark, it is saved, and the Nest restarts
 *   show          prints it, without the token
 */
#include "../../../core/xy6020.h"
#include "port.h"
#include "driver/usb_serial_jtag.h"
#include "esp_log.h"
#include "esp_random.h"
#include "esp_system.h"
#include "esp_task_wdt.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"
#include <string.h>

#define TEXT_MAX 3900                   /* a string of NVS cannot be longer than 4000 */
static const char *TAG = "nest";
static nest_t nest;
static nest_cfg_t cfg;
static xy6020_t charger;
static line_t shell_line;
static char text[TEXT_MAX + 1], ca[TEXT_MAX + 64], line[200];
static size_t text_n, line_n;
static bool writing, too_long;
static volatile bool stop;              /* the USB asks the loop to end, with everything off */

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

static void o_aris(void *c, const uint8_t *p, size_t n) { (void)c; board_radio_write(p, n); }
static void o_server(void *c, const char *t) { (void)c; net_say(t); }
static uint32_t o_random(void *c) { (void)c; return esp_random(); }
static void o_log(void *c, const char *t) { (void)c; ESP_LOGW(TAG, "%s", t); }
static const nest_ops_t OPS = { o_aris, o_server, o_random, o_log };

static void safety(void *a)
{
    (void)a;
    static uint8_t b[256];
    static nest_in_t in;
    static nest_out_t out;
    static net_line_t l;
    TickType_t at = xTaskGetTickCount();
    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    in.echo = true;
    while (!stop) {
        int n;
        esp_task_wdt_reset();
        in.now = now_ms();
        for (int k = 0; k < 4 && (n = board_radio_read(b, sizeof b)) > 0; k++) nest_aris_rx(&nest, b, (size_t)n);
        if ((n = board_charger_read(b, sizeof b)) > 0) xy6020_rx(&charger, b, (size_t)n, in.now);
        if (net_hear(&l)) nest_server(&nest, l.text, strlen(l.text));
        board_read(&in);
        if (xy6020_step(&charger, in.fed && out.feed_a, in.now, b)) board_charger_write(b, 8);
        in.charger_ok = xy6020_ok(&charger, in.now);
        in.charger_ma = charger.ma;
        in.online = net_online();
        if ((n = board_shell_read(b, sizeof b)) > 0) line_rx(&shell_line, b, (size_t)n, in.now);
        if ((n = (int)line_step(&shell_line, (uint8_t)((out.shell_open ? LINE_OPEN : 0) | (out.shell_still ? LINE_STILL : 0) | (out.mains ? LINE_MAINS : 0)), in.now, b)) > 0) board_shell_write(b, (size_t)n);
        in.shell = line_state(&shell_line, cfg.shell, in.now);
        nest_step(&nest, &in, &out);
        charger.set_mv = out.mv;
        charger.set_ma = out.ma;
        in.echo = board_orders(out.orders);
        board_lines(&out);
        xTaskDelayUntil(&at, 1);
    }
    out = (nest_out_t){ .beat = out.beat };
    board_orders(0);
    board_lines(&out);
    esp_task_wdt_delete(NULL);
    vTaskDelete(NULL);
}

static void say(const char *s) { usb_serial_jtag_write_bytes(s, strlen(s), pdMS_TO_TICKS(20)); usb_serial_jtag_write_bytes("\r\n", 2, pdMS_TO_TICKS(20)); }

static bool load(void)
{
    nvs_handle_t h;
    size_t n = sizeof text;
    if (nvs_open("nest", NVS_READONLY, &h) != ESP_OK) return false;
    const bool ok = nvs_get_str(h, "conf", text, &n) == ESP_OK;
    nvs_close(h);
    return ok;
}
static bool save(void)
{
    nvs_handle_t h;
    if (nvs_open("nest", NVS_READWRITE, &h) != ESP_OK) return false;
    const bool ok = nvs_set_str(h, "conf", text) == ESP_OK && nvs_commit(h) == ESP_OK;
    nvs_close(h);
    return ok;
}
/* The lines "ca = ..." together are a certificate */
static const char *certificate(void)
{
    size_t n = 0;
    for (const char *p = text; *p;) {
        const size_t k = strcspn(p, "\n");
        if (!strncmp(p, "ca = ", 5)) { memcpy(ca + n, p + 5, k - 5); n += k - 5; ca[n++] = '\n'; }
        p += k + (p[k] == '\n');
    }
    ca[n] = 0;
    return n ? ca : NULL;
}

static void on_line(void)
{
    static nest_cfg_t trial;
    if (writing) {
        if (strcmp(line, ".")) {
            if (text_n + line_n + 1 > TEXT_MAX) too_long = true;
            else { memcpy(text + text_n, line, line_n); text_n += line_n; text[text_n++] = '\n'; }
            return;
        }
        writing = false;
        text[text_n] = 0;
        const int bad = nest_conf(&trial, text);
        char m[64];
        if (too_long) { say("error: too long"); return; }
        if (bad) { snprintf(m, sizeof m, bad < 0 ? "error: something is missing" : "error: line %d not understood", bad); say(m); return; }
        stop = true;                    /* the flash stops both cores while it writes: first everything off */
        vTaskDelay(pdMS_TO_TICKS(200));
        say(save() ? "saved, it restarts" : "error: the flash does not take it");
        vTaskDelay(pdMS_TO_TICKS(200));
        esp_restart();
    }
    if (!strcmp(line, "conf")) { writing = true; too_long = false; text_n = 0; say("ready"); }
    else if (!strcmp(line, "show")) {
        if (!load()) { say("error: nothing saved"); return; }
        for (char *p = text, *e; *p; p = e) {
            e = p + strcspn(p, "\n");
            if (*e) *e++ = 0;
            say(strncmp(p, "token", 5) ? p : "token = (hidden)");
        }
    } else say("conf, show");
}

void app_main(void)
{
    board_open();
    esp_err_t e = nvs_flash_init();
    if (e == ESP_ERR_NVS_NO_FREE_PAGES || e == ESP_ERR_NVS_NEW_VERSION_FOUND) { ESP_ERROR_CHECK(nvs_flash_erase()); e = nvs_flash_init(); }
    ESP_ERROR_CHECK(e);
    usb_serial_jtag_driver_config_t usb = { .tx_buffer_size = 1024, .rx_buffer_size = 1024 };
    ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
    if (load() && nest_conf(&cfg, text) == 0 && nest_init(&nest, &cfg, &OPS, NULL, now_ms())) {
        xy6020_init(&charger, cfg.big ? 15000 : 8500, now_ms());
        line_init(&shell_line, now_ms());
        net_start(&cfg, certificate());
        xTaskCreatePinnedToCore(safety, "safety", 8192, NULL, configMAX_PRIORITIES - 2, NULL, 1);
    } else ESP_LOGE(TAG, "no good configuration: everything stays off until there is one");
    for (;;) {
        uint8_t b[64];
        const int n = usb_serial_jtag_read_bytes(b, sizeof b, pdMS_TO_TICKS(50));
        for (int i = 0; i < n; i++) {
            if (b[i] == '\n' || b[i] == '\r') { line[line_n] = 0; if (line_n) on_line(); line_n = 0; }
            else if (line_n < sizeof line - 1) line[line_n++] = (char)b[i];
            else too_long = true;
        }
    }
}
