"""直接从候选表生成 ESP32 引脚与 PCF 位序，不回写硬件基线。"""
import json
from pathlib import Path
import sys

config = json.loads(Path(sys.argv[1]).read_text())
pins = config['esp32_gpio']
pcf = config['pcf8574']
directions = {'UP':'Up', 'RIGHT':'Right', 'DOWN':'Down', 'LEFT':'Left'}
with Path(sys.argv[2]).open('w') as f:
    print('#pragma once\n#include "driver/gpio.h"\n#include "hal/hal.hpp"\nnamespace hos::pins {', file=f)
    for gpio, name in pins.items():
        print(f'constexpr auto {name} = GPIO_NUM_{int(gpio)};', file=f)
    for i in range(8):
        name = pcf['port_map'][f'P{i}']
        print(f'static_assert({directions.get(name,name)} == (1u << {i}));', file=f)
    print('constexpr int bus_hz =', int(pcf['bus_hz_candidate']), ';\n}', file=f)
