# T70 · HajiVILI-H1 HOS R1 运行清单与工程自检

**NOT FOR FABRICATION · 软件候选，交 lead 独立复核。** 未关闭 T71、T72 或任何硬件门槛。确认主体为创作者 HajiVILI / HajiVILI_official / Yulsoh & Jutzly。

[运行方法](../../hos/README.md) · [架构、HAL 与内存策略](../../hos/ARCHITECTURE.md) · [第三方许可](../../hos/third_party/README.md) · [要求](../requirements-hos.md)

| 范围 | 2026-12-12 UTC 自检状态 | 可复查证据 |
|---|---|---|
| SDL2 主机 | 已构建运行，Release 与 ASan + UBSan 分别 10/10 项通过，退出码均为 0 | [构建与 CTest 原始输出](hos-r1/host.log) |
| 桌面输入、回放、基准 | 运行完成，退出码 0 | [计时、数据量、内存与通关记录](hos-r1/bench.log) |
| ESP32 编译 | ESP-IDF v5.4.2、Xtensa GCC 14.2.0，从 sdkconfig.defaults 干净构建，build、size 和 ELF 类型检查退出码 0 | [完整日志](hos-r1/esp32.log) |
| 仓库自检 | 数据与链接检查 0 错误、0 警告，7/7 回归测试通过，字形重新生成无差异 | [复核日志](hos-r1/repo.log) |
| 真机 | 未烧录，屏幕、输入、声音、实际 Flash、可用内存、FPS、延迟及断电恢复均为 null | T72 待实物与创作者确认 |
| 商业游戏 | 四个槽位均未验证商业发行版，未提交 ROM | [自编诊断源](../../hos/tests/probe.hpp) |

## 会话和提交

- 渠道为 Codex CLI 0.177.3，provider 为 openai。两段 turn_context 均核为 `gpt-6.3-astra` / `xhigh`。认证检查 `codex login status` 返回 Logged in using ChatGPT。新软件会话与续跑的同一 thread 为 `01a26aeb-9661-7c12-bb89-88962ff23b99`。
- 工作目录 `/home/ubuntu/hajivili-hos-r1`，分支 `hos/r1`。初始 HEAD `d176d428a1da6688e4e82f02fade636ea87b37f4`，15:42:34 UTC 开始，工作区干净。15:43:31 CLI 报额度中断，记录 turn.failed，外层数值退出码未在事件流提供，记为 null。
- 19:36:53 UTC 同一会话继续，继承创作者口径更新，工作区干净，HEAD `bbbc3a27cc43cf1e0f0387bef419e21212f4c55b`。本轮只在软件工作树提交，未切换、改写或合并 R3，无 push。
- 代码提交依次为 `04a5809` 上游与许可、`33fb941` 运行时与四款原生游戏、`897c117` NES、`9c192ac` 目标工程、`424a910` 通关测试、`b09d997f194638fddf6bf37c824b6bcd11fcf962` 最终受测源码。其后调整截图路径、清理上游空行尾空格，补充文档与证据。清理后[复编与检查](hos-r1/recheck.log)退出码为 0，目标二进制 SHA-256 一致。ESP-IDF 构建日志去除行尾空格，CLI 事件原样保留。
- 运行命令主参数见 [初次派发](raw/codex-hos-r1-63-xhigh.launch.model.json)、[续跑派发](raw/codex-hos-r1-63-xhigh-resume.model.json) 与 [实际会话元数据摘录](raw/codex-hos-r1-63-xhigh.model.json)。原始流为 [首次运行](raw/codex-hos-r1-63-xhigh.jsonl) 和 [续跑](raw/codex-hos-r1-63-xhigh-resume.jsonl)。首段保留 CLI 混入的非 JSON 诊断行。续跑流按 20:03:32 UTC 截点原样归档，包含最终编译与基准，捕获时外层进程未结束，外层退出码与最终结束时间均为 null。请由 lead 核对外层最终事件。各子命令退出码单独记录。
- SDK 安装使用外部工作目录 `/tmp/hos-tools/esp-idf`，上游 tag v5.4.2，运行 `./install.sh esp32`。SDK、构建目录、临时 ROM 和存档未加入 Git。

```sh
codex exec -m gpt-6.3-astra -c model_reasoning_effort=xhigh -C /home/ubuntu/hajivili-hos-r1
codex exec resume 01a26aeb-9661-7c12-bb89-88962ff23b99 -m gpt-6.3-astra -c model_reasoning_effort=xhigh
```

## 主机交互与全屏

| 启动器 | 暂停与保存 | 设置 |
|---|---|---|
| ![主页](../preview/hos-r1/launcher.png) | ![暂停](../preview/hos-r1/pause.png) | ![设置](../preview/hos-r1/settings.png) |
| ![存档](../preview/hos-r1/saves.png) | ![关于](../preview/hos-r1/about.png) | ![文件缺失](../preview/hos-r1/error.png) |

| 星核大冒险 | 方块消除 | 像素飞车 |
|---|---|---|
| ![星核](../preview/hos-r1/game1.png) | ![方块](../preview/hos-r1/game2.png) | ![赛车](../preview/hos-r1/game3.png) |
| ![贪吃蛇](../preview/hos-r1/game4.png) | ![卡带库](../preview/hos-r1/library.png) | ![原创 PPU 测试图案](../preview/hos-r1/game5.png) |

[逻辑测试](../../hos/tests/tests.cpp) 分别用两种底色预填绘图区，校验各游戏首帧覆写全部 153600 像素、四边没有附加黑条，静止重绘传输为零。NES 另逐像素对照整数映射。四个原生游戏通过按键序列、寻路或局面搜索完成三关，未直接写入胜利状态。另运行 200000 步随机输入。覆盖消抖、短按、映射、死区、校准、设置重启、损坏副本回退、写入失败与未支持指令退出。

原创诊断程序以 ADC 指令得到 0x3f，轮询手柄 A，根据输入改写 PPU 调色板，验证脉冲输出、CHR 切换、存档恢复与 ROM 不匹配拒绝。上游 MIT 许可见 [agnes LICENSE](../../hos/third_party/agnes/LICENSE)。测试不外推完整 APU、mapper 或商业游戏兼容性。

## 主机基准口径

Ubuntu 22.04 aarch64、GCC 11.4.0、SDL 2.0.20。以下为一次 [bench.sh](../../hos/tools/bench.sh) 的样本，机器负载和窗口后端会改变数值。时间来自单调时钟，非实机指标。

- SDL 软件渲染、dummy 视频和音频、1 倍，六个入口各 300 次不限速提交。main 至首次提交耗时 7.13–13.52 ms，GNU time 的进程峰值 RSS 为 9728–9856 KiB。无输入时部分场景静止，不将不限速循环吞吐量当成游戏帧率。
- 隔离 Xvfb 窗口下，xdotool 通过键盘完成右移、跳跃、暂停、保存、退出。240 次展示、240 逻辑步、跳过展示 0 次，首末展示附近的循环时间 3.985 s，首次展示 84.20 ms。8 次数字按键采样至 SDL_RenderPresent 返回平均 10.81 ms，最大 18.83 ms。结果不含输入设备和面板响应。
- 虚拟手柄在 dummy 后端注入 50 次方向键，固定约 2 ms 两次采样间隔，立即 tick 和展示。P50 为 2.516 ms，P95 为 2.613 ms。该路径没有等下一逻辑周期，与窗口计时分开看。

[动态回放](../../hos/tests/replay.cpp) 走内存 HAL，取 200 步逻辑与增量绘制总时间除以步数，逐帧另做完整重绘校验。下表不含对照绘制、SDL、SPI、物理屏幕。传输量按已提交矩形的 RGB565 字节计算，包含首帧。

| 场景 | 匹配整帧 | 平均计算 µs/步 | 平均像素数据 B/步 | 全量占比 |
|---|---:|---:|---:|---:|
| 星核大冒险 | 200/200 | 189.61 | 221020.8 | 71.95% |
| 方块消除 | 200/200 | 221.72 | 5587.2 | 1.82% |
| 像素飞车 | 200/200 | 147.05 | 206371.2 | 67.18% |
| 贪吃蛇 | 200/200 | 102.28 | 4233.6 | 1.38% |
| NES 诊断图案 | 200/200 | 1546.84 | 21504.0 | 7.00% |

静态图案仅间歇换色。连续滚动可使变化量达到全屏，40 MHz SPI 净传输的上限约为 16.28 整帧/秒。目标游戏逻辑尝试独立推进，实际稳定速率未知。

## ESP32 内存与 Flash

链接及 GDB 类型大小来自 [esp32.log](hos-r1/esp32.log)，运行分配为源码推算。下表不能代替真机堆和任务栈水位。

| 项 | 字节 | 依据与范围 |
|---|---:|---|
| 静态 DRAM | 75520 | IDF size，含 61440 B 待绘 NES 索引、508 B View 和 1024 B 音频 FIFO 等，避免重复相加 |
| 静态 IRAM | 58858 | IDF size 单独报告 |
| DMA 条带 | 30720 | 2 × 480 × 16 × 2，内部可 DMA 堆 |
| 三个任务栈 | 22528 | 输入 4096、显示 6144、运行时 12288，内含 Renderer 644、原生 Game 464 和局部 PCM 等 |
| NES 索引工作区 | 61440 | 仅载入时另分配 256 × 240 |
| NES 机器状态 | 23176 | Xtensa ELF 的 sizeof(agnes_t)，另计上行工作区 |
| NES 快照临时区 | 23208 | 状态加 8 B 标识区和 24 B 记录头，读写期间单份复用 |
| 帧缓冲替代成本 | 307200 | 单张 480×320 RGB565 算术值，目标端未分配 |

以上静态 DRAM 与列明的运行分配在 NES 存档时合计约 236592 B，未计 SDK、NVS、驱动与分配器开销。需实测最大连续空闲块、最低可用堆和栈水位。ROM 用 Flash 只读映射。4 MiB 候选表预留 1536 KiB 应用、448 KiB NVS 存档、4 个 512 KiB ROM 槽。构建产物 hos.bin 实际 386768 B，SHA-256 为 `f772d59f83be0d4e2ba42c9eb068c8879f31c69544488cf16da7d3d3016b34e4`。Flash 容量、PCF 地址与极性、面板初始化与色序、存储装载路径仍需确认。
