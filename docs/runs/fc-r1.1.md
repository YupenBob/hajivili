# HajiVILI-H1 · Astra FC R1.1 运行清单

**software-only · NOT FOR FABRICATION · REVIEW**　提交软件候选，待 lead 复核。审批主体为创作者 HajiVILI / HajiVILI_official / Yulsoh & Jutzly。没有商业卡带验证、实机验收或加工放行。T71、T72 保持原状态。

[本轮任务](../astra-fc-r1.1-brief.md) · [R1 基线](fc-r1.md) · [架构及限制](../../hos/ARCHITECTURE.md) · [上传工具与本地复验](../../hos/README.md) · [协议与恢复](../../hos/upload/README.md)

## 四个标题的证据

只执行自制诊断程序。未下载、提交、运行或分发任何商业 ROM。每个标题的等级仅针对任务书指定板型的相关路径。仅核心路径代表有实现，合成测试代表原创探针通过，商业 ROM 已验证需有权使用的本地版本及实测记录。槽号不能判定发行版。

| 目标 | 板型与本轮等级 | 主机合成检查 | 商业 ROM |
|---|---|---|---|
| 超级马里奥兄弟 | NROM 0 · 合成测试 | nrom-scroll 检查 61 次 NMI、61 次零号精灵命中、命中后改变滚动和上下区域像素 | 未验证 |
| 超级马里奥兄弟 3 | MMC3 4 · 合成测试 | mmc3-split 检查 61 次 IRQ、PRG 签名和 SRAM 保护。mmc3-two-irqs-dmc 循环读 17 B DMC 数据，同时 61 次 NMI、122 次 IRQ，首个检查帧在 x=192 的第 95、159 行换色 | 未验证 |
| 坦克大战 | NROM 0 · 合成测试 | nrom-grid 用 A 键改变 DMA 精灵位置，检查 8×16 两半、精灵零、溢出和第九个精灵隐藏 | 未验证 |
| 冒险岛 | CNROM 3 · 合成测试 | cnrom-banks 轮换四个 CHR 页。cnrom-direct 与 cnrom-and 分别声明 NES 2.0 子型号 1 和 2，同址写 3，PRG 为 2，实读 CHR 签名分别为 0x93 和 0x92 | 未验证 |

[七个原创探针](../../hos/tests/fc_roms.hpp)在忽略的构建目录现场生成，各运行 64 帧，跳过启动期后逐帧断言 58 次。双分屏每帧核对两次换色，允许行范围 94–98 和 158–162。该结果不能证明商用关卡、时序变种、音效或实际可玩性。

## 主机和目标验证

受测代码与脚本为 `6150c880a86bb67a724271f28af54325a6708e6f`，下列命令在仓库根目录执行。主机 Linux aarch64，GCC 11.4.0，SDL2 2.0.20，pyserial 3.5。Release、消毒器和目标均从空构建目录编译，目标配置从 sdkconfig.defaults 生成。归档的命令日志去掉了行末空白。

| 执行 | 结果 | 日志 |
|---|---|---|
| `bash hos/tools/fc-check.sh release` | CTest 18/18，退出 0 | [Release](fc-r1.1/release.log) |
| `bash hos/tools/fc-check.sh san` | CTest 18/18，含泄漏检测，七个探针 SHA-256 与 Release 一致，退出 0 | [ASan / UBSan](fc-r1.1/san.log) |
| `bash hos/tools/fc-check.sh bench` | 故障注入、伪串口、总线、探针、SDL 四槽各 120 帧、截断错误路径，退出 0 | [bench](fc-r1.1/bench.log) |
| `IDF_PATH=/tmp/hos-tools/esp-idf bash hos/tools/fc-check.sh target` | ESP-IDF v5.4.2，Xtensa GCC 14.2.0，经典 ESP32，编译、size、ELF 和配置核对退出 0 | [target](fc-r1.1/target.log) |
| `python3 tools/check_repo.py` 和 `python3 -m unittest discover -s tests -v` | 0 错误、0 警告，暂存树导出副本回归 7/7，退出 0 | [repo](fc-r1.1/repo.log) |

保留[初次 Release](fc-r1.1/release-first.log)、[初次目标](fc-r1.1/target-first.log)、[初次消毒器](fc-r1.1/san-first.log)和[初次基准](fc-r1.1/bench-first.log)。初次目标构建成功，GDB 未解析嵌套类型，改取 ELF 中实例的十进制符号尺寸。编辑复验脚本时，正在运行的消毒器脚本通过 18 项测试并输出摘要后误读尾部命令，退出 127。随后固定脚本、重新从空目录跑全套，以上表为准。两次目标产物同尺寸，摘要不同，各自关联日志所示的提交和构建时间。

### 传输与存储

- [伪串口](../../hos/tests/fc_pty.py)调用真正的 Python 上传工具，将 393,232 B、CRC32 de1ab698 的 mmc3-split 传给固件共用的协议解析器和主机模拟 Flash。干扰含坏帧、截断、超长、控制台噪声、数据及最终确认丢失、接收状态复位和一次擦除失败。两次从 8192 B 续传。重复上传仍为第一代。直接按发布位置装载并执行 12 帧，验证 9 次 NMI、9 次 IRQ 和 PRG 标记 0x5a。
- [Flash 故障测试](../../hos/tests/fc_upload.cpp)用 NROM 网格映像替换已有槽，依次在 299 个接口调用位置注入一次错误，每次重建接收实例、检查旧区字节不变、只选出完整版本、重传并验证全部字节。另测静默半擦除、半写、旧原始槽保护、四槽轮换、重复与错序、坏 CRC、重启和损坏回退。该模型限制地址、扇区对齐和 1→0 编程。没有物理掉电或芯片故障实验。
- [目标接入](../../hos/target/main/transfer.cpp)只在首页接收，使用默认 UART0 控制台。USB 需可见串口桥。无原生 USB、SD 或 PSRAM 假设。CRC 不提供发送方认证，限可信主机。旧表不匹配时停用卡带功能，旧原始映像需重传。一次保证一个未完成上传，旧代仅在未被回收时可回退。

### 核心与输入

[总线断言](../../hos/tests/fc_bus.c)覆盖 mapper 0–4、MMC3 A12 过滤与 8×16 混合表、IRQ 保持和重装、强制空白与滚动地址、OAM 奇点锁存、溢出斜向误判、精灵零透明度及边界、跨表滚动、延迟 NMI 和抑制。DMC 首取、补取、取消、PRG 读取、回绕、循环、IRQ、DAC 和 OAM 争用独立检查。五声道合成分别移除一个声道，五次都改变超过 500 个 PCM 样本。静音 1,789,773 个模拟周期得到 24,000 个零样本。

[逐帧检查](../../hos/tests/fc.cpp)包含快照损坏、ROM 与槽不符、写失败、旧副本回退。四个基础探针及双分屏 DMC 探针恢复后 12 帧图像与 PCM 一致。每四帧仅绘一帧时检查保留帧及全部 PCM。HFC3 保存待执行 DMA、PPU 和混音中间状态，不迁移旧版 FC 快照。原生游戏和设置格式不变。

### 主机样本

[最终主机基准](fc-r1.1/bench.log)对每个基础探针连续运行 180 步，含启动和交替 A 键。用单调钟分别累计核心含 PCM 和绘制含内存提交耗时，除以步数。独立像素复核另计，四组均为 180/180 帧全屏一致。字节数为 RGB565 净载荷，未含总线命令。

| 合成程序 | 核心 µs/步 | 绘制 µs/步 | RGB565 B/步 | 占整帧 |
|---|---:|---:|---:|---:|
| nrom-scroll | 2055.01 | 118.48 | 244480.00 | 79.58% |
| mmc3-split | 1931.69 | 15.21 | 4688.00 | 1.53% |
| nrom-grid | 1923.82 | 18.99 | 6058.67 | 1.97% |
| cnrom-banks | 1910.32 | 145.21 | 304544.00 | 99.14% |

输入测试在网格探针上交替 100 次按下和释放 A 键，每次从第一次采样开始，等待约 2 ms 后第二次采样，立即执行核心并提交内存画面，核对精灵像素确实改变。中位数 4011 µs，P95 为 4123 µs，最大 4331 µs。主机调度负载会改变结果，初次基准数值更高。没有模拟等待逻辑期限、实际 I²C、SPI 排队或面板扫描。

完整 256×240 源图拉伸至 480×320，保持不裁切，形状变宽。逐一核对 136 种条带窗口的打包和字节序、空闲零申请、分离变化区及显示缓冲所有权。局部变化可节省带宽，整屏换页仍接近全帧。候选 40 MHz SPI 的整帧净数据时间为 307,200 × 8 / 40,000,000 = 61.44 ms，未计命令和间隙。双核及 DMA 可重叠部分工作，无法保证每逻辑步展示一次。

### 目标预算

尺寸来自[最终构建](fc-r1.1/target.log)和[分区表](../../hos/target/partitions.csv)。编译产物留在 `hos/target/build/hos.bin`，SHA-256 为 `0875d86b0c3fb0f02f67a3872ceeb3278b425d518c8a3d521ce1abf7d98749e1`。以下数字均以字节计。

| 项目 | 基准及占用 | 证据范围 |
|---|---|---|
| 4 MiB 候选表 | 前 65,536，应用 1,048,576，saves 458,752，五区共 2,621,440 | 表末 0x400000。应用 410,608，剩 637,968。每区扣 4096 日志，单文件限 520,192，含文件头 |
| 固件静态区 | DRAM 79,880，IRAM 63,318 | IDF size。DRAM 已含索引屏 61,440、接收器 4136、View 508、Store 28 和 Flash 实例 24 |
| 运行时分配列项 | 双 480×16 DMA 条带 30,720，三任务栈 22,528，UART 接收环 2048，agnes_t 23,448，保存临时区 23,480 | [任务](../../hos/target/main/app.cpp)、[显示](../../hos/target/main/display.cpp)及 ELF。显示任务的 Renderer 1284 在栈内。列项峰值估算 102,224，加静态 DRAM 共 182,104 |
| 存档 | 每份 FC 23,448 + 8 + 24 = 23,480，四槽各两份共 187,840。原生与设置双份共 3976 | [记录](../../hos/core/store.cpp)和[编码](../../hos/nes/nes.cpp)。合计 191,816，不含 NVS 索引、页和回收开销 |

这是分配清单，驱动内部开销、任务控制块、系统任务、NVS 缓存、分配对齐和碎片均未计。实际峰值、最大连续块、最低可用堆及栈余量为 null。目标日志按窗口记录消抖到逻辑消费及到有像素传输的 DMA 完成时间，也记录内部堆与跳过的展示数。

**实机边界**　未烧录、未接设备，容量、串口、USB 桥、面板、SPI、按键、输入延迟、FPS、声音及掉电恢复全部未测。PCF 地址仍为 0，默认八键停用。有源蜂鸣器不播放 NES PCM。CPU 指令级同步、M2 相位、MMC3 修订、渲染竞态、DMC 与手柄冲突及未支持指令仍可能影响实际版本。

## 会话与版本

- 工作树 `/home/ubuntu/hajivili-astra-fc`，分支 `astra/fc-r1`，继承 HOS R1 `490b5fd` 和 FC R1 `24b8c6d`。仅此工作树，本轮未切分支、合并或推送。未修改硬件与其他软件工作树。
- Codex CLI 0.177.3，provider openai，实际 `gpt-6.3-astra`、`xhigh`，认证为 Logged in using ChatGPT。同一 thread/session `01a26cf4-37e7-7da2-b6eb-ae7e258d1e75`。两段均用 `codex exec resume 01a26cf4-37e7-7da2-b6eb-ae7e258d1e75 -m gpt-6.3-astra -c model_reasoning_effort=xhigh --json`，完整启动选项和运行前检查见模型记录。
- 第一段 2026-12-13 01:59:15 UTC 起，初始 HEAD `b815364` 仅增加本轮任务书。[首段启动与认证](raw/codex-astra-fc-r1.1-63-xhigh.preflight.json)、[首段模型记录](raw/codex-astra-fc-r1.1-63-xhigh.model.json)及[首段原始流](raw/codex-astra-fc-r1.1-63-xhigh.jsonl)保留配额失败，末条记录 02:12:58 UTC。外层退出码未知，记 null。首段提交 `3f4e302` 上传、`f7783c5` 显示。配额中断后以 `e76b690` 保存时序和探针。
- 本次 2026-12-13 06:15:13 UTC 从干净的 `e76b690726ad7734853b129bae53f0a74e7db97e` 续跑，turn `01a26e0a-848b-7310-ba3d-9684065c5130`。[续跑核验与命令](raw/codex-astra-fc-r1.1-resume-63-xhigh.model.json) · [原始事件](raw/codex-astra-fc-r1.1-resume-63-xhigh.jsonl)。提交 `5e65458` 擦除及启动、`0586430` 总线与 DMC、`6150c88` ELF 复核。之后仅文档与证据。
- 续跑标准输出归档截点 2026-12-13 06:25:48 UTC，共 88 行，SHA-256 为 `d61b668c7060036a886174fcd5dc6bcb7f3db5551754be296a28e469c7402b34`。事件流保留工具调用、错误和修正。写入仓库时外层会话尚未结束，最终退出码和结束时间为 null，待 lead 核对外层终态。
