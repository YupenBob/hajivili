include("${CMAKE_CURRENT_LIST_DIR}/../../sources.cmake")
set(ENTRY "app.cpp")
if(CONFIG_HOS_STREAM)
    set(ENTRY "stream.cpp")
    set(HOS_SOURCES "../../stream/wire.cpp" "../../ui/canvas.cpp")
endif()
idf_component_register(SRCS ${ENTRY} "board.cpp" "display.cpp" ${HOS_SOURCES}
    INCLUDE_DIRS "." "../.." "${CMAKE_CURRENT_BINARY_DIR}"
    REQUIRES esp_adc esp_driver_gpio esp_driver_i2c esp_driver_spi esp_partition
             esp_timer esp_system nvs_flash esp_rom esp_driver_uart esp_wifi esp_netif esp_event lwip)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
set(MAP "${CMAKE_CURRENT_LIST_DIR}/../../../hardware/gpio-map.json")
set(GEN "${CMAKE_CURRENT_LIST_DIR}/pins.py")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${MAP}" "${GEN}")
execute_process(COMMAND "${PYTHON}" "${GEN}" "${MAP}" "${CMAKE_CURRENT_BINARY_DIR}/pins.hpp"
                RESULT_VARIABLE MAP_STATUS)
if(NOT MAP_STATUS EQUAL 0)
    message(FATAL_ERROR "GPIO map generation failed")
endif()
