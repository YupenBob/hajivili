# HajiVILI-H1 · HOS R1 / FC R1.1

**软件工程候选 · NOT FOR FABRICATION**　[架构与 HAL](ARCHITECTURE.md) · [FC R1.1 矩阵与基准](../docs/runs/fc-r1.1.md) · [FC R1 历史记录](../docs/runs/fc-r1.md) · [HOS R1 历史记录](../docs/runs/hos-r1.md) · [第三方许可](third_party/README.md)

![HOS 启动器实帧](../docs/preview/hos-r1/launcher.png)

## 在桌面运行

从仓库根目录执行。需要 CMake ≥ 3.16、C++17、C 编译器和 SDL2 ≥ 2.0.14 开发包。Ubuntu 22.04 用到了 build-essential、cmake、ninja-build 和 libsdl2-dev。Unix 下测试还需要 Python 3 和 pyserial（本轮 3.5）。字体与模拟器源码已随工程固定，正常构建无需下载资源。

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

只读取用户自行提供且有权使用的本地 iNES 或受支持的 NES 2.0 文件。仓库未附商业 ROM、商业游戏截图或下载器。四个名称是任务书中的适配目标，未验证任一商业发行版。可以给每个槽指定不同的本地测试文件。槽名不用于检测文件身份。

| 槽 | 适配目标 | 主机参数 | 目标上传参数 |
|---|---|---|---|
| 1 | 超级马里奥兄弟 | `--rom1` 或 `--rom` | `--slot 1` |
| 2 | 超级马里奥兄弟 3 | `--rom2` | `--slot 2` |
| 3 | 坦克大战 | `--rom3` | `--slot 3` |
| 4 | 冒险岛 | `--rom4` | `--slot 4` |

卡带库按 A 新启动，X 读该槽快照。快照按槽号和内容 CRC 校验，不跨架构或存档格式版本迁移。请仅使用可信的本地文件。主机文件上限 4 MiB，目标候选每槽可用 508 KiB，含文件头。支持常规 NTSC、部分 NES 2.0 和带 RAM 的 trainer，拒绝越界、未知板型及格式。FC R1.1 使用 HFC3，需要新建 FC 快照。详见 [NES 适配边界](ARCHITECTURE.md#nes)。

用仓库原创诊断程序试跑。第一条命令在构建目录现场生成 iNES 文件，按游戏 A 切换图案前景色。

```sh
./hos/build/hos_tests hos/build/probe.nes
./hos/build/hos --rom hos/build/probe.nes --game 5
```

### 四个槽位的合成验证与本地复核

在仓库根目录执行。构建目录下生成七个原创诊断程序。四个基础探针覆盖滚动、分屏、精灵和分页，另外三个覆盖 MMC3 同帧两次分屏与 DMC、CNROM 有无冲突。名称仅描述功能。

```sh
bash hos/tools/fc-check.sh release
bash hos/tools/fc-check.sh bench
bash hos/tools/fc-check.sh san
./hos/build/release/hos --game 5 --slot 2 --rom2 hos/build/release/fc-roms/mmc3-split.nes
```

如需复核自己有权使用的本地卡带，将最后一条命令的文件路径换成仓库外的可信文件，保持 `--slot N` 和 `--romN` 一致。也可同时提供四个参数并进入卡带库。未指定槽号时直接启动槽 1。用独立的 `--saves` 目录隔离不同版本。

复核时记录本地文件摘要、版本和地区、核心提交、mapper、运行环境、按键序列、启动和关卡进度。逐项检查滚动接缝、分屏稳定性、精灵遮挡、换页后图块、音频和暂停读档。遇到问题记录最短复现步骤与首个异常位置。仅凭启动、槽名或相同 mapper 不能提升验证等级。不要提交文件、游戏画面或含个人路径的日志。

### 无 SD 上传与断点恢复

[HFC1 协议和 Flash 恢复规则](upload/README.md)适用于 FC R1.1 候选固件。仅向可信、已获创作者批准的测试端口传入有权使用的本地文件。初次使用可先在主机执行下列伪串口测试。第一条命令使用 Release 生成的探针和模拟 Flash，无需连接设备。第二条查看工具参数。

```sh
ctest --test-dir hos/build/release -R 'fc_(upload|pty)$' -V
python3 hos/tools/fc_upload.py --help
```

实际端口须由测试环境提供，以下为工具调用格式。仅在 Home 接收，成功后槽 2 原内容被替换。上传结束后从卡带库选择同一槽。未进行实机上传。

```sh
python3 hos/tools/fc_upload.py --port "$PORT" --slot 2 hos/build/release/fc-roms/mmc3-split.nes
```

终端打印文件大小、CRC、恢复偏移和最终确认。中断后回到 Home 重跑同一命令，只有收到校验通过的提交确认才显示 verified。必要时用 `--restart` 放弃未提交前缀。旧版原始分区没有提交记录，需要从可信本地副本重传。逻辑槽随提交在五个分区间轮换，不要按槽号直接写分区。

## 复验

```sh
ctest --test-dir hos/build --output-on-failure
bash hos/tools/bench.sh
bash hos/tools/screens.sh
```

CTest 自带 SDL dummy 配置，包含逻辑、回放、虚拟手柄、启动器及五个游戏入口。基准另需 pkg-config、GNU time、Xvfb、xauth、xdotool。截图转存需要 ImageMagick，默认更新本轮证据目录，也可在脚本后给出独立输出目录。主机参数 `--game 0..5` 按主页、四个原生游戏、FC 排列，FC 槽号由 `--slot 1..4` 指定。指定 `--frames N` 后默认不限速，附加 `--realtime` 按逻辑时钟运行，`--shot FILE.bmp` 在结束时写出画面。

## 编译经典 ESP32

已在 ESP-IDF v5.4.2 环境中交叉编译。使用该 SDK 的 ESP32 工具链，执行以下命令只生成构建产物。

```sh
. "$IDF_PATH/export.sh"
cd hos/target
idf.py build
idf.py size
```

`sdkconfig.defaults` 和 `partitions.csv` 是 **4 MiB Flash 候选配置**，设备容量未测。选择不同容量需同步调整分区和配置。用 `idf.py menuconfig` 的 HOS candidate board 设置分区标签、PCF 地址与极性、轴反向、LCD 参数及输出极性。默认 PCF 地址 0 表示未知，**八键读取停用**。确认真实地址和极性前不能宣称掌机菜单可操作。PCF 端口与 GPIO 只读自 [候选表](../hardware/gpio-map.json)，无 SD、PSRAM 或触摸依赖。候选开启 HOS_UPLOAD，复用 UART0 控制台，未假定原生 USB 或串口桥。旧版分区表不匹配时卡带功能停用。端口、实际 Flash 容量、显示模组初始化参数与稳定频率仍需实物确认。

没有实机测试、烧录或电气放行。项目确认主体为创作者 HajiVILI / HajiVILI_official / Yulsoh & Jutzly。硬件 R3 与本软件工作树隔离。
