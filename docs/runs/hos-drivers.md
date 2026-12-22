# T79 · ESP32 驱动自检固件运行清单

**2026-12-22 UTC · 候选固件 · NOT FOR FABRICATION**　[自检说明](../../hos/SELFTEST.md) · [宿主渲染预览](../preview/hos-drivers/pages.png)

**本机没有可见 USB 串口，未烧录。** 屏幕、PCF 地址与按键极性、ADC、LED 和蜂鸣器的真机结果均为 null。T71、T76、G2、G4 等门槛没有因本轮关闭。

## 身份与基线

- 用户 2026-12-22 指示「阅读项目，我们接下来要做软件驱动，实装esp32」；确认实物已到货并按候选引脚接线；选择先交付 ESP32 驱动自检固件，由 lead 在本会话直接实现，不交 Codex。
- 渠道：本会话 DSH 直接执行。**未做跨模型委派**，没有 Codex `gpt-6.x` 模型、推理档位或 thread 证据。
- 基线：`hos/r1` `20ed9203fc8736a78634226dc1967b218321501b`。
- 分支/工作目录：`hos-drivers`，`/home/ubuntu/hajivili/.agents/worktrees/hos-drivers`。
- 交付提交：本分支 HEAD（见任务台账回填）。
- 硬件前提：用户报告已按 [gpio-map.json](../../hardware/gpio-map.json) 候选引脚接线；lead 没有现场核对供电、电平、上拉或驱动电流。自检不改接线、不换 GPIO，只使用创作者认可的成品 USB 供电。

## 构建与验证

| 范围 | 结果 | 证据 |
|---|---|---|
| 主机 SDL2/CMake | 11/11 通过，退出码 0；新增 `selftest_view` 检查六页像素全覆盖与第 1 页色条顺序 | [host.log](hos-drivers/host.log) |
| ESP32 自检入口 | ESP-IDF v5.4.2、Xtensa GCC 14.2.0、target esp32；编译链接成功，退出码 0 | [target.log](hos-drivers/target.log) |
| 自检产物 | `hos.bin` 355,536 B；`idf.py size` total image 355,426 B；SHA-256 `1dfa4304a2d3db24e0a344dcf8dda658ef0ecbb51aee8cda978ffcb8e85149c9` | [target.log](hos-drivers/target.log) |
| 正常 HOS 目标入口回归 | `app.cpp` 入口构建成功，退出码 0；`hos.bin` 387,040 B；total image 386,918 B；SHA-256 `acab20221043b13393014530960eb34200f364440eb062d9a10f1768f7260c6f` | [target-hos.log](hos-drivers/target-hos.log) |
| 仓库数据与链接 | 0 错误 / 0 警告；7/7 unittest 通过 | [repo.log](hos-drivers/repo.log) |
| 真机 | **未烧录、未点亮、未测输入、未测声音**；本机无 `/dev/ttyUSB*` 或 `/dev/ttyACM*` | 无 |

### 自检配置

`build-selftest.sh` 叠加 `sdkconfig.defaults` 与 `sdkconfig.selftest`，生成：

- `CONFIG_HOS_SELFTEST=y`，`CONFIG_HOS_PCF_SCAN=y`，`CONFIG_HOS_LCD_FULL_INIT=y`，`CONFIG_HOS_LCD_MHZ=20`，`CONFIG_HOS_MADCTL=0x28`，`CONFIG_HOS_INVERT=y`，`CONFIG_HOS_PCF=0`。
- `CONFIG_HOS_SELFTEST_LEDS=y`，`CONFIG_HOS_SELFTEST_BOOT=y`；`CONFIG_HOS_SELFTEST_BUZZER` 未启用（默认关闭）。
- `CONFIG_ESP_CONSOLE_UART_BAUDRATE=115200`。
- 产物只编译 `selftest.cpp`、`board.cpp`、`display.cpp`、`ui/canvas.cpp`、`ui/selftest_view.cpp`；`build.ninja` 中 `app.cpp.obj` 与 `agnes` 引用均为 0。
- 正常 HOS 目标入口回归仍使用默认 40 MHz、最小 ST7796S 初始化和 PCF 关闭；`CONFIG_HOS_SELFTEST`、`CONFIG_HOS_PCF_SCAN`、`CONFIG_HOS_LCD_FULL_INIT` 未在正常配置中启用。

## 交付内容

修改：

- `hos/target/main/board.hpp`、`board.cpp`：PCF8574/PCF8574A 地址扫描、原始 PCF 字节读取、四轴原始 ADC 读取、摇杆下压电平读取、LED 直接控制和 PCF 地址记录。
- `hos/target/main/display.cpp`：可选的 ST7796S 扩展初始化、`setMadctl`/`setInversion` 运行时入口。
- `hos/target/main/Kconfig.projbuild`：`HOS_PCF_SCAN`、`HOS_LCD_FULL_INIT`、`HOS_SELFTEST` 及 LED/蜂鸣器/BOOT 子项；SPI 候选范围扩至 1–80 MHz。
- `hos/target/main/CMakeLists.txt`：按 `HOS_SELFTEST` 选择入口和源码，自检不链接 HOS 运行时；补显式组件依赖。
- `hos/CMakeLists.txt`：新增主机 `selftest_view` 测试。
- `hos/README.md`、`hos/ARCHITECTURE.md`、`hos/third_party/README.md`：入口、架构、TFT_eSPI 初始化来源说明。

新增：

- `hos/target/main/selftest.cpp`：自检入口；串口 500 ms 状态行、页面控制、PCF/ADC/开关采样、LED/蜂鸣器循环。
- `hos/ui/selftest_view.hpp`、`selftest_view.cpp`：与平台无关的六页布局；目标与主机共用。
- `hos/tests/selftest_view.cpp`：主机渲染测试。
- `hos/target/sdkconfig.selftest`、`hos/tools/build-selftest.sh`：自检构建配置与脚本。
- `hos/SELFTEST.md`：页面、构建、烧录、判读与结果表。
- `hos/tools/selftest-preview.py`、`docs/preview/hos-drivers/pages.png`：宿主渲染预览，**不是设备照片**。

## 实现要点

- 自检页：0 概览、1 八色竖条、2 灰阶/RGB 斜坡、3 1px 几何、4 实时输入、5 输出测试。短按 BOOT 翻页，长按 1 秒切反显；无自动翻页，便于逐页记录。
- 页面 4 同时显示 PCF `raw`、`raw-low`/`raw-high` 两种按键解释、L3/R3 原始电平、四轴 12 位原始值、HOS 公式中心化值和条形指示。
- PCF 扫描先写 0xFF 释放准双向口；`Board::pcfReadRaw` 每次读取前再次释放。页面 0 展示配置，串口每 500 ms 输出状态行。
- `Board::sample()` 是 `Board` 的关键虚函数（key function），正式入口在 `app.cpp` 定义；自检入口替换 `app.cpp`，因此在 `selftest.cpp` 中给出定义以保证虚表发射。两者互斥编译。
- 正式 HOS 默认行为保持：PCF 地址 0 时禁用、最小 LCD 初始化、40 MHz；新增能力均由 Kconfig 显式开启。
- ST7796S 扩展初始化参考 TFT_eSPI `ST7796_Init.h`，上游为混合 MIT/BSD 许可；本项目只保留寄存器初始化序列，未引入其库代码。所购屏幕 SKU 仍未验证。

## 复验命令

主机：

```sh
cmake -S hos -B hos/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build hos/build -j4
ctest --test-dir hos/build --output-on-failure
python3 hos/tools/selftest-preview.py hos/build/selftest docs/preview/hos-drivers/pages.png
```

目标自检：

```sh
. "$IDF_PATH/export.sh"
cd hos/target
bash ../tools/build-selftest.sh build
```

目标正常入口回归：

```sh
cd hos/target
idf.py -B build/hos-check -DSDKCONFIG=build/hos-check/sdkconfig -DSDKCONFIG_DEFAULTS=sdkconfig.defaults build
idf.py -B build/hos-check size
```

本轮外部 SDK 为 `/tmp/hos-tools/esp-idf`（v5.4.2 浅克隆，未入库），工具链来自已有的 `~/.espressif`；没有修改仓库硬件数据、没有烧录、没有提交构建目录或二进制。日志以绝对工作目录路径记录，属于本地运行证据。

## 未验证与限制

- 由于本机无 USB 串口设备，未执行 `idf.py flash`；自检的屏幕、输入、ADC、灯和蜂鸣器结果均为 null。目标编译成功与主机排版预览不能替代真机点亮。
- 物理接线只来自用户报告；电源、电平、上拉、驱动电流与 G4 未审核。LED 测试默认开启，蜂鸣器默认关闭；如创作者未确认电流，应先在 menuconfig 关闭 LED 测试。
- 参数仍待实测：屏幕 SKU/针序/背光、PCF 地址与极性、轴中位与范围、Flash 容量、SPI 稳定频率。`HOS_LCD_FULL_INIT` 的序列、20 MHz 候选和 `HOS_MADCTL` 均需在实物上确认。
- 不验证 HOS 游戏、NES、帧率、输入延迟、存档、Wi-Fi/串流、电池或续航；不关闭 O01/O02/O08/O10，也不关闭 T71/T76。
- 自检使用 ASCII 页面标签；正式中文 HOS UI 与游戏未在本轮重测其余功能，只做正常目标入口编译回归。

## 下一步

1. 由创作者在实际连接的主机上按 [SELFTEST.md](../../hos/SELFTEST.md) 编译、烧录、开串口监视器；使用成品 USB 供电。
2. 逐页记录屏幕方向/色序/缺线、PCF 地址与两种极性、八键、L3/R3、四轴 raw、LED/蜂鸣器结果，并回填结果表与新运行记录；截图/照片路径一并归档。
3. 根据实测回填 `HOS_PCF`/`HOS_PCF_LOW`、`HOS_MADCTL`、`HOS_INVERT`、SPI 频率与轴处理；必要时再改驱动后并入 `hos/r1`。
4. 未取得真机结果前，本分支保持候选，不合并 main、不写“实装完成”。
