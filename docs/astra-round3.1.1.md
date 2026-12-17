# HajiVILI-H1 · R3.1.1 正式交审

**NOT FOR FABRICATION　翻面停检 STOP**　2026-12-17 · 哈基维利 / HajiVILI_official · 创作者 Yulsoh & Jutzly

[正式 ZIP](../hardware/assembly/round3.1.1/results/R3.1.1-FORMAL.zip)　[15 页离线装配手册](r3.1.1-assembly-manual.html)　[读图说明与复算命令](../hardware/assembly/round3.1.1/README.md)　[运行清单](runs/2026-12-17-codex-astra-r3.1.1.md)

按[最终口径](astra-r3.1.1-brief.md)、[切雕图层规范](r3-layer-spec.md)和[同材试验要求](r3.1.1-laser-notes.md)直接更新正式版。设计图按整板读图面分为 [FRONT](../hardware/assembly/round3.1.1/results/formal/design/R3.1.1-DESIGN-FRONT.dxf) 和 [BACK](../hardware/assembly/round3.1.1/results/formal/design/R3.1.1-DESIGN-BACK.dxf)。三种 REF 仅在设计图。机器候选均为 1:1 mm、AC1024。

| 审查次序 | 整板文件 | 读回结果 |
|---|---|---|
| 1 | [ENGRAVE-BACK](../hardware/assembly/round3.1.1/results/formal/machine/R3.1.1-ENGRAVE-BACK.dxf) · Fill | 内标 1045 环，废边配准 21 环 |
| 2 | 手动翻面后 [ENGRAVE-FRONT](../hardware/assembly/round3.1.1/results/formal/machine/R3.1.1-ENGRAVE-FRONT.dxf) · Fill | 内标 1101 环，废边配准 21 环，外饰 384 环 |
| 3 | 配准停检后 [CUT-FRONT](../hardware/assembly/round3.1.1/results/formal/machine/R3.1.1-CUT-FRONT.dxf) · Line | 68 个孔槽在先，136 条外廓在后。无反面贯通图 |

## 验证结果

- [几何核验](../hardware/assembly/round3.1.1/results/formal/validation.json)与[图层表](../hardware/assembly/round3.1.1/results/formal/layers.csv)记录五图的 SHA-256、层数与实体计数。切雕混层、切层填充、机器 REF 和开口路径均为零。两面独立，反面映回仅用于离线核对。
- 产品背板 F02 的外饰排在整板 FRONT。旧署名的 30 个闭环替换为 Yulsoh & Jutzly 的 48 个真实轮廓。按原像素中心回读新署名 729 格。除署名外的 336 条外饰路径与 R3 完全相同。见手册第 14 页。
- [木件索引](../hardware/assembly/round3.1.1/results/formal/part-index.csv)将 136 件映射到[内标明细](../hardware/assembly/round3.1.1/results/formal/registration.json)。104 件本件有完整号，32 件由配合件标识。四角各 18 层。836 组内标均在 STEP 接合投影内，最小边距 0.325 mm。常规开孔及底部端口斜视采样均无露标，翻错面反例有 11297 次命中。垫按不透明处理，实物板缝与透光情况待核。
- [六站记录](../hardware/assembly/round3.1.1/results/formal/flip-record.json)和[同材矩阵](../hardware/assembly/round3.1.1/results/formal/trial-record.json)保留空值。R3 的 0.10 mm 配准情景仅作离线筛查上限。缺实测或超差均停。最小内标字高 1.075 mm、最窄字列约 0.187 mm，均需同材确认。设备导入、实际工序、CB07 与 CD07 在 F01 窗内的保持、装配和拆检均无实证。

## 边界

工程提交为 `d03260d`，分支 `astra/r3.1.1`。本次从 `fb13cad` 和后续文档至 `4c0694f` 接续。R3 results 与 `bed1e8e` 一致，R2.2.2、R3、硬件数据和模型相对接续点无变化。保留接续前 `ef1b70d` 既有的署名资料修订。旧 QUICK 文件名只保留正式雕刻图的逐字节副本，正式包未收入。无硬件变更，无实物或审批结论，T62 独立复核与 G2–G6 状态不变。

正式包 SHA-256 为 `bb96114b30634a1ca63e5624bc6343acd777c925b3b97524c2e400ea0bcd6421`。
