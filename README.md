<p align="center">
  <img src="docs/brand/star-core-h.svg" width="132" alt="HajiVILI 星核 H" />
</p>

<h1 align="center">HajiVILI-H1</h1>

<p align="center">
  <strong>木质复古像素掌机 · 从 2 mm 木板到 480 × 320 屏幕</strong><br />
  220 × 118 × 40.5 mm · 28 mm 转角 · 4.0" IPS · 双摇杆 · 标准十字 + ABXY 菱形
</p>

<p align="center">
  <img alt="R2.2.2 accepted" src="https://img.shields.io/badge/R2.2.2-accepted-542B19?style=for-the-badge" />
  <img alt="R3.1.1 STOP" src="https://img.shields.io/badge/R3.1.1-STOP-B31B1B?style=for-the-badge" />
  <img alt="HOS R2 host-only" src="https://img.shields.io/badge/HOS_R2-host_only-1F6FEB?style=for-the-badge" />
  <img alt="FC R1.1 synthetic-only" src="https://img.shields.io/badge/FC_R1.1-synthetic_only-6F42C1?style=for-the-badge" />
  <img alt="NOT FOR FABRICATION" src="https://img.shields.io/badge/NOT_FOR_FABRICATION-candidate-B31B1B?style=for-the-badge" />
  <br />
  <img alt="Laser cut" src="https://img.shields.io/badge/2_mm_wood-laser_cut_%2B_engrave-C08A3E?style=for-the-badge" />
  <img alt="480 x 320" src="https://img.shields.io/badge/480%C3%97320-fullscreen-0B7285?style=for-the-badge" />
  <img alt="MIT License" src="https://img.shields.io/badge/license-MIT-2EA44F?style=for-the-badge" />
</p>

<p align="center">
  <img src="docs/preview/r3.1.1/hero.png" width="100%" alt="HajiVILI-H1 R3.1.1 官方 hero 渲染" />
</p>

<p align="center">
  <sub>R3.1.1 官方外观渲染：正面与 R2.2.2 验收基线一致，背面仅将设计者署名更新为 Yulsoh & Jutzly。NOT FOR FABRICATION。</sub>
</p>

> **当前状态（2026-12-18）**：R2.2.2 已验收，是外观与品牌基线。R3.1.1 正式版在 `astra/r3.1.1` @ `13cf769`，状态 **STOP**：3 张机器 DXF、136 件木件、836 组安装辅助标记、15 页离线 HTML 手册，仅背面设计者署名由旧版改为 **Yulsoh & Jutzly**。翻面顺序为背 Fill → 正 Fill → 最后 CUT Line，无 CUT-BACK；图头修复后，verify2 `0a7de2b` 与 verify3 `84f4de5` 两道独立核验均通过（文件、重建与预览来源）；文件核验不等于实物或加工放行，仍待同材试切、翻面记录与创作者确认，`NOT FOR FABRICATION`。R3（`astra/r3` @ `bed1e8e`）、HOS R1（`hos/r1` @ `490b5fd`）、HOS R2（`hos/r2` @ `5c45780`）与 FC R1/R1.1（`astra/fc-r1` @ `5050e00`）也都是交审候选：HOS R1/R2 只有主机与编译验证，HOS R2 的 USB / Wi-Fi / FPS / 延迟为 null；FC R1/R1.1 只有合成 mapper 测试（R1.1 18/18、410,608 B），无商业 ROM、无实机。审批主体：创作者 **HajiVILI / HajiVILI_official / Yulsoh & Jutzly**。

R2.2.2 回答它长什么样；R3 / R3.1.1 回答木壳如何从 136 件装起来；HOS R1 / R2 回答开机之后是什么样、如何串流；FC R1 / R1.1 回答 NES 兼容能力目前到哪一步。四条线共用同一个星核 H、同一组 220 × 118 × 40.5 mm 外廓，以及同一套「先证据、后结论」的工程门槛。

| **136** | **3** | **836** | **15** |
|:---:|:---:|:---:|:---:|
| R3.1.1 木件 | 机器 DXF | 安装辅助标记组 | 离线手册页数 |

| **480 × 320** | **4** | **30 Hz** | **410,608 B** |
|:---:|:---:|:---:|:---:|
| 全屏画布 | 原生游戏 | 主机回环串流 | FC R1.1 目标镜像 |

<p align="center"><sub>410,608 B 为 FC R1.1 目标应用镜像；30 Hz 为主机 PTY / UDP 回环定时回放，不是实机帧率。数字来自 R3.1.1 / HOS R2 / FC R1.1 交审材料；不构成加工放行、真机性能或商业兼容性承诺。</sub></p>

---

## 四条工程线

| 线索 | 现在的交付 | 状态 |
|---|---|---|
| **外观 · R2.2.2** | 星核 H 正背统一；C 操控区；28 mm 转角；481 个机械实体；真实 CAD 宣传图 | **已验收** |
| **木壳 · R3 / R3.1.1** | R3 136 件混合木壳；R3.1.1 三张机器 DXF、836 组建标记、15 页手册，仅背署名更新 | **R3 T62 待复核；R3.1.1 文件核验通过 · T78 待实物 · STOP** |
| **系统 · HOS R1 / R2** | HOS R1 SDL2 主机 + ESP-IDF 目标编译；HOS R2 主机 30 Hz 串流回环、三种目标编译 | **T71 / T76 待复核；真机项 null** |
| **兼容 · FC R1 / R1.1** | 四标题 mapper 合成探针；R1 16/16、R1.1 18/18；410,608 B；无商业 ROM | **T74 待复核；合成测试级** |

---

## R2.2.2 · 已验收的复古外观

R2.2.2 是当前外观与品牌基线。正面以连续外框、双层屏框和 C 方案操控区为核心：八段短弧、八个方向尖点、双中心标记与屏侧星芒。品牌星核 H 位于顶带中央，产品字标压在屏幕下方，底部像素地景与问号方块收住视觉重心。

<p align="center">
  <img src="docs/preview/r3.1.1/front.png" width="49%" alt="HajiVILI-H1 官方正面渲染" />
  <img src="docs/preview/r3.1.1/back.png" width="49%" alt="HajiVILI-H1 官方背面渲染" />
</p>

<p align="center">
  <sub><strong>正面</strong>：11.5 mm 星核 H、C 操控区、像素地景 · <strong>背面</strong>：20 mm 星核 H、Yulsoh & Jutzly 设计者署名与低对比品牌铭牌。使用 R3.1.1 官方渲染；正面沿用 R2.2.2 验收基线，背面只更新设计者署名。</sub>
</p>

R2.2.2 验收时的旧背面渲染含旧署名，只保留为历史档案，不再进入现行 README 或宣传展示；现行背面一律以 R3.1.1 官方 `back.png` 为准。以下 R2.2.2 留存渲染不显示背面署名，外形与 R3.1.1 相同。

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/desk.jpg" width="100%" alt="HajiVILI-H1 桌面场景" />
</p>

<p align="center">
  <sub>桌面场景。渲染来自实际 CAD 装配与雕刻层，不添加工程中不存在的接口、结构或纹理。</sub>
</p>

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/mark.jpg" width="100%" alt="星核 H 顶带细节" />
</p>

<p align="center">
  <sub>顶带：星核 H、状态灯、像素噪点与短弧构成克制的复古控制语言。</sub>
</p>

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/plaque.jpg" width="49%" alt="产品铭牌细节" />
  <img src="hardware/assembly/round2.2.2/press/block.jpg" width="49%" alt="问号方块与像素地景" />
</p>

<p align="center">
  <sub><strong>铭牌</strong>：HajiVILI-H1 / HajiVILI_official / Yulsoh & Jutzly / 仓库地址 · <strong>像素地景</strong>：问号方块、蘑菇、地面与植被共用一套网格</sub>
</p>

- 星核 H：原始 SVG 路径、evenodd、中央菱形镂空；正面 **11.5 mm**，背面 **20 mm**。
- 产品字标：自绘像素字形，实际雕刻时转为矢量路径，不依赖字体。
- 问号方块、蘑菇、地面、植被、星光共用统一像素网格与线宽。
- C 方案操控区：保留短弧、方向尖点、中心标记与屏侧星芒；键位为标准十字 + ABXY 菱形。

<p align="center">
  <img src="hardware/assembly/round2.2.2/press/square.jpg" width="72%" alt="HajiVILI-H1 方形宣传图" />
</p>

<p align="center">
  <sub>方形宣传图。外观验收不等于加工放行：G2 / G2b / G3 / G6 仍未关闭。</sub>
</p>

### 星核 H · 一个标识，贯穿软硬

<p align="center">
  <img src="docs/brand/star-core-h.svg" width="112" alt="星核 H" />
</p>

星核 H（E 型）是 HajiVILI 的独立、长期品牌标识，不依赖三叶草。它同时被用于 11.5 mm 的正面雕刻设计、20 mm 的背面铭牌与 HOS 的 480 × 320 像素界面；HOS 的 30 × 24 白色星核 H 直接由同一份 SVG 提取，不重绘。从木壳顶带到 HOS 首页，第一眼都是同一个星核 H。

- 权威源：[`docs/brand/star-core-h.svg`](docs/brand/star-core-h.svg)；几何、留白、最小尺寸与深色/单色/像素适配见 [BRAND.md](docs/brand/BRAND.md)。
- 硬件：正面 11.5 mm、背面 20 mm；evenodd，中央菱形保留木材本色。
- 数字：favicon 16 / 32 / 64 / 180 px；Social Preview 1280 × 640。
- 历史三叶草只作档案，不再进入现行产品、页面或宣传图。
- 设计者署名：**Yulsoh & Jutzly**。R3.1.1 只在背面更新该署名，其他名称与 336 条外饰路径保持与 R3 一致。

---

## R3 · 136 件木壳，装进一张 423 × 422 mm 大板

R3 没有重画外形。它把 R2.2.2 的 220 × 118 × 40.5 mm 拆成一套混合木壳：四角各 18 片层叠，四条直板合框，正面固定，背面四颗螺钉可拆。外壳、托架、暗片与屏轨一共 136 件；每一件都有唯一编号与正读面，113 片带内部定位十字，23 片立板由相邻承板定位。

<p align="center">
  <img src="docs/preview/r3/hero.jpg" width="100%" alt="R3 混合木壳总装" />
</p>

<p align="center">
  <sub>R3 总装：混合木壳、键组、双摇杆、4.0" 屏与侧向接口。真实 CAD 渲染，非概念图。</sub>
</p>

| 项目 | 数值 |
|---|---|
| 木件 | **136 件**：6 块外板 + 72 片角片 + 58 件内支承 |
| 层叠 | 四角各 18 片；角组名义厚 36.472 mm |
| MASTER | **423 × 422 mm**；件距 5、四边留 8 |
| 占料 | **0.1785 m²**；净件 0.0845 m² |
| 框内余料 | **52.69%**（含可复用边角与切缝预算） |
| 对比四张 A3 | 0.499 m² → 少占 0.3205 m²（**−64.22%**） |
| 数字交付 | 222 个独立 STEP；设计 / 机器各 149 幅 DXF；6 张雕刻 SVG |
| 图纸 | 6 份 PDF，共 **176 页**；A1 MASTER 两面 + A4 施工方案 12 页 |
| 紧固 / 走线 | 14 对 M2；41 处贴合垫；21 段线道 |

<p align="center">
  <img src="docs/preview/r3/front.jpg" width="100%" alt="R3 正视图" />
</p>

<p align="center">
  <sub>R3 正视：外廓、按键与星核 H 延续 R2.2.2；木壳改为面向制造的层叠角片 + 直板合框。背面以 R3.1.1 官方 `back.png` 为准。</sub>
</p>

<p align="center">
  <img src="docs/preview/r3/exploded.jpg" width="100%" alt="R3 装配分组爆炸图" />
</p>

<p align="center">
  <sub>装配分组爆炸：F01 前板、前组与屏、四角合框、M/E 共架、F02 背板。爆炸间距只用于识别，不代表装配顺序。</sub>
</p>

<p align="center">
  <img src="docs/preview/r3/MASTER.png" width="49%" alt="R3 MASTER 大板套排" />
  <img src="docs/preview/r3/MASTER-I.png" width="49%" alt="R3 MASTER-I 内面定位" />
</p>

<p align="center">
  <sub><strong>MASTER</strong> 正面套排与件号表 · <strong>MASTER-I</strong> 六块外板内面定位。审阅用预览，不是加工文件；原大图见分支 PDF。</sub>
</p>

### D59 · 一张大板，两面套排

- MASTER 占 **423 × 422 mm** 局部框，件距 5、四边留 8；35 对角片按原正读面交错 9.1，CB07 与 CD07 放进 F01 屏窗余料，仍是独立件。
- MASTER 正读面落 188 个内件十字，MASTER-I 只给 6 块外板的内面 43 个十字；合计 **231 个**内部定位十字（每处为一对短线）。
- 翻面点 `U′ = 423 − U`，V 不变；整板翻面需按实际幅面重算局部框左缘，不能按 3 m 代入。
- 原图保留 `REF_DIM` / `REF_PART_NO` / `REF_NOTES`；机器副本只留 `CUT_*` / `ENGRAVE_*` / `MARK_POSITION`（仅内部），不带尺寸、件号、图框与说明。

### D60 · 一份能落地的施工方案

- A4 施工方案 12 页：备料、MASTER 与材料预算、分层 / 镜向 / 分件、四角干装、合框、前组、双轴 / 共架 / 线束、金属例外与可拆背板、质量门、现场安全、返工与维修。
- 先干装再上胶；F02 背板全程无胶；背板按 HBA → HBC → HBB → HBD 对角复核，先全部对正再分轮均匀压合。
- 单台人工 **250–420 分钟**（规划值，可信度低）；G2 / G2b / G3–G6 逐门留记录。
- 切缝、胶层、屏偏、螺母止转与木桥强度都要 T50b 实测回填；未签字前不进入正式批次。

### D61 · 少金属，木头自己咬合

- 木质结构优先 **PVA / 木工乳胶**；木靠模、垫板、配重、胶带和橡皮筋替代金属夹具。
- 热熔胶只作临时或非承力点固；接口、维修边界与 F02 禁用。
- 金属只保留 **14 对**可拆 / 维修紧固件：4 × M2×9、2 × M2×7、8 × M2×5；不新增永久金属角柱。
- 例外必须说明不可避免性；扭矩、循环次数与复查间隔均为 `null`，待同材试样和创作者确认。

### 交审前，先让几何自己说话

- 名义装配筛查 **208,468 对**，679 对进入 OCCT 求交；**128 处**正体积交叠全部归类，未解释交叠 **0**。
- 摇杆背暗片局部让位后，轴向各扩 0.20 的净空由 **0.128** 提升至 **0.521 mm**。
- 斜视抽查为 6,944 个开孔采样点建立 8,020,320 对候选方向；名义合盖状态未见内部标记外露。
- 回读 149 对 DXF、222 个 STEP、6 张 SVG 与 176 页 PDF；567 个文件摘要登记。

> **T61 → T62**：R3 交付在 `astra/r3` @ `bed1e8e`，等待 T62 独立交叉复核；不合并 main、不放行加工。实木厚度、胶层、切缝、屏偏与锁母止转仍需 G2 / G2b / T50b 实测和创作者签字。`NOT FOR FABRICATION`。R3.1.1 在其上只改背面署名、补充安装标记与机器分层，保留同一几何与 136 件结构。
>
> [R3 工程报告](https://github.com/YupenBob/hajivili/blob/astra/r3/docs/astra-round3.md) · [施工方案](https://github.com/YupenBob/hajivili/blob/astra/r3/docs/r3-construction-plan.md) · [工程包](https://github.com/YupenBob/hajivili/blob/astra/r3/hardware/assembly/round3/README.md) · [MASTER PDF](https://github.com/YupenBob/hajivili/blob/astra/r3/hardware/assembly/round3/results/MASTER.pdf)

---

## R3.1.1 · 正式交审版（STOP）

R3.1.1 是 R3 的正式交审修订：三张机器 DXF 按整板读图面拆成**背面雕刻 Fill、正面雕刻 Fill、最后 CUT Line**，只补安装辅助标记与背面设计者署名。几何仍是 136 件、四角各 18 层；104 件本件有完整件号，32 件由配合件标识；836 组安装辅助标记均在 STEP 接合投影内，最小边距 **0.325 mm**。**不会自动双面配准**：背 Fill → 手动翻面 → 正 Fill → 六站配准停检 → CUT-FRONT 最后，**无 CUT-BACK**。

独立复核发现首版 `a08ea32` 所用依赖的源码摘要与 wheel 记录不符，导致七张 DXF 图头异常，旧包停止使用。修复提交 `13cf769` 用原版 ezdxf 1.4.5 重新导出七张图，几何、图层与实体区逐字节保留。verify2 `0a7de2b`（FORMAL 0/16、QUICK 0/3 差异）与 verify3 `84f4de5` 交叉核验均通过，覆盖依赖、图头、重建字节、手册与三张官方预览的来源。**修复只涉及文件完整性与可复现性**，不改变试切、翻面、实物、装配或审批门槛；状态仍为 **STOP**、`NOT FOR FABRICATION`。

<p align="center">
  <img src="docs/preview/r3.1.1/front.png" width="49%" alt="R3.1.1 官方正面渲染" />
  <img src="docs/preview/r3.1.1/back.png" width="49%" alt="R3.1.1 官方背面渲染" />
</p>

<p align="center">
  <img src="docs/preview/r3.1.1/hero.png" width="100%" alt="R3.1.1 官方 hero 渲染" />
</p>

<p align="center">
  <sub>R3.1.1 官方渲染：仅 F02 背板设计者署名由旧版改为 <strong>Yulsoh & Jutzly</strong>；其他名称、星核 H、外廓与 336 条外饰路径不变。</sub>
</p>

<p align="center">
  <sub>官方三图：front / back 各 3080 × 1680，hero 3200 × 1800；由总装 STEP 与正式 DXF 渲染，来源与 SHA-256 见 <a href="docs/preview/r3.1.1/README.md">预览说明</a>与 <a href="docs/preview/r3.1.1/manifest.json">manifest</a>。</sub>
</p>

| 项目 | 交审结果 |
|---|---|
| 分支 / 提交 | `astra/r3.1.1` @ `13cf769`；状态 **STOP** |
| 机器图 | **3 张 DXF**：`ENGRAVE-BACK`（Fill，1066 环）→ `ENGRAVE-FRONT`（Fill，1506 环）→ `CUT-FRONT`（Line，204 环：68 孔槽 + 136 外廓） |
| 木件 | **136 件**；四角各 18 层；104 件本件有完整号，32 件在承件查号 |
| 安装辅助 | **836 组**；标记位于 STEP 接合投影内，最小边距 **0.325 mm** |
| 背面署名 | 仅 F02：旧署名 30 个闭环 → Yulsoh & Jutzly 的 48 个真实轮廓；按原像素中心回读 729 格 |
| 手册 | **15 页**离线 HTML；支持查 136 件、翻面标记与 A4 横向打印 |
| 官方渲染 | **3 张 PNG**：front / back 3080 × 1680，hero 3200 × 1800；[来源与清单](docs/preview/r3.1.1/README.md) |
| 独立核验 | verify2 `0a7de2b` 与 verify3 `84f4de5` 两道文件/重建/预览来源核验通过；不解除 STOP |
| 停检 / 放行 | 缺同材实测、六站记录或超差即停；未试切、未放行，`NOT FOR FABRICATION` |

### 设计图、机器图与翻面

- 设计图保留 `REF_DIM` / `REF_PART_NO` / `REF_NOTES` 与参考图框；机器图只含 `ENGRAVE_*` / `CUT_*` 与审图注释，不带尺寸、件号、REF、文字实体或光栅。
- 三张机器图均为 AC1024、1:1 mm、423 × 422 mm 局部框；正面与背面独立读图，背面已按 `X′ = 423 − X` 映回，仅用于离线核对。
- 六站翻面停检（四角 + 上下边中点）每面 21 环废边配准；记录表保留空值，缺板号、复核人、点位、不确定度或创作者批准限值即停。0.10 mm 只是离线筛查上限，不是已批准公差。
- `CB07` / `CD07` 位于 F01 窗口内，窗口释放后的保持与移片风险尚未关闭；保持停切。内标最小字高 1.075 mm、最窄字列约 0.187 mm，需同材试切确认。
- 正式包 SHA-256：`a2fe505eb6074bd58b9075c5883e17b7a6b9ccae9e254ed0ded77e5eff9dc01d`（独立重建差异 0/16；QUICK 0/3，成员 16/16 一致）。

> **T77 → T78**：R3.1.1 交付在 `astra/r3.1.1` @ `13cf769`；verify2 / verify3 已通过文件核验，T78 仍待同材试切、翻面记录、实物遮蔽与创作者确认；该分支不合并 main、不放行加工。T62 与 G2–G6 状态不变。`NOT FOR FABRICATION`。
>
> [R3.1.1 工程报告](https://github.com/YupenBob/hajivili/blob/13cf769/docs/astra-round3.1.1.md) · [15 页离线手册](https://github.com/YupenBob/hajivili/blob/13cf769/docs/r3.1.1-assembly-manual.html) · [正式 ZIP](https://github.com/YupenBob/hajivili/blob/13cf769/hardware/assembly/round3.1.1/results/R3.1.1-FORMAL.zip) · [读图说明与复算](https://github.com/YupenBob/hajivili/blob/13cf769/hardware/assembly/round3.1.1/README.md) · [图头修复记录](https://github.com/YupenBob/hajivili/blob/13cf769/docs/runs/2026-12-17-astra-r3.1.1-header-fix.md) · [verify2 报告](https://github.com/YupenBob/hajivili/blob/0a7de2bc18c353e9af2a485defe46ec13d08fe48/docs/runs/2026-12-17-verify2-r3.1.1.md) · [verify3 报告](https://github.com/YupenBob/hajivili/blob/84f4de59018ff34d1edfd872ee6487133d362403/docs/runs/2026-12-17-verify3-r3.1.1.md)

---

## HOS R1 · 480 × 320 的掌机系统

HOS R1 是 HajiVILI-H1 的软件候选。同一份 C/C++ 源码，桌面用 SDL2，目标用 ESP-IDF 5.4.2；固定在 480 × 320 RGB565 画布上，中文界面全屏显示，四款原生游戏各三关，另留四个 NES 卡带槽位。四款原创游戏是首页主角；NES 适配是单独能力，商业 ROM 与兼容性仍不在本轮结论里。

<p align="center">
  <img src="docs/preview/hos-r1/launcher.png" width="90%" alt="HOS R1 启动器" />
</p>

<p align="center">
  <sub>SDL2 主机实帧：中文首页、四个原生游戏、卡带库入口与底部操作提示。</sub>
</p>

<p align="center">
  <img src="docs/preview/hos-r1/game1.png" width="49%" alt="星核大冒险" />
  <img src="docs/preview/hos-r1/game2.png" width="49%" alt="方块消除" />
</p>

<p align="center">
  <sub><strong>星核大冒险</strong>：三关平台跳跃，踩怪、收集晶石、到达星门 · <strong>方块消除</strong>：消去同色方块，空隙下落合并，B 可撤回</sub>
</p>

<p align="center">
  <img src="docs/preview/hos-r1/game3.png" width="49%" alt="像素飞车" />
  <img src="docs/preview/hos-r1/game4.png" width="49%" alt="贪吃蛇" />
</p>

<p align="center">
  <sub><strong>像素飞车</strong>：三段赛道，转向、加速、刹车与耐久 · <strong>贪吃蛇</strong>：三关、每关八枚果实，避开边缘、身体与石墙</sub>
</p>

<p align="center">
  <img src="docs/preview/hos-r1/pause.png" width="32%" alt="暂停与保存" />
  <img src="docs/preview/hos-r1/settings.png" width="32%" alt="设置" />
  <img src="docs/preview/hos-r1/library.png" width="32%" alt="卡带库" />
</p>

<p align="center">
  <sub><strong>暂停与保存</strong> · <strong>设置</strong>（死区可调、键位交换、摇杆校准） · <strong>卡带库</strong>。卡带库仅显示适配目标，需自备合法 iNES 文件；仓库不附商业 ROM。</sub>
</p>

| 项目 | 交审结果 | 证据 / 边界 |
|---|---|---|
| 桌面主机 | SDL2 / CMake / Ninja；Release 与 ASan + UBSan 各 **10/10** | 退出码 0 |
| 目标编译 | ESP-IDF **5.4.2** / Xtensa GCC **14.2.0**；干净构建 | build、size、ELF 检查退出码 0 |
| 固件 | `hos.bin` **386,768 B**（约 378 KiB） | SHA-256 已登记 |
| 画布 | **480 × 320** RGB565；中文 14 / 18 / 26 px 字形；无系统栏 | 全屏像素校验 |
| 原生游戏 | **4 款 × 3 关**；200,000 步随机输入 | 按键序列 / 寻路 / 局面搜索 |
| 渲染 | 首帧 153,600 像素全覆写；静止重绘 0；回放 200/200 | 主机侧测试 |
| NES | agnes（MIT）；4 槽；mapper 0–4 | 无商业 ROM；APU 近似 |
| 真机 | 未烧录；屏幕 / 输入 / 声音 / Flash / 内存 / FPS / 延迟 **null** | T72 待硬件到货 |

### 同一套逻辑，两种运行方式

- `sources.cmake` 共享源码；桌面与目标只换入口、调度、外设和存储。
- 固定 480 × 320 画布，20 条带 × 8 个 60 × 16 块局部刷新；首帧全传，之后按行段哈希判变。
- 双核 FreeRTOS：核 0 输入任务每 4 ms 采样，显示任务同核；核 1 游戏按 16.666 / 16.667 ms 推进。PCF 整字节读取，输入优先于渲染。
- 存档为 NVS 双 bank + CRC32，按 ROM 内容摘要绑定；不跨架构或存档格式版本迁移。
- NES 核心为 agnes（MIT），mapper 0–4；APU 近似合成两路脉冲、三角与噪声，暂缺 DMC、脉冲扫频、精确帧 IRQ、非线性混音与 PAL。
- 40 MHz 候选 SPI 的理论全帧净传输约 **61.44 ms / 帧**；实际帧率、总线间隙、命令与 CPU 成本未测，不作为性能承诺。

> **T70 → T71**：HOS R1 交付在 `hos/r1` @ `490b5fd`，等待 T71 独立复核；不合并 main。商业 ROM、完整 APU、mapper 兼容性、真机屏幕 / 输入 / 声音 / Flash / 内存 / FPS / 延迟均未验证；T72 真机适配待硬件到货。`NOT FOR FABRICATION`。
>
> [HOS 使用说明](https://github.com/YupenBob/hajivili/blob/hos/r1/hos/README.md) · [架构与 HAL](https://github.com/YupenBob/hajivili/blob/hos/r1/hos/ARCHITECTURE.md) · [运行清单与自检](https://github.com/YupenBob/hajivili/blob/hos/r1/docs/runs/hos-r1.md) · [第三方许可](https://github.com/YupenBob/hajivili/blob/hos/r1/hos/third_party/README.md)

---

## HOS R2 · H1 Stream：PC 画面进了掌机

HOS R2 在不改硬件的前提下，把 PC 游戏画面送入 480 × 320 屏幕，并把掌机按键与双摇杆反向送回 PC。链路由 Linux/X11 捕获与编码、USB-UART 或 Wi-Fi 传输、ESP32 解码 / 双 DMA 条带 / 双向输入组成。**目前只在主机上验证**：发送器与接收器共用同一份解码器，经真实 Linux PTY 与 IPv4 UDP 回环连接；环境没有可见 USB 串口和无线网卡，未接板、未烧录。

| 项目 | 主机结果 | 边界 |
|---|---|---|
| 30 Hz 定时回放 | RGB565 下 PTY 与 UDP 各 **200 次有效更新**，约 29.997 / 29.990 Hz；接收画面逐像素核对通过 | 主机单进程回环，不是实机帧率 |
| 回归 | Release **12/12**；ASan + UBSan **11/11**，新增窗口回归项单独通过 | 覆盖失焦、死区、乱序、重复、丢包、断线与全屏重建 |
| 目标构建 | UART0 **365,664 B**；Wi-Fi 编译专用配置 **886,976 B**；默认本地模式 **405,808 B** | ESP-IDF 5.4.2，经典 ESP32，4 MiB Flash 候选；均未烧录 |
| 预算 | 40 MHz SPI 全帧净传输下界 61.44 ms，对应上限约 16.28 帧/秒；RGB565 增量回放平均约 54,388 像素/帧 | 实际 USB 桥速率、Wi-Fi 吞吐、丢包、抖动、FPS、延迟均 **null** |
| 结论 | 建议先验证局域网 UDP；UART0 留作低带宽基线 | 不宣称 30 FPS 已达成；不构成实机或长时间稳定性结论 |

- 全屏噪声与 30 Hz 回环均为主机短测，未验证长时间稳定性。
- 双向输入由接收线程回传 A 键，主机在指定 X11 窗口核对 Z 键事件；没有测量「游戏响应到下一次发光」的闭环延迟。
- 目标侧双条带 DMA 缓冲 30,720 B；Wi-Fi、网络栈、任务管理与驱动的运行堆开销均为 `null`；未分配单张 307,200 B 屏幕，无 PSRAM / SD 依赖。
- PCF8574 地址仍为 0，八键实际读取停用；电源与电气放行由创作者确认。

> **T75 → T76**：HOS R2 交付在 `hos/r2` @ `5c45780`，等待 T76 独立复核；不合并 main。实机 USB / Wi-Fi / FPS / 延迟 / SPI 稳定时钟未测，硬件与加工门槛不变。`NOT FOR FABRICATION`。
>
> [H1 Stream 协议与复测说明](https://github.com/YupenBob/hajivili/blob/hos/r2/hos/stream/README.md) · [HOS R2 运行清单](https://github.com/YupenBob/hajivili/blob/hos/r2/docs/runs/hos-r2.md) · [P2 实测汇总](https://github.com/YupenBob/hajivili/blob/hos/r2/docs/runs/hos-r2/p2/summary.json) · [接收端实帧](https://github.com/YupenBob/hajivili/blob/hos/r2/docs/preview/hos-r2/received.png)

---

## FC R1 / R1.1 · 四种板型的合成兼容基线

FC 兼容线在 HOS R1 的 NES 核心上继续推进 mapper、PPU、APU、卡带装载与目标端上传。**只执行仓库自制诊断程序**，未下载、提交或运行任何商业 ROM；四个适配目标全部停留在「合成测试」等级，不能写成商业游戏可玩。所有实机项为 `null`。

| 目标 | 板型 | 本轮等级 | 主机合成证据 |
|---|---|---|---|
| 超级马里奥兄弟 | NROM 0 | 合成测试 | `nrom-scroll`：61 次 NMI、61 次精灵零命中后滚动，检查上下区域像素 |
| 超级马里奥兄弟 3 | MMC3 4 | 合成测试 | `mmc3-split`：61 次 IRQ、PRG 签名、SRAM 保护与双分屏 |
| 坦克大战 | NROM 0 | 合成测试 | `nrom-grid`：A 键改变 DMA 精灵位置，核对 8×16 两半、零号命中与溢出 |
| 冒险岛 | CNROM 3 | 合成测试 | `cnrom-banks`：轮换四个 CHR 页；子型号 1 / 2 的写冲突行为分别核对 |

- R1：四个基础探针与总线 / APU / 存储测试，Release 与 ASan + UBSan 各 **16/16**；目标镜像 390,448 B。
- R1.1：七个原创探针、UART / Flash 上传与断点恢复、MMC3 / CNROM / PPU / APU 硬化、双 DMA 条带；Release 与 ASan + UBSan 各 **18/18**，目标应用镜像 **410,608 B**（SHA-256 `0875d86b…`）。
- 上传测试经伪串口驱动真正的 Python 上传工具；Flash 故障测试在 299 个接口调用点逐次注入错误，重建接收器并核对旧区、完整版本与重传字节。模型限制地址、扇区和 1→0 编程，**没有物理掉电或芯片故障实验**。
- 32 位摘要存在碰撞风险；游戏指令级同步、M2 相位、MMC3 修订、渲染竞态与未支持指令仍可能影响实际发行版。
- 目标未烧录；USB 桥、面板、SPI、按键、输入延迟、FPS、声音、温度、掉电恢复全部未测。PCF 地址仍为 0，默认八键停用。

> **T73 → T74**：FC R1.1 交付在 `astra/fc-r1` @ `5050e00`（R1 基线 `24b8c6d`），等待 T74 独立验收与合法 ROM 实测；不合并 main。没有合法 ROM 前只承认合成测试，不放行加工。`NOT FOR FABRICATION`。
>
> [FC R1 运行清单](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/docs/runs/fc-r1.md) · [FC R1.1 运行清单](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/docs/runs/fc-r1.1.md) · [架构与板型时序](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/hos/ARCHITECTURE.md) · [上传与本地复验](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/hos/README.md) · [第三方许可](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/hos/third_party/README.md)

---

## 硬件规格

| 项目 | 规格 | 状态 / 依据 |
|---|---|---|
| 产品 | HajiVILI-H1 | 正式产品名 |
| 设计者 | Yulsoh & Jutzly | 正式署名；R3.1.1 仅更新背面署名 |
| 外形 | 220 × 118 × 40.5 mm；28 mm 转角；超椭圆 n = 3.5；C14 键组四向半径 14 mm | R2.2.2 已验收 |
| 外壳 | 2 mm 木板；R3 / R3.1.1 混合木壳 136 件：6 外板 + 72 角片 + 58 内件 | R3.1.1 STOP，未放行 |
| 层叠 | 四角各 18 片；角组名义厚 36.472 mm；正面固定、背面四钉可拆 | R3.1.1 STOP |
| 显示 | 4.0" IPS，480 × 320，SPI，无触控 | R2.2.2 基线 |
| 主控 | ESP32-WROOM-32 30P + 扩展底板（M01 / M02） | 候选 |
| 输入 | 双 PS2 摇杆；左标准十字；右 ABXY 菱形；X 黄 / A 红 / B 蓝 / Y 绿 | 已定 |
| 扩展 | PCF8574T 红板，8 键 | 地址待拨码扫描 |
| 声音 / 灯 | 有源蜂鸣器；红 / 黄 / 绿状态灯 | 已定 |
| 供电 | 无内置电池；外接创作者认可成品 USB 电源；不设计机内充电 | V1 边界 |
| 工艺 | 激光切割 + 雕刻；PVA 优先；少金属；F02 禁胶；背 Fill → 翻面 → 正 Fill → CUT 最后 | R3.1.1 STOP |
| 紧固 | 14 对 M2；背板 4 钉可拆；无新增永久金属角柱 | R3 设计 |
| 品牌 | 星核 H（E 型）；正面 11.5 mm、背面 20 mm；中央菱形留木色 | 已验收 |

## 软件架构

| 层 | 实现 | 边界 |
|---|---|---|
| 共享核心 | `sources.cmake` 统一源码；桌面与目标只换入口、调度、外设和存储 | 单进程、单模拟器实例 |
| 画布 | 480 × 320 RGB565；20 条带 × 8 个 60 × 16 块；首帧全传，按行段哈希局部刷新 | 静止场景目标端可不提交 |
| 输入 | 30% 默认死区（15%–60% 可调）；两次稳定采样；上升沿锁存；长按 16 步后每 5 步重复 | 轴映射与极性待实测 |
| 场景 | 首页、设置、关于、存档、卡带库、游戏、暂停、结算、错误 | 开机回首页，不自动跑上次 ROM |
| 原生游戏 | 四款独立 step / draw；各三关；随机种子随存档保存 | 不使用原作资产 |
| 目标调度 | 双核 FreeRTOS：核 0 输入 4 ms + 显示；核 1 游戏 16.666 / 16.667 ms | HOS R1；串流见 HOS R2 |
| 显示 | SPI3、双 DMA、40 MHz 候选；每批 0x2A / 0x2B / 0x2C + 数据 | 实际 FPS 未测；HOS R2 增加可变矩形与行预测压缩 |
| 串流 | Linux/X11 捕获 → COBS / UDP 包 → ESP32 解码 → DMA；掌机输入反向传回 PC | HOS R2 主机回环已验证；真实 USB / Wi-Fi 未测 |
| NES | agnes（MIT）；mapper 0–4；文件 / 分区只读映射；按 ROM 内容校验存档 | 无商业 ROM；APU 近似；FC R1.1 合成 4 目标 |
| 存储 | HOS R1：NVS 双 bank + CRC32；FC：UART 上传与五区轮换 | 不跨 ABI / 架构迁移；真实掉电未测 |
| 构建 / 测试 | CMake + Ninja + SDL2；ESP-IDF 5.4.2；HOS R1 10/10、HOS R2 Release 12/12、FC R1.1 18/18 | 全部为主机 / 编译级，真机未测 |

## 工程时间线

| 轮次 | 结果 | 状态 |
|---|---|---|
| G0 / G1 | 需求冻结；Sol 9 类元件库通过 G1 | 已通过 2026-12-11 |
| R1 | 9 维 4 案；A / B 不作最终布局 | 研究归档 |
| R2 | 四案；V 224 × 120 × 42 保留回退 | 已验收 |
| R2.1 | C14 键组：220 × 118 × 40.5，r14 | 已验收 |
| R2.2 | B + 28 mm + n3.5 | 回退保留 |
| R2.2.1 | C 定稿；品牌减重 | 回退保留 |
| R2.2.2 | 星核 H 正背统一；外观与品牌基线 | **已验收** |
| R3 | 136 件混合木壳；MASTER 423 × 422；D59–D61 | **T61 交审 / T62 待复核** |
| HOS R1 | SDL2 + ESP-IDF 5.4.2；四款原生游戏；中文全屏 | **T70 交审 / T71 待复核** |
| FC R1 | 四标题合成探针；mapper 0–4；16/16 | **T73 交审 / T74 待复核** |
| FC R1.1 | 七探针；18/18；410,608 B；上传与断点恢复 | **T73 更新 / T74 待复核** |
| HOS R2 | H1 Stream；主机 30 Hz 回环；12/12；三种目标编译 | **T75 交审 / T76 待复核** |
| R3.1.1 | 图头修复；三张机器 DXF；836 组标记；15 页手册；仅背署名；verify2 / verify3 通过 | **T77 交审 / verify2+verify3 通过 / T78 待实物 · STOP** |

## 关键文件

| 范围 | 入口 |
|---|---|
| 外观与品牌 | [R2.2.2 评审报告（验收档案）](docs/astra-round2.2.2.md) · [六面 / 360° 交互（验收档案）](hardware/assembly/round2.2.2/results/index.html) · [R2.2.2 宣传图档案](hardware/assembly/round2.2.2/press/README.md) |
| 整机与雕刻 | [R2.2 整机 STEP](hardware/assembly/round2.2/results/HajiVILI-H1.step) · [独立雕刻 STEP](hardware/assembly/round2.2.2/results/engraving.step) · [参数化源码](hardware/assembly/round2.2.2/README.md) |
| R3 任务与规范 | [R3 任务书](docs/astra-r3-brief.md) · [切雕分层规范](docs/r3-layer-spec.md) · [R3 执行单](docs/handoffs/astra-r3.md) |
| R3 交付（分支） | [工程报告](https://github.com/YupenBob/hajivili/blob/astra/r3/docs/astra-round3.md) · [施工方案](https://github.com/YupenBob/hajivili/blob/astra/r3/docs/r3-construction-plan.md) · [工程包](https://github.com/YupenBob/hajivili/blob/astra/r3/hardware/assembly/round3/README.md) · [MASTER PDF](https://github.com/YupenBob/hajivili/blob/astra/r3/hardware/assembly/round3/results/MASTER.pdf) |
| R3.1.1 正式交审（分支） | [工程报告](https://github.com/YupenBob/hajivili/blob/13cf769/docs/astra-round3.1.1.md) · [15 页离线手册](https://github.com/YupenBob/hajivili/blob/13cf769/docs/r3.1.1-assembly-manual.html) · [正式 ZIP](https://github.com/YupenBob/hajivili/blob/13cf769/hardware/assembly/round3.1.1/results/R3.1.1-FORMAL.zip) · [读图说明](https://github.com/YupenBob/hajivili/blob/13cf769/hardware/assembly/round3.1.1/README.md) |
| R3.1.1 官方渲染与核验 | [三图说明](docs/preview/r3.1.1/README.md) · [manifest](docs/preview/r3.1.1/manifest.json) · [verify2 报告](https://github.com/YupenBob/hajivili/blob/0a7de2bc18c353e9af2a485defe46ec13d08fe48/docs/runs/2026-12-17-verify2-r3.1.1.md) · [verify3 报告](https://github.com/YupenBob/hajivili/blob/84f4de59018ff34d1edfd872ee6487133d362403/docs/runs/2026-12-17-verify3-r3.1.1.md) |
| HOS R1（分支） | [使用说明](https://github.com/YupenBob/hajivili/blob/hos/r1/hos/README.md) · [架构与 HAL](https://github.com/YupenBob/hajivili/blob/hos/r1/hos/ARCHITECTURE.md) · [运行清单](https://github.com/YupenBob/hajivili/blob/hos/r1/docs/runs/hos-r1.md) · [第三方许可](https://github.com/YupenBob/hajivili/blob/hos/r1/hos/third_party/README.md) |
| HOS R2（分支） | [H1 Stream 说明](https://github.com/YupenBob/hajivili/blob/hos/r2/hos/stream/README.md) · [运行清单](https://github.com/YupenBob/hajivili/blob/hos/r2/docs/runs/hos-r2.md) · [P2 实测](https://github.com/YupenBob/hajivili/blob/hos/r2/docs/runs/hos-r2/p2/summary.json) · [接收端实帧](https://github.com/YupenBob/hajivili/blob/hos/r2/docs/preview/hos-r2/received.png) |
| FC R1 / R1.1（分支） | [FC R1 清单](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/docs/runs/fc-r1.md) · [FC R1.1 清单](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/docs/runs/fc-r1.1.md) · [架构](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/hos/ARCHITECTURE.md) · [上传与复验](https://github.com/YupenBob/hajivili/blob/astra/fc-r1/hos/README.md) |
| 项目管理 | [任务台账](docs/task-board.md) · [决策记录](docs/design-decisions.md) · [品牌规范](docs/brand/BRAND.md) · [许可边界](docs/license.md) |
| 测量与验收 | [到货测量清单](docs/measurement-plan.md) · [验收测试](tests/acceptance.md) · [仓库检查脚本](tools/check_repo.py) |

## 构建与复现

### 仓库检查

```bash
python3 tools/check_repo.py
python3 -m unittest discover -s tests -p 'test_*.py'
```

### R3.1.1（在 `astra/r3.1.1` 检出）

```bash
pkg=hardware/assembly/round3.1.1
python3 "$pkg/test_formal.py" -v
python3 "$pkg/verify.py"
python3 "$pkg/check_manual.py"
python3 "$pkg/pack.py" --check --aliases
python3 "$pkg/test_rebuild.py" -v
```

独立目录重建：

```bash
pkg=hardware/assembly/round3.1.1
out=build/r311-check
python3 "$pkg/export.py" --out "$out"
python3 "$pkg/verify.py" --record --out "$out"
python3 "$pkg/manual.py" --out "$out" --html "$out/manual.html"
python3 "$pkg/check_manual.py" --html "$out/manual.html"
python3 "$pkg/pack.py" --out "$out" --html "$out/manual.html"
cmp "$pkg/results/R3.1.1-FORMAL.zip" "$out/R3.1.1-FORMAL.zip"
```

需要 Python 3.10、`requirements.txt` 依赖、支持 OpenMP 的 g++ 与 Playwright Chromium。R3 旧版复现命令保留在 `astra/r3` 分支。

### HOS R1 / R2（在 `hos/r1` 或 `hos/r2` 检出）

```bash
cmake -S hos -B hos/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build hos/build -j4
ctest --test-dir hos/build --output-on-failure
```

ESP-IDF 5.4.2 目标构建：

```bash
. "$IDF_PATH/export.sh"
cd hos/target
idf.py build
idf.py size
```

HOS R2 的串流冒烟与目标构建：

```bash
xvfb-run -a bash hos/tools/stream-smoke.sh
bash hos/tools/build-stream.sh uart
bash hos/tools/build-stream.sh wifi-check
```

默认 PCF 地址 0 表示未知，八键读取停用；4 MiB Flash 是候选配置，容量未测。`wifi-check` 只验证网络代码链接；真实 Wi-Fi 凭据不进入仓库，也不随构建产物提交。

### FC R1 / R1.1（在 `astra/fc-r1` 检出）

```bash
bash hos/tools/fc-check.sh release
bash hos/tools/fc-check.sh san
bash hos/tools/fc-check.sh bench
IDF_PATH=/path/to/esp-idf bash hos/tools/fc-check.sh target
```

目标脚本只编译、不烧录；`fc-check.sh target` 需要本地 ESP-IDF v5.4.2。商业 ROM 与真机测试不在仓库复现范围内。

---

## 许可

代码与团队原创工程文件采用 **MIT License**；版权人 **HajiVILI（HajiVILI_official；Yulsoh & Jutzly）**。第三方库、字体、电子模块与参考素材保留各自许可：HOS 的 NES 核心为 **agnes（MIT）**，字形使用 Noto Sans CJK（OFL 1.1）。

MIT 不构成加工放行、电气安全认证或审核，也不授予 HajiVILI 名称、`HajiVILI_official` 标识或星核 H 的商标 / 来源识别权。详见 [LICENSE](LICENSE) 与 [许可边界](docs/license.md)。

## 团队

**哈基维利** · `HajiVILI_official`  
设计者：**Yulsoh & Jutzly**  
仓库：https://github.com/YupenBob/hajivili

R2.2.2 / R3 / R3.1.1 / HOS R1 / HOS R2 / FC R1 / R1.1 的审批主体均为创作者 **HajiVILI / HajiVILI_official / Yulsoh & Jutzly**。加工负责人负责工艺、现场安全与电源兼容性核实，不替代创作者审批。

## 免责声明

- **NOT FOR FABRICATION**：R2.2.2 是已验收的外观 / 品牌基线，但不是加工放行；R3、R3.1.1、HOS R1/R2 与 FC R1/R1.1 都是交审候选，其中 R3.1.1 明确保持 **STOP**。任何 DXF、STEP、PDF、SVG 在 G2 / G2b / G3 / G4 / G5 / G6 与创作者书面签字前不得用于加工、焊接或通电。
- **不构成真机结论**：HOS R1 只在 SDL2 主机与 ESP-IDF 编译链上验证；HOS R2 只在主机 PTY / UDP 回环与三种目标编译配置上验证，USB 桥、Wi-Fi、屏幕、输入延迟、声音、Flash、内存、FPS、温升与断线恢复均未实测。FC R1/R1.1 只有合成 mapper / 探针测试，没有商业 ROM、实机或兼容性结论；仓库不附商业 ROM 或下载器。
- **不构成性能 / 兼容性承诺**：文中主机测试、固件体积、SPI 理论值与 30 Hz 主机回环都标明口径；不把不限速循环吞吐量当作游戏帧率，不把模型级 / 编译级 / 合成测试通过当作实物通过。
- **安全边界**：电源、焊接、热熔胶与激光加工由加工负责人负责或指导；开发仅使用创作者认可的成品 USB 供电；V1 不设计机内电池与充电。

<p align="center">
  <sub>NOT FOR FABRICATION · R2.2.2 accepted · R3/R3.1.1 STOP · R3.1.1 file-verified · HOS R1/R2 · FC R1/R1.1 · 哈基维利 · HajiVILI_official · Yulsoh & Jutzly · 2026-12-18</sub>
</p>
