set(ENTRY "app.cpp")
set(EXTRA_SOURCES)
if(CONFIG_HOS_SELFTEST)
    set(ENTRY "selftest.cpp")
    set(EXTRA_SOURCES "../../ui/canvas.cpp" "../../ui/selftest_view.cpp")
else()
    include("${CMAKE_CURRENT_LIST_DIR}/../../sources.cmake")
    set(EXTRA_SOURCES ${HOS_SOURCES})
endif()
idf_component_register(SRCS "${ENTRY}" "board.cpp" "display.cpp" ${EXTRA_SOURCES}
    INCLUDE_DIRS "." "../.." "${CMAKE_CURRENT_BINARY_DIR}"
    REQUIRES esp_adc esp_common esp_driver_gpio esp_driver_i2c esp_driver_spi esp_hw_support
             esp_partition esp_rom esp_system esp_timer heap nvs_flash spi_flash)
target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
set(MAP "${CMAKE_CURRENT_LIST_DIR}/../../../hardware/gpio-map.json")
set(GEN "${CMAKE_CURRENT_LIST_DIR}/pins.py")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${MAP}" "${GEN}")
execute_process(COMMAND "${PYTHON}" "${GEN}" "${MAP}" "${CMAKE_CURRENT_BINARY_DIR}/pins.hpp"
                RESULT_VARIABLE MAP_STATUS)
if(NOT MAP_STATUS EQUAL 0)
    message(FATAL_ERROR "GPIO map generation failed")
endif()
