<p align="center">
  <img src="docs/brand/star-core-h.svg" width="132" alt="HajiVILI 星核 H" />
</p>

<h1 align="center">HajiVILI-H1</h1>

<p align="center">
  <strong>木质复古像素游戏掌机</strong><br />
  220 × 118 × 40.5 mm · 28 mm 转角 · 4.0" IPS · 双摇杆 · 标准十字 + ABXY 菱形
</p>

<p align="center">
  <img alt="HajiVILI-H1" src="https://img.shields.io/badge/HajiVILI--H1-R2.2.2-542B19?style=for-the-badge" />
  <img alt="NOT FOR FABRICATION" src="https://img.shields.io/badge/NOT_FOR_FABRICATION-concept-B31B1B?style=for-the-badge" />
  <img alt="Codex Astra" src="https://img.shields.io/badge/Codex-gpt--6.3--astra-111111?style=for-the-badge" />
  <img alt="Laser cut" src="https://img.shields.io/badge/2_mm_wood-laser_cut_%2B_engrave-C08A3E?style=for-the-badge" />
  <img alt="MIT License" src="https://img.shields.io/badge/license-MIT-2EA44F?style=for-the-badge" />
</p>

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/hero.jpg" width="100%" alt="HajiVILI-H1 hero render" />
</p>

> **设计状态：R2.2.2 最终美学候选。** 关键尺寸、装配、雕刻与品牌已进入工程复核；**尚未加工放行**。所有文件在审核/实物复核前继续标记 `NOT FOR FABRICATION`。

---

## 一眼看懂

| | |
|---|---|
| **产品** | HajiVILI-H1（木质复古掌机） |
| **团队** | 哈基维利 · `HajiVILI_official` |
| **设计者** | LYP & ZTY |
| **外形** | 220 × 118 × 40.5 mm，28 mm 转角、超椭圆轮廓 |
| **显示** | 4.0" IPS，480 × 320，SPI，无触控 |
| **主控** | ESP32-WROOM-32 30P + 学校扩展板 |
| **操控** | 双 PS2 摇杆；左标准十字（黑）；右 ABXY 菱形（X 黄 / A 红 / B 蓝 / Y 绿） |
| **输入扩展** | PCF8574T 红板，8 键 |
| **声音/灯** | 有源蜂鸣器；红/黄/绿状态灯 |
| **供电** | **无内置电池**，外接创作者认可成品电源；V1 不设计机内充电 |
| **品牌** | 星核 H（E 型），正背统一；三叶草仅历史档案 |
| **制造** | 2 mm 木板，学校激光切割 + 雕刻，AutoCAD 工程图 |

---

## 设计语言

正面以连续外框、双层屏框和 C 方案操控区为核心：八段短弧、八个方向尖点、双中心标记与屏侧星芒，构成克制的复古操控语言。品牌星核 H 位于顶带中央，产品字标压在屏幕下方，底部像素地景与问号方块收住视觉重心。

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/front.jpg" width="49%" alt="HajiVILI-H1 正面" />
  <img src="hardware/assembly/round2.2.2/press/back.jpg" width="49%" alt="HajiVILI-H1 背面" />
</p>

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/desk.jpg" width="100%" alt="HajiVILI-H1 桌面场景" />
</p>

背面把星核 H、产品名、团队标识、设计者与仓库地址收进一块低对比品牌铭牌；连续外框、四角螺丝与可拆背板纳入同一构图。

---

## 细节

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/mark.jpg" width="100%" alt="星核 H 顶带细节" />
</p>

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/plaque.jpg" width="49%" alt="产品铭牌细节" />
  <img src="hardware/assembly/round2.2.2/press/block.jpg" width="49%" alt="问号方块与像素地景" />
</p>

- 星核 H：原始 SVG 路径、evenodd、中央菱形镂空；正面 **11.5 mm**，背面 **20 mm**。
- 产品字标：自绘像素字形，实际雕刻时转为矢量路径，不依赖字体。
- 问号方块、蘑菇、地面、植被、星光共用统一像素网格与线宽。
- C 方案操控区：保留用户确认的短弧、方向尖点、中心标记与屏侧星芒。

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/square.jpg" width="78%" alt="HajiVILI-H1 方形宣传图" />
</p>

---

## 品牌

<p align="center">
  <img src="docs/brand/star-core-h.svg" width="112" alt="星核 H" />
</p>

星核 H 是 HajiVILI 的独立、长期品牌标识，不依赖三叶草。权威源、比例、安全留白、最小尺寸、深浅/单色/像素适配和 Social Preview 统一维护在 **[docs/brand/BRAND.md](docs/brand/BRAND.md)**。

- [品牌资源目录](docs/brand/)
- [权威 SVG](docs/brand/star-core-h.svg)
- [Social Preview 素材](docs/brand/social-preview.png)
- [三叶草历史档案](docs/references/r2/clover-logo.svg)（仅历史，不再现行）

---

## 工程与迭代

| 阶段 | 结果 |
|---|---|
| **R2.2.2** | 星核 H 正背统一；C 操控区保留；481 个机械实体、机身与内部架构不变 |
| **R2.2.1** | C 方案品牌减重；正面三叶草 66%、字标 75.75%、背面三叶草 64% |
| **R2.2** | B + 28 mm + 3.5 方案；连续外框/屏框、像素艺术、四侧/背面完整设计 |
| **R2.1** | C14：220 × 118 × 40.5 mm、四向半径 14 mm、摇杆缝隙 0.50 mm |
| **R2 / R1** | 紧凑布局与元件库研究；R1 A/B 已否决为最终布局，保留研究 |
| **Sol R1** | 9 类元件 + ESP32 组合模型库，G1 模型级验收 |

### 当前状态

- **G2 来料实测**：未完成（硬件到货后回填）。
- **G3 布局选案**：未关闭（C14 / R2.2 / R2.2.1 / R2.2.2 待 York/ZTY + lead 在 G2 后选定）。
- **G6 加工放行**：未开始；`NOT FOR FABRICATION`。
- **R3 可制造性/工程图**：已交审 `astra/r3` `bed1e8e`；MASTER 423×422 mm、136 件、D59/D60/D61 落实；待 T62 独立复核，不合并 main、不放行加工。HOS R1 已交审 `hos/r1` `490b5fd`；ESP-IDF 5.4.2 真实编译，四游戏/全屏主机测试通过，待 T71 独立复核，真机未测。

### 关键工程文件

- [R2.2.2 评审报告](docs/astra-round2.2.2.md)
- [R2.2.2 六面 / 360° 交互](hardware/assembly/round2.2.2/results/index.html)
- [整机 STEP](hardware/assembly/round2.2/results/HajiVILI-H1.step)
- [独立雕刻曲线 STEP](hardware/assembly/round2.2.2/results/engraving.step)
- [R2.2.2 参数化源码与复算](hardware/assembly/round2.2.2/README.md)
- [R3 可制造性任务书](docs/astra-r3-brief.md)
- [R3 激光切雕分层规范](docs/r3-layer-spec.md)
- [任务台账](docs/task-board.md) · [决策记录](docs/design-decisions.md) · [到货测量清单](docs/measurement-plan.md) · [许可与边界](docs/license.md)
- [Sol 元件模型库](hardware/models/) · [G1 验收](docs/sol-r1-acceptance.md)

### 设计边界

- 几何/渲染来自实际 CAD 装配与分层 SVG；宣传图不添加工程中不存在的接口、结构或纹理。
- 摇杆真实回中、屏幕 AA 偏置、线束弯折、28 mm 削角柱保持力、同材雕刻清晰度仍需实物复核。
- 电源、焊接、胶合、激光加工由创作者确认；V1 无内置电池、无充电。

---

## 许可

代码与团队原创工程文件采用 **MIT License**；第三方模块/字体/参考素材保留各自许可。MIT 不构成加工放行，硬件文件继续 `NOT FOR FABRICATION`。详见 [LICENSE](LICENSE) 与 [许可边界](docs/license.md)。

## 团队

**哈基维利** · `HajiVILI_official`  
设计者：**LYP & ZTY**  
仓库：https://github.com/YupenBob/hajivili

<p align="center">
  <sub>NOT FOR FABRICATION · concept / engineering review only · 2026-12-12</sub>
</p>
