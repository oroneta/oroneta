set(FW ../../../..)
idf_component_register(
    SRCS main.c board.c net.c ${FW}/nest/core/nest.c ${FW}/nest/core/scan.c ${FW}/nest/core/line.c ${FW}/nest/core/shell.c ${FW}/nest/core/text.c ${FW}/nest/core/xy6020.c ${FW}/trino/trino.c ${FW}/trino/aris_host.c
    INCLUDE_DIRS .
    REQUIRES driver esp_adc nvs_flash esp_timer esp_eth esp_netif esp_event tcp_transport esp-tls mbedtls)
