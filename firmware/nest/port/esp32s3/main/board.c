/* SPDX-License-Identifier: MIT */
/* Strip board, charger switch, radio and charger. COMPILED, NEVER RUN: there is no board yet */
#include "port.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "driver/uart.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_check.h"
#include "esp_rom_gpio.h"
#include "esp_rom_sys.h"
#include "soc/gpio_sig_map.h"
#include <math.h>
#include <string.h>

enum { SCK = 12, MOSI = 11, MISO = 13, LATCH = 21, BEAT = 8, CHAIN = 7, GOOD = 6, FEED_A = 15, FEED_B = 47, MID = 48, FED = 44, GREEN = 41, AMBER = 42,
       RADIO_TX = 17, RADIO_RX = 18, RADIO_RST = 16, CHARGER_TX = 4, CHARGER_RX = 5, SHELL = 43 };
static const int CS[3] = { 10, 9, 14 };
#define RADIO   UART_NUM_1
#define CHARGER UART_NUM_2
#define SHELL_LINE UART_NUM_0          /* the console is the USB */

static spi_device_handle_t strips;
static adc_oneshot_unit_handle_t adc;
static adc_cali_handle_t cali;

static void open_uart(uart_port_t u, int tx, int rx, int baud)
{
    const uart_config_t c = { .baud_rate = baud, .data_bits = UART_DATA_8_BITS, .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1, .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT };
    ESP_ERROR_CHECK(uart_driver_install(u, 4096, 1024, 0, NULL, 0));
    ESP_ERROR_CHECK(uart_param_config(u, &c));
    ESP_ERROR_CHECK(uart_set_pin(u, tx, rx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
}
static void output(int pin, int level) { gpio_reset_pin(pin); gpio_set_level(pin, level); gpio_set_direction(pin, GPIO_MODE_OUTPUT); }
static void input(int pin) { gpio_reset_pin(pin); gpio_set_direction(pin, GPIO_MODE_INPUT); gpio_set_pull_mode(pin, GPIO_FLOATING); }

void board_open(void)
{
    static const int OFF[] = { FEED_A, FEED_B, BEAT, LATCH, GREEN, AMBER };
    for (size_t i = 0; i < sizeof OFF / sizeof *OFF; i++) output(OFF[i], 0);
    for (int i = 0; i < 3; i++) output(CS[i], 1);
    input(CHAIN); input(GOOD); input(MID); input(FED);
    /* The converters want SCK at 1 when it rests, and both they and the registers read on its rising edge */
    const spi_bus_config_t bus = { .mosi_io_num = MOSI, .miso_io_num = MISO, .sclk_io_num = SCK, .quadwp_io_num = -1, .quadhd_io_num = -1, .flags = SPICOMMON_BUSFLAG_GPIO_PINS };
    const spi_device_interface_config_t dev = { .clock_speed_hz = 8000000, .mode = 3, .spics_io_num = -1, .queue_size = 1 };
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_DISABLED));
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &strips));
    ESP_ERROR_CHECK(spi_device_acquire_bus(strips, portMAX_DELAY));
    const adc_oneshot_unit_init_cfg_t unit = { .unit_id = ADC_UNIT_1 };
    const adc_oneshot_chan_cfg_t chan = { .atten = ADC_ATTEN_DB_11, .bitwidth = ADC_BITWIDTH_DEFAULT };         /* named 12 dB in newer versions */
    const adc_cali_curve_fitting_config_t curve = { .unit_id = ADC_UNIT_1, .atten = ADC_ATTEN_DB_11, .bitwidth = ADC_BITWIDTH_DEFAULT };
    ESP_ERROR_CHECK(adc_oneshot_new_unit(&unit, &adc));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, ADC_CHANNEL_0, &chan));
    ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, ADC_CHANNEL_1, &chan));
    if (adc_cali_create_scheme_curve_fitting(&curve, &cali) != ESP_OK) cali = NULL;     /* then the 36 V read 0, and that is a fault */
    open_uart(RADIO, RADIO_TX, RADIO_RX, 115200);
    open_uart(CHARGER, CHARGER_TX, CHARGER_RX, 115200);
    /* One wire for both ways: the pin only pulls down, and the receiver hears the same pin */
    open_uart(SHELL_LINE, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE, 9600);
    gpio_reset_pin(SHELL);
    gpio_set_level(SHELL, 1);
    gpio_set_direction(SHELL, GPIO_MODE_INPUT_OUTPUT_OD);
    esp_rom_gpio_connect_out_signal(SHELL, U0TXD_OUT_IDX, false, false);
    esp_rom_gpio_connect_in_signal(SHELL, U0RXD_IN_IDX, false);
    gpio_reset_pin(RADIO_RST);          /* it only pulls down: the radio has its own resistor */
    gpio_set_level(RADIO_RST, 0);
    gpio_set_direction(RADIO_RST, GPIO_MODE_OUTPUT_OD);
    vTaskDelay(pdMS_TO_TICKS(20));
    gpio_set_level(RADIO_RST, 1);
}

static bool exchange(const uint8_t *out, uint8_t *in, size_t n)
{
    spi_transaction_t t = { .length = 8 * n, .tx_buffer = out, .rx_buffer = in };
    return spi_device_polling_transmit(strips, &t) == ESP_OK;
}

static int milli(adc_channel_t c)
{
    int raw = 0, mv = 0;
    if (!cali || adc_oneshot_read(adc, c, &raw) != ESP_OK || adc_cali_raw_to_voltage(cali, raw, &mv) != ESP_OK) return 0;
    return mv;
}

void board_read(nest_in_t *in)
{
    /* Each word brings the reading of the input that the word before asked for. Nine words for eight inputs */
    static const uint8_t ASK[18] = { 0 << 3, 0, 1 << 3, 0, 2 << 3, 0, 3 << 3, 0, 4 << 3, 0, 5 << 3, 0, 6 << 3, 0, 7 << 3, 0, 0, 0 };
    uint8_t got[18];
    for (int k = 0; k < 3; k++) {
        gpio_set_level(CS[k], 0);
        const bool ok = exchange(ASK, got, sizeof got);
        gpio_set_level(CS[k], 1);
        for (int i = 0; i < 8; i++) in->adc[8 * k + i] = ok ? (uint16_t)((got[2 * i + 2] & 15) << 8 | got[2 * i + 3]) : 0;
    }
    in->good = gpio_get_level(GOOD);
    in->mid = !gpio_get_level(MID);
    in->fed = !gpio_get_level(FED);
    static unsigned turn;
    static int supply = 0, board = 1650;
    if (turn++ % 10 == 0) supply = milli(ADC_CHANNEL_1);        /* 0.05 ms each */
    else if (turn % 100 == 5) board = milli(ADC_CHANNEL_0);
    const int mv = supply * 1482 / 100;
    in->supply_mv = (uint16_t)(mv > 65535 ? 65535 : mv);
    if (board < 30 || board > 3270) in->board_c = 125;          /* no thermistor: as if it burned */
    else in->board_c = (int16_t)lroundf(1 / (1 / 298.15f + logf((float)board / (float)(3300 - board)) / 3380) - 273.15f);
}

bool board_orders(uint32_t orders)
{
    const uint8_t w[4] = { (uint8_t)(orders >> 24), (uint8_t)(orders >> 16), (uint8_t)(orders >> 8), (uint8_t)orders };
    uint8_t back[4] = { 0 };
    bool ok = exchange(w, back, 4);
    esp_rom_gpio_connect_in_signal(CHAIN, FSPIQ_IN_IDX, false);         /* for these 32 bits, what comes in is the end of the registers */
    ok = exchange(w, back, 4) && ok;
    esp_rom_gpio_connect_in_signal(MISO, FSPIQ_IN_IDX, false);
    if (!ok || memcmp(w, back, 4)) return false;                        /* the old orders stay, and with no beat they end */
    gpio_set_level(LATCH, 1);
    esp_rom_delay_us(1);
    gpio_set_level(LATCH, 0);
    return true;
}

void board_lines(const nest_out_t *o)
{
    gpio_set_level(FEED_B, o->feed_b);
    gpio_set_level(FEED_A, o->feed_a);
    gpio_set_level(GREEN, o->green);
    gpio_set_level(AMBER, o->amber);
    gpio_set_level(BEAT, o->beat);
}

int  board_radio_read(uint8_t *b, size_t cap) { return uart_read_bytes(RADIO, b, cap, 0); }
void board_radio_write(const uint8_t *b, size_t n) { uart_write_bytes(RADIO, b, n); }
int  board_charger_read(uint8_t *b, size_t cap) { return uart_read_bytes(CHARGER, b, cap, 0); }
void board_charger_write(const uint8_t *b, size_t n) { uart_write_bytes(CHARGER, b, n); }
int  board_shell_read(uint8_t *b, size_t cap) { return uart_read_bytes(SHELL_LINE, b, cap, 0); }
void board_shell_write(const uint8_t *b, size_t n) { uart_write_bytes(SHELL_LINE, b, n); }
