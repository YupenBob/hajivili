# <img src="docs/brand/star-core-h.svg" alt="HajiVILI 星核 H" width="48" /> HajiVILI-H1 — 木质复古游戏掌机课设

> 正式品牌标识：**星核 H**（E 型）。三叶草为历史档案，不再作为现行品牌。

> 团队：**哈基维利** · 团队标识 **HajiVILI_official** · 产品：**HajiVILI-H1** · 设计者 **LYP & ZTY**。仓库：https://github.com/YupenBob/hajivili

高中通用技术结课项目。V1.0 为横版一体式复古木质掌机：现有 ESP32、4 英寸 IPS SPI 屏、双摇杆、八按键、三色状态灯和蜂鸣器。游戏复杂度上限为马里奥式原创 2D 平台跳跃；3D、Linux、复杂模拟器不在本期范围。

## 元器件数字重建 · Codex Sol R1

![Codex Sol R1 元器件模型总览](docs/preview/hajivili_codex_sol_r1.svg)

九类元件及 ESP32 主控组合，共十项实际 STL 网格的统一视角渲染（源版本 `aa54b9b`）；各件独立缩放，灰蓝色为示意着色。模型仍为 provisional / NOT FOR FABRICATION，不代表实物测量或整机设计。

[查看大图](docs/preview/hajivili_codex_sol_r1.svg) · [STEP 模型库](hardware/models/step/) · [G1 验收记录](docs/sol-r1-acceptance.md)

### 可视化报告

[离线 HTML](docs/reports/sol-r1-visual.html) · [4 页 A4 PDF](docs/reports/sol-r1-visual.pdf) · [运行证据](docs/runs/2026-12-12-codex-sol-report.md)

报告由 **Codex `gpt-6.2-sol` / xhigh** 生成；源模型库是 **`gpt-6.2-sol` / high**、已通过 G1 的交付，两者在报告中分开标注。G1 仅覆盖模型级验证，G2 实测、整机装配、电气与加工放行仍未完成。

## 当前状态（2026-12-11）
- 需求及硬件选型已冻结；用户表示硬件已下单。4 英寸屏和 PCF8574T 红板按最后讨论记录，具体订单 SKU 和商家补充资料待核验。
- **尚未完成电气验证、三维碰撞检测或加工放行**；Sol R1 已由 Codex `gpt-6.2-sol` / high 独立审查与修订，并通过 G1 模型级验收（见 [记录](docs/sol-r1-acceptance.md)）。
- 已建立 [项目任务台账](docs/task-board.md)、[到货测量清单](docs/measurement-plan.md) 与只读[数据核验脚本](tools/check_repo.py)；Codex Sol 已完成（G1）；Astra R1 的 A/B **不作为最终布局**（用户 2026-12-12 评审）；R2 V 保留回退；R2.1 **C14 220×118×40.5、四向半径 14 mm、摇杆缝隙 0.50 mm** 已验收。R2.2 已完成 B + 28 mm + 3.5；R2.2.1 已完成 C 方案品牌减重。**R2.2.2 已启动：三叶草退出，正面 11.5 mm / 背面 20–22 mm 星核 H 正背统一，并建立独立品牌资源与 BRAND.md**。见 [R2.2.2 任务书](docs/astra-r2.2.2-brief.md)。G2 实测与 G3 选案仍待完成；R2.2.2 完成后追加真实几何多图宣传效果图。R3 可制造性/工程图任务书已归档，待 R2.2.2 验收后开新 Astra 工程会话。
- GPT 整理的[手稿释读稿](hardware/references/handwritten-notes.md)已归档并经原图关键点抽查（摇杆侧视旋转 90°、2.95=轴向总高、2.58=裙边）；释读不是实测，不确定项保留在参数库 `raw_annotations`。
- Astra 按 D36 先做可逆概念布局；G2 实测后必须复核，G2 前不冻结外廓/开孔。
- 2 mm 木板，学校激光切割＋雕刻；AutoCAD。加工、焊接及电源安全由老师负责确认。
- 所有既有 59 张照片保留原始 Git blob；本轮复核 59/59 存在且 SHA-1 与索引一致。不上传购物/聊天截图中的私人信息。

## 设计入口
1. [AGENTS.md](AGENTS.md) — 智能体工作约束
2. **[任务台账](docs/task-board.md)** · [移交队列](docs/handoffs/README.md) · [到货测量清单](docs/measurement-plan.md) · [审计与处置记录](docs/audit-log.md)
3. [需求](docs/requirements.md) · [设计基线](docs/design-baseline.md) · [决策历史](docs/design-decisions.md)
4. [元件数据库](hardware/components.json) · [BOM](hardware/bom.json) · [结构约束](hardware/constraints.json) · [GPIO 方案](hardware/gpio-map.json)
5. [电气设计](docs/electrical.md) · [制造规范](docs/manufacturing.md) · [固件范围](docs/firmware.md)
6. [证据与采购规格](docs/source-register.md) · [照片索引](hardware/photo-index.json) · [手稿释读](hardware/references/handwritten-notes.md) · [待验证事项](docs/open-issues.md)
7. **[Sol 元件建模任务书](docs/sol-modeling.md)** → [模型交付契约](hardware/models/README.md) → **[Astra 整机设计任务书](docs/astra-handoff.md)** · [验收测试](tests/acceptance.md)

## 照片档案
原始照片分类与图像处理历史见 [旧版 README 存档](docs/archive/original-readme.md)。存档中的识别错误不再作为设计输入。手绘标注优先参照 14_放大（均为手稿值，**不是实测**）；参数库区分手稿标注、商家标称、照片推断、设计假设与未知。
