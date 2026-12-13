# HajiVILI-H1 · FC 兼容与优化 R1 任务书

- 基线：HOS R1 `hos/r1` `490b5fd`；分支 `astra/fc-r1`；worktree `/home/ubuntu/hajivili-astra-fc`
- 执行：Codex `gpt-6.3-astra` / xhigh，新会话；不接旧 HOS/R3 会话
- 目标：把四个 FC 适配目标做到“模拟器核心可验证地接近可玩”，并给出逐标题兼容矩阵
- 硬边界：**不下载、不提交、不分发任何商业 ROM**；不伪造商业游戏通过

## 四个目标与 mapper

| 标题 | 目标 mapper | 当前风险 |
|---|---|---|
| 超级马里奥兄弟 | 0 / NROM | 核心路径在，缺商业 ROM 验证 |
| 超级马里奥兄弟 3 | 4 / MMC3 | MMC3 IRQ/扫描线、CHR/PRG bank 精度未验证 |
| 坦克大战 | 0 / NROM | 核心路径在，缺商业 ROM 验证 |
| 冒险岛 | 3 / CNROM | 当前 mapper 3 可能被当作 mapper 0；CHR bank 必须真实现 |

## 必须完成

1. 修正 mapper 3/CNROM（CHR bank、镜像、总线冲突）；审计 mapper 0/1/2/4；MMC3 IRQ/扫描线、PRG/CHR bank、镜像、SRAM。
2. PPU：sprite 0 hit、sprite overflow、8×16 sprite、滚动、NMI 时序、调色板、逐像素输出；补可验证的原创测试 ROM。
3. APU：至少 pulse×2、triangle、noise、frame counter、混音/采样；DMC 可列为未完成，但不得静默假音频。
4. ROM 装载：host 文件、目标分区/串口抽象；不假设 SD/PSRAM；校验 iNES/NES2.0 边界；商业 ROM 只允许用户本地提供。
5. 目标性能：双核任务、SPI DMA、分块/局部刷新、480×320 全屏无黑边；输出真实基准，不承诺未实测 60fps。
6. 测试：原创/合法测试 ROM；mapper、PPU、APU、存档、ROM 错误路径；四个目标逐项标记“仅核心路径/合成测试/商业 ROM 已验证”三档。
7. 文档：兼容矩阵、限制、如何用用户本地 ROM 验证、目标构建；所有结果标 `NOT FOR FABRICATION` / software-only。

## 禁止

- 下载/提交 Mario、SMB3、Battle City、Adventure Island 或任何商业 ROM；
- 用截图/视频/假日志冒充兼容通过；
- 改硬件、假设 PSRAM/SD、牺牲全屏；
- push main、改 R3/HOS 分支。

## 交付

- `astra/fc-r1` 上可构建代码、测试、基准、兼容矩阵、运行证据；
- 目标 `hos.bin` 真实编译（若 ESP-IDF 可用）；
- 明确“能玩”只在有合法 ROM 实测后才可写；当前最多写“兼容候选”。
