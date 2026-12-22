# HajiVILI-H1 · HOS R1

**软件工程候选 · NOT FOR FABRICATION**　[ESP32 驱动自检](SELFTEST.md) · [架构与 HAL](ARCHITECTURE.md) · [运行记录、测试与限制](../docs/runs/hos-r1.md) · [第三方许可](third_party/README.md)

![HOS 启动器实帧](../docs/preview/hos-r1/launcher.png)

## 在桌面运行

从仓库根目录执行。需要 CMake ≥ 3.16、C++17、C 编译器和 SDL2 ≥ 2.0.14 开发包。Ubuntu 22.04 用到了 build-essential、cmake、ninja-build 和 libsdl2-dev。字体与模拟器源码已随工程固定，正常构建无需下载资源。

```sh
cmake -S hos -B hos/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build hos/build -j4
./hos/build/hos
```

窗口默认两倍整数缩放。用 `--scale 1` 查看 480×320 原生画布。方向键选游戏，上下切换到存档、设置和关于。关闭窗口退出程序。按 F12 在进程工作目录保存 hos.bmp。无可用音频设备时记录日志并静音运行。

| 功能 | 键盘 | SDL 手柄 / 掌机逻辑 |
|---|---|---|
| 移动与选项 | 方向键 | 方向键或任一摇杆 |
| 确认 / 返回 | Z 或 Enter / X 或 Backspace | A / B，可在设置交换 |
| 主页存档 / 设置 | S / A | X / Y |
| 暂停 / 继续 | Esc、Q 或 E | 任一摇杆下压，桌面也支持手柄 Start |
| FC 开始 / 选择 | S / A | X / Y |

在暂停页选“保存进度”，再通过主页“存档”恢复。重新开局和退出不会隐式覆盖进度。默认使用 SDL_GetPrefPath 的 HajiVILI/HOS 目录，可用 `--saves /path/to/local-data` 覆盖。摇杆居中时在设置中确认校准。逻辑 A、B 交换也适用于菜单。

## 四款原创游戏

| 星核大冒险 | 方块消除 |
|---|---|
| ![星核大冒险](../docs/preview/hos-r1/game1.png) | ![方块消除](../docs/preview/hos-r1/game2.png) |
| 左右移动，A 或上跳跃，按住 B 冲刺。从上方踩掉巡逻怪，收集高台晶石加分，到达右端星门。三关共三条命，坠落从附近平台重生。 | 方向键移动白框，A 消去至少两个同色相连方块。空隙会下落并向左合并，B 可撤回上一步。清空三盘获胜，剩余方块无法配对则结束。 |
| **像素飞车** | **贪吃蛇** |
| ![像素飞车](../docs/preview/hos-r1/game3.png) | ![贪吃蛇](../docs/preview/hos-r1/game4.png) |
| 左右转向，A 加速，B 刹车。避开其他车并驶过青色箭头加速，离开赛道会减速。通过三段赛道获胜，撞车扣除耐久。 | 按方向键出发和转弯，A 加速。每关吃八枚果实，第二、三关有石墙。碰到边缘、身体或石墙就结束。 |

得分和关卡可在暂停时查看。全屏游戏没有系统常驻栏。截图取自共享渲染器的按键回放。

## 卡带库与存档

只读取用户自行提供且有权使用的本地 iNES 文件。仓库未附商业 ROM、商业游戏截图或下载器。四个名称是任务书中的适配目标，未验证任一商业发行版。可以给每个槽指定不同的本地测试文件。槽名不用于检测文件身份。

| 槽 | 适配目标 | 主机参数 | 目标默认分区 |
|---|---|---|---|
| 1 | 超级马里奥兄弟 | `--rom1` 或 `--rom` | rom1 |
| 2 | 超级马里奥兄弟 3 | `--rom2` | rom2 |
| 3 | 坦克大战 | `--rom3` | rom3 |
| 4 | 冒险岛 | `--rom4` | rom4 |

卡带库按 A 新启动，X 读该槽快照。快照按槽号和内容 CRC 校验，不跨架构或存档格式版本迁移。请仅使用可信的本地文件。主机文件上限 4 MiB，目标端按实际分区检查。暂不处理 NES 2.0、trainer 或扩展主机。详见 [NES 适配边界](ARCHITECTURE.md#nes)。

用仓库原创诊断程序试跑。第一条命令在构建目录现场生成 iNES 文件，按游戏 A 切换图案前景色。

```sh
./hos/build/hos_tests hos/build/probe.nes
./hos/build/hos --rom hos/build/probe.nes --game 5
```

## 复验

```sh
ctest --test-dir hos/build --output-on-failure
bash hos/tools/bench.sh
bash hos/tools/screens.sh
```

CTest 自带 SDL dummy 配置，包含逻辑、回放、虚拟手柄、启动器、五个游戏入口及自检页面渲染测试。基准另需 pkg-config、GNU time、Xvfb、xauth、xdotool。截图转存需要 ImageMagick，默认更新本轮证据目录，也可在脚本后给出独立输出目录。主机参数 `--game 0..5` 按主页、四个原生游戏、槽 1 排列。指定 `--frames N` 后默认不限速，附加 `--realtime` 按逻辑时钟运行，`--shot FILE.bmp` 在结束时写出画面。

## 编译经典 ESP32

已在 ESP-IDF v5.4.2 环境中交叉编译。使用该 SDK 的 ESP32 工具链，执行以下命令只生成构建产物。

```sh
. "$IDF_PATH/export.sh"
cd hos/target
idf.py build
idf.py size
```

`sdkconfig.defaults` 和 `partitions.csv` 是 **4 MiB Flash 候选配置**，设备容量未测。选择不同容量需同步调整分区和配置。用 `idf.py menuconfig` 的 HOS candidate board 设置分区标签、PCF 地址与极性、轴反向、LCD 参数及输出极性。默认 PCF 地址 0 表示未知，**八键读取停用**；可选 `HOS_PCF_SCAN` 会在启动时扫描 0x20–0x27 与 0x38–0x3F，`HOS_LCD_FULL_INIT` 可切换 ST7796S 扩展初始化。确认真实地址和极性前不能宣称掌机菜单可操作。PCF 端口与 GPIO 只读自 [候选表](../hardware/gpio-map.json)，无 SD、PSRAM、触摸或串口传输协议依赖。ROM 分区只读，实际装载流程、显示模组初始化参数与线束稳定频率留待实物确认。

没有实机测试、烧录或电气放行。项目确认主体为创作者 HajiVILI / HajiVILI_official / Yulsoh & Jutzly。硬件 R3 与本软件工作树隔离。

## ESP32 硬件驱动自检固件（bring-up）

到货后先不进入游戏，用独立自检入口验证 ST7796S、PCF8574、四轴 ADC、双摇杆下压、三色灯和蜂鸣器。固件与正式 HOS 共用板级/显示驱动，但 CMake 只链接自检入口与页面，不链接游戏/NES。构建、烧录、BOOT 翻页/长按反显、Kconfig 与判读表见 [SELFTEST.md](SELFTEST.md)。

```sh
. "$IDF_PATH/export.sh"
cd hos/target
bash ../tools/build-selftest.sh build
```

自检固件同样 **没有由 lead 烧录或真机验证**；本机无 USB 串口设备。
