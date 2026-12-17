# HajiVILI-H1 · R3.1.1 正式交审

**NOT FOR FABRICATION　翻面停检 STOP**　2026-12-17 · 哈基维利 / HajiVILI_official · 创作者 Yulsoh & Jutzly

[正式 ZIP](../hardware/assembly/round3.1.1/results/R3.1.1-FORMAL.zip)　[15 页离线装配手册](r3.1.1-assembly-manual.html)　[读图说明与复算命令](../hardware/assembly/round3.1.1/README.md)　[图头修复与复算证据](runs/2026-12-17-astra-r3.1.1-header-fix.md)　[首版运行清单](runs/2026-12-17-codex-astra-r3.1.1.md)

按[最终口径](astra-r3.1.1-brief.md)、[切雕图层规范](r3-layer-spec.md)和[同材试验要求](r3.1.1-laser-notes.md)直接更新正式版。设计图按整板读图面分为 [FRONT](../hardware/assembly/round3.1.1/results/formal/design/R3.1.1-DESIGN-FRONT.dxf) 和 [BACK](../hardware/assembly/round3.1.1/results/formal/design/R3.1.1-DESIGN-BACK.dxf)。三种 REF 仅在设计图。机器候选均为 1:1 mm、AC1024。

| 审查次序 | 整板文件 | 读回结果 |
|---|---|---|
| 1 | [ENGRAVE-BACK](../hardware/assembly/round3.1.1/results/formal/machine/R3.1.1-ENGRAVE-BACK.dxf) · Fill | 内标 1045 环，废边配准 21 环 |
| 2 | 手动翻面后 [ENGRAVE-FRONT](../hardware/assembly/round3.1.1/results/formal/machine/R3.1.1-ENGRAVE-FRONT.dxf) · Fill | 内标 1101 环，废边配准 21 环，外饰 384 环 |
| 3 | 配准停检后 [CUT-FRONT](../hardware/assembly/round3.1.1/results/formal/machine/R3.1.1-CUT-FRONT.dxf) · Line | 68 个孔槽在先，136 条外廓在后。无反面贯通图 |

## 12 月 17 日图头修复

独立复核在 `a08ea32` 发现 ezdxf 两份源码与 wheel 的 RECORD 不符。旧包停止使用。隔离旧依赖后，两套独立安装各自核对原版 ezdxf 1.4.5 的 376 个带摘要文件，含 341 份 Python 源码。wheel SHA-256 为 `70a79ec7d40990f60453e3c87ffe9f668907ee061cf6f4c0a3794d032ec2b40e`。

五张正式图及两份 QUICK 均重新导出。每份原始 HEADER 的 250 个变量名与 R3 MASTER 一致，组码 9 的 `$LIGHTGLYPHDISPLAY` 仅出现一次，紧随组码 280、值 1。相对 `a08ea32`，七图在 HEADER 结束后逐字节相同，验证记录仅变更五项文件摘要。新增[依赖与原始图头检查](../hardware/assembly/round3.1.1/header_guard.py)及[从空目录重建测试](../hardware/assembly/round3.1.1/test_rebuild.py)。修复范围限于文件完整性与可复现性，配准与实物门槛继续保持 STOP。

## 验证结果

- [几何核验](../hardware/assembly/round3.1.1/results/formal/validation.json)与[图层表](../hardware/assembly/round3.1.1/results/formal/layers.csv)记录五图的 SHA-256、层数与实体计数。切雕混层、切层填充、机器 REF 和开口路径均为零。两面独立，反面映回仅用于离线核对。
- 产品背板 F02 的外饰排在整板 FRONT。旧署名的 30 个闭环替换为 Yulsoh & Jutzly 的 48 个真实轮廓。按原像素中心回读新署名 729 格。除署名外的 336 条外饰路径与 R3 完全相同。见手册第 14 页。
- [木件索引](../hardware/assembly/round3.1.1/results/formal/part-index.csv)将 136 件映射到[内标明细](../hardware/assembly/round3.1.1/results/formal/registration.json)。104 件本件有完整号，32 件由配合件标识。四角各 18 层。836 组内标均在 STEP 接合投影内，最小边距 0.325 mm。常规开孔及底部端口斜视采样均无露标，翻错面反例有 11297 次命中。垫按不透明处理，实物板缝与透光情况待核。
- [六站记录](../hardware/assembly/round3.1.1/results/formal/flip-record.json)和[同材矩阵](../hardware/assembly/round3.1.1/results/formal/trial-record.json)保留空值。R3 的 0.10 mm 配准情景仅作离线筛查上限。缺实测或超差均停。最小内标字高 1.075 mm、最窄字列约 0.187 mm，均需同材确认。设备导入、实际工序、CB07 与 CD07 在 F01 窗内的保持、装配和拆检均无实证。

## 边界

分支为 `astra/r3.1.1`。首版从 `fb13cad` 和文档 `4c0694f` 接续至 `d03260d`，本次修复基于 `a08ea32` 追加提交。R3 results 与 `bed1e8e` 一致，R2.2.2、R3、硬件数据和模型相对接续点无变化。保留接续前 `ef1b70d` 既有的署名资料修订。旧 QUICK 文件名只保留正式雕刻图的逐字节副本，正式包未收入。无硬件变更，无实物或审批结论，T62 独立复核与 G2–G6 状态不变。

修复后的正式包 SHA-256 为 `a2fe505eb6074bd58b9075c5883e17b7a6b9ccae9e254ed0ded77e5eff9dc01d`，与独立复核报告中的原版依赖对照包一致。
