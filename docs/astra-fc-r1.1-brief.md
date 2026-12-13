# HajiVILI-H1 · FC 兼容与优化 R1.1

- 基线：`astra/fc-r1` `24b8c6d`；worktree `/home/ubuntu/hajivili-astra-fc`
- 执行：Codex `gpt-6.3-astra` / xhigh；同一 FC 线程续跑
- 目标：补“能玩”的真实阻塞，不继续堆纯合成测试
- 硬边界：不下载/提交/分发商业 ROM；不伪造可玩、FPS、真机

## 优先项

1. **目标端 ROM 装载（最重要）**：无 SD；设计串口/USB 上传 + Flash 分区/校验/断点续传/擦写失败恢复；主机上传工具与协议测试；不假设未确认硬件。
2. **目标性能**：双核任务、SPI DMA、双条带/局部刷新、帧节奏、输入延迟；给 host 基准与目标预算；不把理论 SPI 上限当实测 FPS。
3. **PPU/APU 硬化**：MMC3 A12 IRQ/分屏、CNROM 总线冲突、sprite 0/overflow、滚动、NMI、五通道混音/DMC；补原创探针。
4. **Flash/内存预算**：4 MiB 候选、ROM 分区、快照/存档大小、堆峰值；无 PSRAM。
5. **可复现验证**：R1.1 运行证据、兼容矩阵、限制、目标编译；商业 ROM 仍单列未验证。
6. **不改变** R3/HOS 分支、不 push main。

## 交付

- 代码/测试/文档/目标构建；
- 上传与 Flash 失败路径测试；
- 目标预算与 host 基准；
- 明确哪些是真实测、哪些只是模型/合成。
