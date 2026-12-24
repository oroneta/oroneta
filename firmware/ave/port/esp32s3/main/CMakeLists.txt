set(FW ../../../..)
idf_component_register(
    SRCS main.c ${FW}/ave/core/ave.c ${FW}/ave/core/geo.c ${FW}/ave/core/way.c ${FW}/ave/core/mav.c ${FW}/ave/core/conf.c ${FW}/trino/trino.c ${FW}/trino/aris_host.c
    INCLUDE_DIRS .
    REQUIRES driver nvs_flash esp_timer)
