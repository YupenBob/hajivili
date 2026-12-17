# HajiVILI-H1 · Astra FC 兼容 R1 运行清单

**software-only · NOT FOR FABRICATION · REVIEW**　兼容候选，待 lead 复核。审批主体为创作者 HajiVILI / HajiVILI_official / Yulsoh & Jutzly。T71、T72、实机与加工门槛保持原状态。

[任务书](../astra-fc-r1-brief.md) · [架构、板型与时序范围](../../hos/ARCHITECTURE.md#nes) · [本地合法文件复核方法](../../hos/README.md) · [第三方许可](../../hos/third_party/README.md)

## 逐标题矩阵

本轮只执行仓库生成的原创诊断程序。没有下载、运行、提交或分发商业 ROM。三档中，“仅核心路径”表示代码路径已实现，“合成测试”表示相应路径已通过自制程序，“商业 ROM 已验证”须另附获授权本地版本、环境、流程、实测进度与异常记录。适配目标沿用任务书，不能由标题或槽号推断所有发行版的板型。

| 槽位与目标 | 目标板型 | 本轮等级 | 主机合成证据 | 尚待合法本地实测 |
|---|---|---|---|---|
| 1 超级马里奥兄弟 | 0 NROM | 合成测试 | `nrom-scroll` 32 KiB PRG，61 次 NMI、61 次精灵零命中后滚动，检查上下区域像素 | 状态栏分割与连续卷轴 |
| 2 超级马里奥兄弟 3 | 4 MMC3 | 合成测试 | `mmc3-split` 256 KiB PRG、128 KiB CHR。61 次 NMI、61 次 IRQ，换页并检查分屏上下像素、PRG 标记和 SRAM 写保护 | 发行板 IRQ 变种、分屏抖动、关卡及音效 |
| 3 坦克大战 | 0 NROM | 合成测试 | `nrom-grid` 16 KiB PRG，手柄 A 改变 DMA 精灵位置，验证 8×16 上下半、零号命中、溢出及第九个精灵不显示 | 密集精灵、地图及输入 |
| 4 冒险岛 | 3 CNROM | 合成测试 | `cnrom-banks` 写 3 与 PRG 字节 2 冲突后读出第 2 页签名，随后轮换四个 8 KiB CHR 页，检查两角像素 | 版本对应的冲突行为、图块与卷轴 |

[探针源](../../hos/tests/fc_roms.hpp)含原创指令、向量、条纹及色块，运行时生成在忽略的构建目录。每个探针从复位执行 64 帧，前六帧用于启动，第 7–64 帧逐帧断言。MMC3 检查第 94 行之前及第 98 行起的色带，未声称中间切换点周期精确。用 RAM 标志等待 NMI，避免在垂直空白起点轮询状态寄存器而抑制中断。抑制行为有单独测试。

## 复现与结果

从工作树根目录运行 [复验脚本](../../hos/tools/fc-check.sh)。主机为 Linux aarch64、GCC 11.4.0、SDL2 2.0.20。主机及目标均从空构建目录复编，目标由默认配置生成。执行记录含时间、受测提交、命令和退出码，归档时去除构建日志行尾空白。

| 命令 | 结果 | 证据 |
|---|---|---|
| `bash hos/tools/fc-check.sh release` | CTest 16/16，退出 0 | [Release](fc-r1/release.log) |
| `bash hos/tools/fc-check.sh san` | ASan、UBSan、泄漏检测 16/16，退出 0，四个探针 SHA-256 与 Release 一致 | [san](fc-r1/san.log) |
| `bash hos/tools/fc-check.sh bench` | 总线、回放、SDL 四槽、截断文件错误路径，退出 0 | [bench](fc-r1/bench.log) |
| `IDF_PATH=/tmp/hos-tools/esp-idf bash hos/tools/fc-check.sh target` | ESP-IDF v5.4.2、Xtensa GCC 14.2.0、经典 ESP32，构建与 size 退出 0。复现时换成本机已有的 SDK 目录 | [target](fc-r1/target.log) |
| `python3 tools/check_repo.py` 及 `python3 -m unittest discover -s tests` | 数据与链接检查 0 错误，0 警告，仓库回归 7/7，退出 0 | [repo](fc-r1/repo.log) |

首次仓库回归在 `build/__pycache__` 下建立测试副本，照片检查器按绝对路径过滤了整个副本。改在工作树内普通目录导出暂存文件，测试副本放同级临时目录，原样复跑。未修改检查器、测试或照片。

- [总线断言](../../hos/tests/fc_bus.c)使用与产品相同的 C 实现，检查 mapper 0–4、MMC1 连续写、MMC3 模式反转、四屏与 SRAM、A12 短脉冲、屏蔽期间 IRQ 保留、空精灵和单层渲染下的行计数。检查滚动跨表像素、调色板读缓冲、零号透明/遮罩/优先级/x=255、斜向溢出、翻转、奇帧和 NMI 边沿。
- 四个基本声道逐个启用后均产生正负 PCM，定序器、长度、包络、扫频、DMC 取样/循环/IRQ 有独立断言。静音运行 1,789,773 个模拟 CPU 周期恰得 24,000 个零样本。没有板端 PCM 输出或听感验收。
- [集成测试](../../hos/tests/fc.cpp)核对损坏副本、较新副本属于其他 ROM、跨槽拒绝、写入失败和恢复后连续 12 帧图像与 PCM 一致。每四帧仅写一帧时，对照保留帧及全部 PCM。FC R1 需新快照，不迁移 HOS R1 的 FC 快照。
- 主机拒绝错误头、长度、扩展容量、非法板型与 RAM 配置。串口抽象只做内存回调测试，覆盖 31 B 短读、传输截断、超容量、写入失败和 CRC 错误。SDL dummy 各槽不限速展示 120 帧，均停留在游戏场景。故意截断的 512 B 样本进入错误页并按预期退出 2。

## 主机基准与目标限制

[基准原始输出](fc-r1/bench.log)中每组 180 步，交替 A 键，含启动。内存 HAL 单调时钟分别累计核心推进含 PCM 收集、局部绘制含内存提交的微秒数，再除以 180。对照绘制、SDL 和 SPI 均不计入这两列。逐像素按源坐标 ⌊256x/480⌋、⌊240y/320⌋ 独立复核，每组 180/180 帧全部 153,600 像素一致。提交量按 RGB565 计算，不含命令。

| 原创探针 | 核心 µs/步 | 绘制 µs/步 | B/步 | 占整帧 |
|---|---:|---:|---:|---:|
| nrom-scroll | 2024.28 | 120.44 | 244480.00 | 79.58% |
| mmc3-split | 1849.09 | 17.37 | 5749.33 | 1.87% |
| nrom-grid | 1843.06 | 18.79 | 7936.00 | 2.58% |
| cnrom-banks | 1814.94 | 143.96 | 304544.00 | 99.14% |

这些是一次主机样本，仅反映对应图案的工作量。分屏探针大部分区域保持静态，换页探针接近全屏变化。测试另核对 36 种条带窗口的原地打包、静止帧零缓冲申请、分离窗口和暂停返回。480×320 非等比全屏保留全部源图，形状变宽。32 位摘要存在碰撞风险。40 MHz 候选 SPI 传一张 307,200 B 整帧的理论净时间为 61.44 ms，含命令和间隙会更久。双核与 DMA 允许重叠部分工作，不能据此承诺帧率。

[目标构建](fc-r1/target.log)生成 `hos/target/build/hos.bin`，390,448 B，SHA-256 为 `8db723dea6d61c0abe9496bd346f3084e64de8dacaecfbc9346b625680d60d1a`。产物留在工作树构建目录。IDF size 报告静态 DRAM 75,520 B、IRAM 58,914 B，ELF 中 agnes_t 23,432 B、Renderer 644 B、View 508 B。按[双核任务](../../hos/target/main/app.cpp)、[显示驱动](../../hos/target/main/display.cpp)和[存档](../../hos/core/store.cpp)估算，静态 DRAM 含待绘索引，另加双 DMA 30,720 B、三栈 22,528 B、活动索引 61,440 B、机器状态 23,432 B、保存临时区 23,464 B，列项合计 237,104 B。未计动态驱动开销和碎片，须实测最大连续块及最低堆余量。

**实机数据均为 null**。没有烧录、通电、面板/PCF 测试或实际 SPI、FPS、输入延迟、音频、掉电恢复测量。4 MiB Flash 与 512 KiB/槽仅为候选分区，PCF 地址默认未知。无 PSRAM/SD 假设。仍需实机复核。指令级同步、DMC DMA 争用、MMC3 修订差异、PPU 竞态和未支持指令都可能影响实际发行版。

## 会话与交付

- 角色 Astra FC 兼容 R1，2026-12-13 01:11:14 UTC 新会话，Codex CLI 0.177.3，provider openai。实际 turn_context 为 `gpt-6.3-astra` / `xhigh`，`codex login status` 返回 Logged in using ChatGPT。thread/session 为 `01a26cf4-37e7-7da2-b6eb-ae7e258d1e75`。
- 目录 `/home/ubuntu/hajivili-astra-fc`，分支 `astra/fc-r1`，初始干净 HEAD `1e39580f5e83fd376f09706d8d01bbd469c9fa6a`，父提交 HOS R1 `490b5fd`。未切换、合并或推送任何分支。
- [启动参数、认证及模型元数据](raw/codex-astra-fc-r1-63-xhigh.model.json)记录完整 argv。主参数为 `codex exec -m gpt-6.3-astra -c model_reasoning_effort=xhigh -C /home/ubuntu/hajivili-astra-fc --json`。原始流来自当次进程标准输出，[事件归档](raw/codex-astra-fc-r1-63-xhigh.jsonl)保留首行非 JSON 诊断及运行中失败与修正。截点 2026-12-13 01:32:32 UTC，共 183 行，SHA-256 为 `2398358744eee45feb30e7690f4df911b8e94bf827714940f159400da1e23e4b`。归档时本轮仍在执行，外层最终退出码与结束时间为 null，待 lead 核对外层终态。
- 提交 `2b86afa` 卡带、PPU、快照与模型证据，`c4686b1` APU、显示和总线，`59ee688` 诊断程序、四槽与回放，最终受测源码 `48016cc42f54b2ba1718a7ec4e4d382cd104ae92`。后续只补文档和证据。无商业素材或 ROM 入库。
