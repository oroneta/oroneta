/* SPDX-License-Identifier: MIT */
/**
 * W5500 and WebSocket. wss only, with the name of the server checked against the public certificates or against the one of the configuration.
 * There is no clock here, so the dates of a certificate are not checked.
 * The Nest charges just the same if all of this stops: the safety loop never waits for it.
 */
#include "port.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_crt_bundle.h"
#include "esp_eth.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_transport.h"
#include "esp_transport_ssl.h"
#include "esp_transport_ws.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/task.h"
#include <stdlib.h>
#include <string.h>

enum { SCK = 35, MOSI = 36, MISO = 37, CS = 38, INT = 39, RST = 40 };
static const char *TAG = "net";
static QueueHandle_t up, down;
static volatile bool cable, talks;
static char host[96], auth[96];
static const char *cert;
static int port = 443;

void net_say(const char *t)
{
    net_line_t l;
    if (!up || strlen(t) >= sizeof l.text) return;
    strcpy(l.text, t);
    xQueueSend(up, &l, 0);
}
bool net_online(void) { return talks; }
bool net_hear(net_line_t *l) { return down && xQueueReceive(down, l, 0) == pdTRUE; }

static void on_ip(void *a, esp_event_base_t b, int32_t id, void *d) { (void)a; (void)b; (void)d; cable = id == IP_EVENT_ETH_GOT_IP; }
static void on_eth(void *a, esp_event_base_t b, int32_t id, void *d) { (void)a; (void)b; (void)d; if (id == ETHERNET_EVENT_DISCONNECTED) cable = false; }

static bool open_eth(void)
{
    gpio_reset_pin(RST);
    gpio_set_level(RST, 0);
    gpio_set_direction(RST, GPIO_MODE_OUTPUT);
    vTaskDelay(pdMS_TO_TICKS(5));
    gpio_set_level(RST, 1);
    vTaskDelay(pdMS_TO_TICKS(5));
    const spi_bus_config_t bus = { .mosi_io_num = MOSI, .miso_io_num = MISO, .sclk_io_num = SCK, .quadwp_io_num = -1, .quadhd_io_num = -1 };
    spi_device_interface_config_t dev = { .clock_speed_hz = 20000000, .mode = 0, .spics_io_num = CS, .queue_size = 20 };
    if (spi_bus_initialize(SPI3_HOST, &bus, SPI_DMA_CH_AUTO) != ESP_OK || gpio_install_isr_service(0) != ESP_OK) return false;
    eth_w5500_config_t w = ETH_W5500_DEFAULT_CONFIG(SPI3_HOST, &dev);
    w.int_gpio_num = INT;
    const eth_mac_config_t mc = ETH_MAC_DEFAULT_CONFIG();
    eth_phy_config_t pc = ETH_PHY_DEFAULT_CONFIG();
    pc.reset_gpio_num = -1;
    esp_eth_mac_t *mac = esp_eth_mac_new_w5500(&w, &mc);
    esp_eth_phy_t *phy = esp_eth_phy_new_w5500(&pc);
    const esp_eth_config_t ec = ETH_DEFAULT_CONFIG(mac, phy);
    esp_eth_handle_t eth = NULL;
    uint8_t me[6];
    if (!mac || !phy || esp_eth_driver_install(&ec, &eth) != ESP_OK) return false;
    esp_read_mac(me, ESP_MAC_ETH);
    esp_eth_ioctl(eth, ETH_CMD_S_MAC_ADDR, me);
    const esp_netif_config_t nc = ESP_NETIF_DEFAULT_ETH();
    esp_netif_t *nif = esp_netif_new(&nc);
    return esp_netif_attach(nif, esp_eth_new_netif_glue(eth)) == ESP_OK && esp_eth_start(eth) == ESP_OK;
}

/* One connection, while it lasts */
static void talk(esp_transport_handle_t ws)
{
    net_line_t l;
    size_t n = 0;
    bool drop = false;
    xQueueReset(up);
    while (cable) {
        while (xQueueReceive(up, &l, 0) == pdTRUE) if (esp_transport_ws_send_raw(ws, WS_TRANSPORT_OPCODES_TEXT | WS_TRANSPORT_OPCODES_FIN, l.text, (int)strlen(l.text), 3000) < 0) return;
        const int ready = esp_transport_poll_read(ws, 50);
        if (ready < 0) return;
        if (!ready) continue;
        static char part[256];
        const int k = esp_transport_read(ws, part, sizeof part, 1000);
        const ws_transport_opcodes_t op = esp_transport_ws_get_read_opcode(ws);
        if (k < 0 || op == WS_TRANSPORT_OPCODES_CLOSE) return;
        if (op != WS_TRANSPORT_OPCODES_TEXT && op != WS_TRANSPORT_OPCODES_CONT) continue;
        if (n + (size_t)k >= sizeof l.text) drop = true;        /* none of its messages is so long */
        else { memcpy(l.text + n, part, (size_t)k); n += (size_t)k; }
        if (!drop && (int)n < esp_transport_ws_get_read_payload_len(ws)) continue;
        l.text[n] = 0;
        if (!drop && esp_transport_ws_get_fin_flag(ws)) xQueueSend(down, &l, 0);
        n = 0;
        drop = false;
    }
}

static void task(void *a)
{
    (void)a;
    uint32_t pause = 1000;
    if (!open_eth()) { ESP_LOGE(TAG, "no network chip. It charges without server"); vTaskDelete(NULL); }
    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(pause));
        if (!cable) { pause = 1000; continue; }
        esp_transport_handle_t ssl = esp_transport_ssl_init(), ws = ssl ? esp_transport_ws_init(ssl) : NULL;
        if (ws) {
            esp_transport_keep_alive_t alive = { .keep_alive_enable = true, .keep_alive_idle = 15, .keep_alive_interval = 5, .keep_alive_count = 3 };
            esp_transport_ssl_set_keep_alive(ssl, &alive);
            if (cert) esp_transport_ssl_set_cert_data(ssl, cert, (int)strlen(cert)); else esp_transport_ssl_crt_bundle_attach(ssl, esp_crt_bundle_attach);
            esp_transport_ws_set_path(ws, "/api/nest");
            esp_transport_ws_set_auth(ws, auth);
            if (esp_transport_connect(ws, host, port, 10000) >= 0) { ESP_LOGI(TAG, "with the server"); pause = 1000; talks = true; talk(ws); talks = false; }
            else pause = pause < 30000 ? pause * 2 : 30000;
            ESP_LOGW(TAG, "without server");
            esp_transport_close(ws);
            esp_transport_destroy(ws);
        }
        if (ssl) esp_transport_destroy(ssl);
    }
}

void net_start(const nest_cfg_t *c, const char *ca)
{
    if (!c->server[0]) return;
    snprintf(host, sizeof host, "%s", c->server + 6);
    host[strcspn(host, "/")] = 0;
    char *p = strchr(host, ':');
    if (p) { *p = 0; port = atoi(p + 1); }
    snprintf(auth, sizeof auth, "Bearer %s", c->token);
    cert = ca;
    up = xQueueCreate(8, sizeof(net_line_t));
    down = xQueueCreate(8, sizeof(net_line_t));
    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());
    ESP_ERROR_CHECK(esp_event_handler_register(IP_EVENT, ESP_EVENT_ANY_ID, on_ip, NULL));
    ESP_ERROR_CHECK(esp_event_handler_register(ETH_EVENT, ESP_EVENT_ANY_ID, on_eth, NULL));
    xTaskCreatePinnedToCore(task, "net", 8192, NULL, 5, NULL, 0);
}
