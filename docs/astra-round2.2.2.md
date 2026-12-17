# HajiVILI-H1 · R2.2.2 C 星核 H 正背统一评审

**NOT FOR FABRICATION · 2026-12-12 · T57 交 T58 复核 · 未冻结**

[六面与 360°](../hardware/assembly/round2.2.2/results/index.html)　[正面](../hardware/assembly/round2.2.2/results/preview/front.jpg)　[背面](../hardware/assembly/round2.2.2/results/preview/back.jpg)　[独立曲线 STEP](../hardware/assembly/round2.2.2/results/engraving.step)　[分层 SVG 与复算](../hardware/assembly/round2.2.2/README.md)　[运行清单](runs/2026-12-12-codex-astra-r2.2.2-63.md)

按 [D53](design-decisions.md)、[扩展任务书](astra-r2.2.2-brief.md)与[执行单](handoffs/astra-r2.2.2.md)，正面采用 **11.5 mm** 星核 H，背面采用 **20 mm** 同源标志。两面共享 [唯一权威 SVG](brand/star-core-h.svg) 的原始 d、5∶4 比例、深棕 #542B19 和 evenodd 填充规则。中央菱形为透明内孔，露出木色。CAD 中仅有独立曲线，面板保持完整。

![正面光照，星核 H 与 C 控制区](../hardware/assembly/round2.2.2/results/preview/light-front.jpg)

## 构图与取舍

[正面](../hardware/assembly/round2.2.2/results/front-C.svg)与 `93d4b7b` 已保存的正面 SVG 逐字节一致。标志中心 (110, 15) 保持原位。按[视觉参考](references/r2/E-emblem-ref.webp)调整左右双线的节奏，每条长 10.25，上下线宽保持 0.43 / 0.30，净距 1.50，左右镜像。左线到最近灯窗约 4.29，右线到声孔装饰约 11.76。灯组实色较重，右侧声孔和竖线较疏，双线按屏幕中轴对称。灯、声孔和其余图形均未移动。参考图只用于构图判断。

[背面](../hardware/assembly/round2.2.2/results/back.svg)在 (110, 35.6) 比较三个等比宽度。按原字标位置量取边界间距，按[品牌规范](brand/BRAND.md)留出标志宽度的四分之一。以下为设计计算值，长度单位 mm。

| 宽度 | 高度 | 深色面积 mm² | 到字标净距 | 规范留白 |
|---:|---:|---:|---:|---:|
| **20** | **16.0** | **216.00** | **8.54** | **5.00** |
| 21 | 16.8 | 238.14 | 8.14 | 5.25 |
| 22 | 17.6 | 261.36 | 7.74 | 5.50 |

三档都能放下。20 mm 保留最多留白，相比 22 mm 少约 17.4% 深色面积。标志与字标对齐后，字标仍是背面最宽的主要文字。背面短线、星点和四行路径均保持原坐标，逐项核对 `HajiVILI-H1`、`HajiVILI_official`、`Yulsoh & Jutzly`、`https://github.com/YupenBob/hajivili`。

![背面光照，标志与原铭文](../hardware/assembly/round2.2.2/results/preview/light-back.jpg)

## 同尺度对照与层级

![左列历史占位，右列本轮正背实图](../hardware/assembly/round2.2.2/results/preview/compare.jpg)

左列读取 R2.2.1 C 归档投影，以灰框遮住历史标志及其抗锯齿边缘，标注原可见宽度。灰框只在对照板中出现。右列使用本轮完整图层。每个机位使用 2420 × 1320 px、视野宽 242 mm 的同一正投影，再等比例缩小并排。历史原图留在 [R2.2.1 归档](../hardware/assembly/round2.2.1/README.md)，新版转台只含当前七张贴图。

顶带的菱形和像素场景的方格在整机视图中相呼应。正面标志比原轮廓更醒目，保留双线间的木色和中间菱形能减轻连续色块。屏幕仍占据主要暗区。控制区 C 的八段弧、八个尖点、两个中心标与屏侧四颗星全部保留。连续外框、双层屏框、铭牌、地景、问号方块、蘑菇、帽标和四侧保持原稿。

## 最小细节

尺寸取自[实际分层 SVG、CAD 边与透明度检查](../hardware/assembly/round2.2.2/results/validation.json)。坐标为从各面外侧正读，原点在左上，X 向右、Y 向下。形状和比例按源路径严格计算，表中保留三位小数。未实测项目为 `null`。

| 几何量 mm | [正面](../hardware/assembly/round2.2.2/results/E-star-core-H.svg) | [背面](../hardware/assembly/round2.2.2/results/E-star-core-H-back.svg) |
|---|---:|---:|
| 外接框 | 11.500 × 9.200 | 20.000 × 16.000 |
| 菱形横、竖对角线 | 3.067 | 5.333 |
| 菱形对边垂距 | 2.168 | 3.771 |
| H 两侧竖肢宽 | 2.300 | 4.000 |
| 菱形到外缘最窄深色斜带 | 1.626 | 2.828 |
| 竖肢与星尖之间的凹口底宽 | 1.533 | 2.667 |
| 最近图形净距 | 3.250 | 8.543 |
| 规范最小留白 | 2.875 | 5.000 |

- 对每面取比例系数 k = 宽度 / 30。菱形对角线 8k，对边距 8k / √2，最窄斜带 6k / √2，凹口底宽 4k。原始尖角保持尖收，表中带宽指相对边界的距离。按规范将外接框向四侧扩张 0.25 倍标志宽度，均未碰到其他图形。
- 将实际 SVG 分别以 4、8、16 px/mm 读取，正标中心行完全透明的像素数分别为 10、22、46，背标为 20、40、84。两面中心透明度通道值均为 0，竖肢取样均为 255。屏幕预览和材质光照只验证设计层。
- 细节风险集中在 0.30 mm 顶带细线。假设每侧向内收缩 0.12 mm，细线仅余 0.06 mm，收缩 0.16 mm 时可能消失。假设深色每侧向外扩张 0.12 mm，正背菱形对边距仍约 1.93 / 3.53 mm。假设值只用于图形敏感性分析。木纹、边缘扩散和可辨性待审核与同材复核。

## 一致性与结构边界

1. [图层索引](../hardware/assembly/round2.2.2/results/layers.json)记录 29 个命名组，导出前验证 433 条闭合曲线，STEP 回读 4,540 条边、0 实体。XCAF 对照 26 个未改组的 4,480 条边，每边按弧长取五点，全部与归档一致。两枚徽记各 22 条直边，正面双线共 16 条直边。60 条新边与 SVG 展开坐标双向一对一配对，端点最大误差小于 0.000001 mm。此为数据往返误差。
2. [渲染输入](../hardware/assembly/round2.2.2/results/render.json)来自同一份 CAD 装配与分面 SVG。16 px/mm 透明度差异只出现在正面顶带和背面徽记。四侧和帽标逐字节一致。解包浏览器预览，与归档核对 496,308 个顶点记录，逐像素核对新版七张贴图。页眉和图标引用[仓库品牌资源](brand/README.md)。没有上传或更改 GitHub 设置。
3. [机械 STEP](../hardware/assembly/round2.2/results/HajiVILI-H1.step) 的 SHA-256 为 `7a2c8f8be19d63013c3e91f123bf679b6f61e2dddd44da1eeade86eabf9f5fd8`。[结构回读](../hardware/assembly/round2.2.2/results/structure.json)确认 481 个有效实体，165,436 个三角面及位姿与基线一致。机身 220 × 118 × 40.5 mm，角区 28 mm，超椭圆指数 3.5，键组半径 14 mm。原遮蔽圈、内部架构、硬件与无电池外接供电均未变。独立曲线不参与实体布尔。
4. 沿用 [R2.2 装配与维修审计](astra-round2.2.md)的运动、碰撞、线束、原位维修例外、估算重心与天线结论。本轮未重做机械布局或碰撞搜索。供电和安全由创作者确认。T57 提交 T58，T59 待 G2 回填与总控验收。G2、G2b、G3、G6 保持开放。

[归档指纹](../hardware/assembly/round2.2.2/results/archive.json) · [复算入口](../hardware/assembly/round2.2.2/README.md) · **NOT FOR FABRICATION · 无加工文件**
