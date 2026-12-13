# HajiVILI-H1 · HOS R2「H1 Stream」

**软件候选 · NOT FOR FABRICATION**　[运行记录与限制](../../docs/runs/hos-r2.md) · [任务书](../../docs/hos-r2-brief.md) · [R1 架构](../ARCHITECTURE.md) · [许可](../../docs/license.md)

Linux/X11 发送器抓取指定游戏窗口，发送到 ESP32 或 SDL 接收器。显示占满 480×320。掌机完整按键和摇杆状态反向传送，PC 端可选转成键盘事件。两种串流固件和本地 R1 分开构建。没有音视频混传、存储卡、额外内存或硬件改动。

![SDL 接收端实帧，反向输入触发原创游戏存档](../../docs/preview/hos-r2/received.png)

## 先在 PC 跑通

在仓库根目录操作。使用 C++17、CMake、Ninja、SDL2 开发包、Xlib 开发包、Linux 的 termios 和 libutil。自动化桌面闭环另需 Xvfb、xauth、xdotool 和 xwininfo。只构建本地游戏可使用 `-DHOS_STREAM=OFF`。

```sh
cmake -S hos -B hos/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build hos/build -j4
ctest --test-dir hos/build --output-on-failure
xvfb-run -a bash hos/tools/stream-smoke.sh
```

最后一条命令分别创建 UDP 回环和 PTY，启动两个不同的 SDL 窗口。脚本只对模拟掌机按 Q、下、Z，要求 PC 游戏写出存档且模拟端收到多次更新。截图、逐帧 CSV 和临时存档在 `hos/build/smoke/`。全部素材取自本仓库原创游戏。

手动预览时依次启动 PC 游戏与接收器。两窗口请分开放置，保持游戏窗口可见且未被遮挡。

```sh
hos/build/hos --game 1 --scale 1 --saves hos/build/demo &
game=$!
window=$(xdotool search --sync --all --onlyvisible --pid "$game" --name HajiVILI-H1 | head -1)
hos/build/stream/h1_sim 48032 &
hos/build/stream/h1_stream --window "$window" --udp 127.0.0.1 --frames 300
```

串口预览把接收器换为 `hos/build/stream/h1_sim uart`，将其打印的 `sim=` 后路径传给 `--uart`。本地 PTY 没有物理串口线速。模拟器使用 [R1 桌面键位与手柄](../README.md)，退出时可用 `--shot 路径.bmp` 保存接收画面。演示双向输入推荐使用上面的隔离脚本，以免两个窗口争用键盘焦点。

## 连接参数

只捕获有权使用的本地窗口。X11 可用 `xdotool selectwindow` 选择窗口并获取 XID。下面的变量由实际环境提供，示例只描述程序参数。

```sh
hos/build/stream/h1_stream --window "$window" --udp "$H1_IP" --port 48032 --keys --trace hos/build/udp.csv
hos/build/stream/h1_stream --window "$window" --uart "$H1_SERIAL" --baud 921600 --rgb332 --keys --trace hos/build/uart.csv
```

- 两条命令任选一条。默认 RGB565，`--rgb332` 在 PC 量化为 256 色，接收端展开为 RGB565。默认调度目标 30 Hz，`--fps` 范围 1–60。保持最多一帧在途，落后时跳过到期时隙，直接取新画面。静止帧只发心跳。Ctrl+C 结束并松键。
- 只支持可见的 24 位 RGB 掩码 X11 TrueColor 或 DirectColor 窗口。源点为 (⌊x·源宽/480⌋, ⌊y·源高/320⌋)，全区域最近邻拉伸。非 3:2 画面会变形。源窗口自己的边框、黑色内容或遮挡可能一同被采集。原生 Wayland、独占全屏、受保护内容和接受输入的具体应用均未验证。
- 默认关闭注入。`--keys` 仅在指定窗口拥有焦点时发出按下事件，通过 XSendEvent 定向发送，失焦、输入中断 150 ms 或正常退出时向原窗口释放。不生成系统级虚拟手柄。应用可能忽略合成事件，仅用于获准的本地软件。双轴以原始有符号 16 位回传，转键阈值为 ±9830。物理中位和轴向待复核。
- UDP 仅接受回环或私网 IPv4 目的地址。Wi-Fi 固件用配置的 PC IPv4 和会话源端口筛选。只在可信、隔离的局域网使用，不做公网转发。CRC 和随机会话号用于查错和过滤旧包，协议没有加密或密码认证。
- USB 路径使用现有桥接 UART0，8N1、无流控。两端选择相同波特率，主机支持 115200、460800、921600、1500000 或 2000000。实际桥片和可靠波特率未知。协议超时会自动重新握手。操作系统移除串口设备或销毁游戏窗口时需要重新打开程序。

| 掌机输入 | PC 键 |
|---|---|
| 方向键、左摇杆 | 方向键 |
| X / A / B / Y | S / Z / X / A |
| 左 / 右摇杆下压 | Q / E |
| 右摇杆左 / 右 / 上 / 下 | J / L / I / K |
| 两摇杆同时下压 | ESP32 本地暂停或恢复串流，断开旧会话 |

## ESP32 工程

在已配置的 ESP-IDF v5.4.2 环境执行。以下命令仅编译，不执行烧录。

```sh
bash hos/tools/build-stream.sh uart
bash hos/tools/build-stream.sh wifi-check
```

`wifi-check` 使用 [虚拟配置](../target/sdkconfig.wifi-check) 完整链接网络代码并检查 map 符号。该产物仅作编译验证。实际 Wi-Fi 候选用 `bash hos/tools/build-stream.sh wifi menuconfig` 在 H1 Stream 菜单中设置本地 SSID、密码、允许的 PC 私网 IPv4 和端口，再用 `bash hos/tools/build-stream.sh wifi`。空配置只显示本地提示。配置与二进制均可能含凭据，只保存在忽略的 `hos/target/build/<模式>/`，不要提交或分享。默认本地启动方式见 [R1 说明](../README.md)。

[候选 GPIO](../../hardware/gpio-map.json)、[R1 板级驱动](../target/main/board.cpp)、分区与显示初始化保持同源。PCF 地址为 0 时禁用八键，地址、极性、ADC 中位、屏幕方向色序、Flash 容量与 SPI 稳定频率均待实物复核。开发供电及电气放行仍由创作者与加工负责人按项目边界确认。

## 协议 v2

[线格式与接收器](wire.hpp) · [校验与解码](wire.cpp) · [编码器](encode.cpp) · [主机链路](link.cpp) · [目标调度](../target/main/stream.cpp) · [DMA](../target/main/display.cpp)

每个 UDP 数据报包含一个包。UART 对同一包做 COBS 编码，尾随 0 分界。包内整数均为小端，头长 24 B，负载 0–1024 B，尾部 CRC32 覆盖头和负载。CRC32 对 ASCII 123456789 的测试向量为 0xcbf43926。包长由数据报或 COBS 边界确定。

| 字节偏移 | 内容 |
|---|---|
| 0–3 | H、1、版本 2、类型 Hello=1 / Video=2 / Ping=3 / Ack=4 / Pad=5 |
| 4–11 | 非零会话号、帧序号或独立输入序号，各 32 位 |
| 12–15 | Video 与其 Ack 的零基包序号、总包数，各 16 位，最多 320 包 |
| 16–23 | Video 的 x、行数、格式、y、宽度，依次 2、1、1、2、2 B |
| 18–23 | Ack 的整帧完成位、目标计时有效位、32 位微秒计时 |
| 24 起 | Video 像素流。Pad 固定为 16 位按键掩码和 LX、LY、RX、RY 各 16 位，其他包无负载 |

首帧覆盖全屏。后续以最后一帧完整 ACK 对应的画面判变，RGB332 在量化后比较。每个 16 行条带按 30 像素宽查找变化边界，横向对齐到两个像素。动态规划在区域面积与开窗开销间取舍，代价系数来自[参数扫描](../../docs/runs/hos-r2/p2/tuning.csv)。超出负载限制时沿候选块递归拆分。单块原始 RGB565 最多 960 B，必能装下。

格式 0/2 为原始 RGB565/332，1/3 为 RLE，5/7 为上一行异或后 RLE。每包首行独立，重复段的控制字最高位为 1，后跟一个像素。字面段最高位为 0，后跟各像素。低七位加一为长度。接收端校验坐标、步长、行界、像素总数和负载消耗，成功后才提交 DMA。异或参考行在当前条带内，无跨包像素依赖。

主机 UDP 窗口 6 包，串口 3 包。允许同帧乱序，位图抑制重复写入。每包 ACK，最后一个新包调用 present 等待双 DMA 排空才置完成位。超时只补未确认包，单包最多发 4 次，失败即废弃差分基线。目标端 1.2 s 没有有效请求则退回本地页。重新握手后重发全屏。无全屏交换缓冲，传输期间可能同时看到前后两帧的局部，断线时可能短暂保留残块。

核心 0 轮询板级输入，两次稳定后更新按键，休眠 4 ms，队列只保留最新值。核心 1 处理通信、解码与 SPI，目标输入报告间隔 8 ms，实际周期另含驱动等待。时间与堆栈数值均为源码配置，板端实测仍为 null。

## 复测

```sh
xvfb-run -a python3 hos/tools/stream-bench.py hos/build/bench
xvfb-run -a python3 hos/tools/stream-codecs.py
hos/build/stream/h1_tune hos/build/stream-star.rgb565
```

编码对照另需支持 QOI 和 JPEG 的 Pillow。输出目录包含原始 CSV 与 summary.json。真实发送器的 `--trace` 每行记录捕获序号、会话、累计时间、捕获、编码、捕获至确认、设备首包进入处理至 DMA 完成、成功位、像素数、包数、前向字节、重传及累计输入序号缺口。时间单位 µs，未测字段留空。统计有效更新须筛选 `ok=1` 且 `pixels>0`。设备计时包含分包到达间隔，与主机计时重叠，无法替代按键至发光测量。
