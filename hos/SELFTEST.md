# HajiVILI-H1 · ESP32 硬件驱动自检固件（bring-up）

**候选固件 · NOT FOR FABRICATION · 尚未烧录、尚未真机验证**

宿主渲染的六页布局预览（非实机照片）：[pages.png](../docs/preview/hos-drivers/pages.png)。

这是 HOS 目标工程内的独立硬件自检入口，用来在已到货并接线的实物上先确认显示、PCF8574 八键、双摇杆四轴与下压、红黄绿三色灯、蜂鸣器。它不启动 HOS 游戏、NES 或串流，也不进入正式掌机菜单。目标是先把可观测性建立起来，再把结果回填到硬件参数库和驱动配置。

- 基线：`hos/r1` @ `20ed920`；工作分支 `hos-drivers`。
- 本机状态：ESP-IDF v5.4.2 目标编译通过；主机页面渲染测试通过；**本机没有可见 USB 串口，未烧录**。屏幕、PCF 地址/极性、ADC、灯、蜂鸣器的真机结果均为 null。
- 约束：不改硬件、不新增产品 GPIO、不替换候选引脚。GPIO 仍为 [hardware/gpio-map.json](../hardware/gpio-map.json) 的候选逻辑分配；它不等于已审核接线。G2、G4 等门槛没有因本固件关闭。
- 供电与安全：仅使用创作者认可的成品 USB 供电；本固件不涉及电池充电、焊接或激光加工，也不指导接线改动。上电前由创作者与加工负责人确认供电、电平、上拉和驱动电流。发现异常发热、异味或短路迹象时立即断电。
- 本固件中 `HOS_SELFTEST_BOOT` 使用开发板自带的 BOOT 按钮（GPIO0）翻页和切换反显；GPIO0 不属于产品候选引脚，也不改变整机功能接线。正式 HOS 构建不启用该入口。

## 页面与操作

屏幕固定 480×320，页面不会自动切换；短按板载 BOOT 进入下一页，按住 1 秒切换反显（inversion），松开时若已触发长按则不再翻页。没有 BOOT 控件或未启用 `HOS_SELFTEST_BOOT` 时，画面停留在当前页，串口仍持续输出。

| 页 | 内容 | 主要观察点 |
|---|---|---|
| 0 | 概览 | 构建时间、IDF 版本、Flash/堆、LCD 配置、PCF/ADC 配置、页面索引 |
| 1 | 8 色竖条 | 顶带标签 W/Y/C/G/M/R/B/K；底部有 `BOTTOM LEFT`/`BOTTOM RIGHT`；判断方向、镜像、颜色顺序、整屏覆盖 |
| 2 | 灰阶与 R/G/B 斜坡 | 每段 0–255 分级；判断色深、色序、带状/断线 |
| 3 | 1 像素几何 | 左上 1px 棋盘、右上 1px 竖纹、左下 1px 横纹、右下 8px 棋盘、绿色十字线与红色边框 |
| 4 | 实时输入 | PCF 地址、原始字节、低/高有效两种按键解码、L3/R3 电平、四轴 12 位原始值、HOS 中心化值和条形指示 |
| 5 | 输出测试 | 红/黄/绿/灭循环；若启用蜂鸣器，在红灯步短暂发声；显示配置是否允许 |

第 4 页每 500 ms 重画，串口每 500 ms 输出一行 `H1DIAG` 状态。页面 0 的 LED/蜂鸣器开关来自 Kconfig，不代表电气审核结论。

## 配置前提

- 显示：默认沿用候选 SPI3 配置；自检配置使用 `HOS_LCD_MHZ=20`、`HOS_MADCTL=0x28`、反显开启，并启用 `HOS_LCD_FULL_INIT`（ST7796S 扩展初始化，取自 TFT_eSPI 的公开初始化序列）。`HOS_LCD_MHZ` 可设 1–80，80 不保证；常规 HOS 构建默认仍是 40 MHz、最小初始化。
- PCF：`HOS_PCF_SCAN=y` 时扫描 PCF8574 的 0x20–0x27 与 PCF8574A 的 0x38–0x3F，记录所有回应地址并挂接第一个。I²C 使用候选 100 kHz、GPIO21/22。PCF 原始读取会先写 0xFF 释放准双向口，再读取；页面同时列出`raw-low` 与 `raw-high` 两种按键解释。
- 下压：GPIO32/33 按候选直读；`HOS_SWITCH_LOW` 决定按下电平。
- ADC：GPIO34/35/36/39 为仅输入 ADC1 候选脚，12 位、12 dB；串口输出原始值，页面同时给出 HOS 当前公式的中心化值。是否 3.3V 电平兼容仍由创作者确认。
- LED/蜂鸣器：`HOS_LIGHT_LOW`、`HOS_BEEP_LOW` 是候选极性；LED 测试默认开启，蜂鸣器测试默认关闭（`CONFIG_HOS_SELFTEST_BUZZER`）。驱动电流和是否需要缓冲尚未核验，开启前先确认。
- Flash：`sdkconfig.defaults` 与分区表仍是 4 MiB 候选；自检会读取并在概览/日志显示实际容量。分区/应用装载仍不构成加工或烧录放行。

## 构建

先进入已安装 ESP-IDF v5.4.2 的环境（本机复现路径可参考 [运行清单](../docs/runs/hos-drivers.md)）：

```sh
. "$IDF_PATH/export.sh"
cd hos/target
bash ../tools/build-selftest.sh build
```

产物在 `hos/target/build/selftest/hos.bin`；脚本同时打印 `idf.py size` 的摘要、关键 Kconfig 和 SHA-256。需要改初始化模式、SPI 频率、MADCTL、反显或输出极性时：

```sh
bash ../tools/build-selftest.sh menuconfig
bash ../tools/build-selftest.sh build
```

然后在 `HOS candidate board` 与 `HOS hardware self-test` 菜单中修改并重新编译。自检模式与 HOS 运行时互斥，CMake 只选择 `selftest.cpp` 和自检页面，不链接游戏/NES。

主机侧可复现页面版式，不依赖硬件：

```sh
cmake -S hos -B hos/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build hos/build -j4
ctest --test-dir hos/build -R selftest_view --output-on-failure
```

测试在 `hos/build/selftest/` 写出六张 BMP，仅为主机布局预览，不是设备截图；同时检查每页像素全覆盖与第 1 页色条顺序。需要合成一张 2×3 图时执行：

```sh
python3 hos/tools/selftest-preview.py hos/build/selftest docs/preview/hos-drivers/pages.png
```

## 烧录与串口

以下是**未由 lead 执行**的步骤，需要在实际连接板子的主机上执行。端口和桥片驱动由实际主机确认：

```sh
ls /dev/ttyUSB* /dev/ttyACM*          # 或 Windows 的 COM 口
idf.py -B build/selftest -p /dev/ttyUSB0 flash monitor
```

串口 8N1、115200。监视器应出现 `H1DIAG` 标签的启动行与周期状态行；页面操作见上。若下载阶段失败，按开发板的常规 BOOT/EN 下载方式处理，不涉及接线改造。使用创作者认可的成品 USB 供电。

若屏幕完全无显示，先看串口确认 `LCD ... init` 行是否出现，再按顺序尝试：关闭 `HOS_LCD_FULL_INIT`、降低 `HOS_LCD_MHZ`（例如 10 或 20）、检查 `HOS_MADCTL`/反显候选，最后请创作者与加工负责人核对屏幕供电、背光和线序。`HOS_LCD_FULL_INIT` 来自常见 ST7796S 模组的公开序列，**不等同于所购 SKU 已确认**。

## 判读与回填

### 屏幕

- 第 1 页标签与色条要一一对应。红色/蓝色互换通常意味着颜色顺序位不对；记录实际顺序，用 `HOS_MADCTL` 的 BGR 位候选修正。横屏候选值为 `0x28/0x68/0xA8/0xE8`（带 BGR）与 `0x20/0x60/0xA0/0xE0`（不带 BGR）；必须同时满足 480×320 方向与文字方向，不能只看颜色。
- 方向/镜像不对时应先记录当前 `MADCTL`、页面转到第 1/3 页的结果，再重新编译候选值。运行时长按 BOOT 只切换反显，不切换 MADCTL；这是为了避免把方向问题误当成反显问题。
- 第 2/3 页用于发现缺线、错位、1px 并线、色阶断裂。第 3 页的绿色十字线和红色边框是已知参考，不应随页面内容消失。
- 反显错误可通过长按 BOOT 即时确认；若长按后正常，把 `HOS_INVERT` 的配置结果写入运行报告，而不是只留在串口聊天里。

### PCF 与按键

- 期望行为（以红色 PCF8574T、模块低有效为例）：待机 `raw` 接近 `0xFF`；按住某个键时对应位变 0，`raw-low` 中该位变 1。`raw-high` 则显示相反的假设，便于识别高有效/异常上拉。
- 位序固定为 P0=UP、P1=RIGHT、P2=DOWN、P3=LEFT、P4=X、P5=A、P6=B、P7=Y；自检页按此顺序显示 `U R D L X A B Y`。八键逐一点按，记录是否缺键、串键、常按或抖动。
- 没有找到地址时会显示 `PCF: no device` 并停止按键解码。扫描覆盖 0x20–0x27 与 0x38–0x3F；若仍无响应，检查 PCF 模块型号/拨码、供电与上拉是否符合创作者审核，不要用改固件来掩盖线序问题。
- 实际地址与极性确认后，常规 HOS 可设置固定 `HOS_PCF` 与 `HOS_PCF_LOW`；保留 `HOS_PCF_SCAN` 也有启动扫描成本。恢复为“八键禁用”的状态只有在明确未接/未验证时才可接受。

### 摇杆与下压

- 页面/日志的四轴原始值应在 0–4095；HOS 公式为 `(raw - 2048) * 16`，再按 `HOS_AXIS_FLIP` 处理。记录静止值、各轴端点值和下压电平；不要用静止值直接替代正式校准。
- L3/R3 显示原始电平与按下判断；若电平不随按压变化，先记录现状并交由创作者核对线束/极性。ADC 若长期贴近 0 或 4095，应先核对摇杆供电与信号电平是否在 ESP32 允许范围，不能把 5V 输出直接当作 3.3V 兼容。
- 自检不做自动校准、不写 NVS、不保存中位；这些应在测得原始范围后再决定。

### 输出与系统信息

- 第 5 页按 700 ms 周期循环红/黄/绿/灭；蜂鸣器开启时只在红灯步响约 80 ms。记录 LED 是否按预期亮灭、是否有明显亮度异常；蜂鸣器能否发声只作为驱动链路结果，不构成电流安全结论。
- 概览页会显示实际 Flash 容量、当前可用堆、开机以来最小可用堆和最大内部空闲块。它们是这次启动的观测值，不是稳定运行承诺。
- 已有 `docs/runs/` 记录格式；建议把串口状态行、页面照片路径、配置与结论写成新的运行清单。不要只把结果留在聊天里。

## 结果记录表

| 项目 | 记录 |
|---|---|
| 日期 / 操作者 | |
| 板卡/模组实物标识 | |
| LCD 初始化模式 / SPI MHz / MADCTL / 反显 | |
| 屏幕方向 / 颜色顺序 / 缺线或死点 | |
| PCF 地址 / 待机 raw / 按键极性 | |
| 八键逐项（U/R/D/L/X/A/B/Y） | |
| L3/R3 电平与按下 | |
| 四轴静止 raw / 端点 raw | |
| LED 结果 / 蜂鸣器结果（是否启用） | |
| Flash 容量 / 可用堆 / 最小堆 / 最大块 | |
| 串口日志与照片路径 | |

## 已知限制

- 本机无串口设备，未烧录；屏幕、输入、ADC、灯、蜂鸣器真机项均为 null。目标编译与主机渲染仅说明可构建、可排版。
- 运行时可调只有反显切换（BOOT 长按）与翻页；MADCTL、SPI 频率、初始化和输出极性仍需 menuconfig + 重新编译。
- 没有触摸、SD、PSRAM、Wi-Fi、ROM/NES、游戏运行时；不验证 HOS 的帧率、输入延迟或电源续航。
- PCF 地址扫描若总线上存在其他同地址设备，可能选错；扫描会记录所有回应地址，需结合实物确认。
- `HOS_LCD_FULL_INIT` 是常见 ST7796S 初始化序列，所购屏幕 SKU 和针序尚未实测；候选引脚也不因本固件而升级为已验证接线。
- 电源、电平、上拉、驱动电流与 G2/G4 门槛仍由创作者与加工负责人审核；软件结果不替代电气安全确认。
- 新增的 `HOS_PCF_SCAN`、`HOS_LCD_FULL_INIT` 与板级读取辅助默认不改变常规 HOS 行为（除日志）；相关文件见 [目标入口](target/main/selftest.cpp)、[页面渲染](ui/selftest_view.cpp)、[板级驱动](target/main/board.cpp)、[显示驱动](target/main/display.cpp)。

## 许可

本工程代码按仓库根目录 [MIT License](../LICENSE)；第三方 NES 核心（agnes）与字形许可见 [third_party/README.md](third_party/README.md)。本固件仅使用已存在于 HOS 的 ASCII 字形与星核 H 标识，没有新增外部资源。
