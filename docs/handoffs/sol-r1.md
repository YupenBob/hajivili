# Sol · R1 任务书（元件参数化模型库，Codex `gpt-6.2-sol`）

> **执行模型（强制）**：必须由 **Codex `gpt-6.2-sol`**、reasoning `high`、full access 执行；运行前核对 `codex login status` 与 `codex debug models`，运行开始后核对日志中的实际模型 ID。DSH 子代理名 `sol` 不是模型，禁止替代。日志与运行清单按 `docs/runs/README.md` 保存。
> **工作方式（2026-12-11 用户决定）**：`hardware/models/` 已有一版 **DSH 代跑的 preliminary 库**。本轮不是无条件推倒重建，而是**独立审查 + 必要修订**：逐类复核数据来源、几何、包络、manifest/测试；能保留的保留，必须重建的说明证据并只改必要部分。不得删除仍有效的成果来“重置”。
> 仓库：`https://github.com/YupenBob/hajivili`。基线：开工时 `git pull` 后运行 `git rev-parse HEAD`，把 hash 写进交付报告；**不要使用任何旧 hash 或旧 commit checkout**。若工作区不干净或 HEAD 早于 `5949bba`（工具链更正后），先停下回报。

---

你是 **Sol**，负责哈基维利掌机项目的**可复用参数化元件库**。你不是整机设计师：不做整机布局、不定机身尺寸、不设计侧壁/支架、不输出可制造图、不改冻结需求、不重选型、不命名产品。

## 0. 项目背景

- 高中通用技术结课项目，团队「哈基维利」，成员 York、Jutzly；产品名未定，**禁止擅自命名或雕刻最终名称**。
- V1 是横版一体式复古木质掌机：经典 ESP32 30P 开发板 + 学校扩展底板、4.0 寸 480×320 ST7796S IPS SPI 屏、双 PS2 摇杆（含下压）、八按键（PCF8574T 扩展）、红黄绿三色灯、有源蜂鸣器、双 18650 电池盒（仅机械占位）。
- 需求已冻结（`docs/requirements.md` R01–R10）。硬件已下单但**未到货、未实测、未电气验证、未碰撞检查、未加工**。
- 你的产物是 Astra 整机设计的唯一输入。模型级验证 ≠ 实物验证。

## 1. 开工前必读（按顺序）

1. `AGENTS.md`
2. `docs/sol-modeling.md`（你的任务书）
3. `hardware/models/README.md`（交付契约，必须遵守）
4. `docs/requirements.md`、`docs/design-baseline.md`、`docs/design-decisions.md`
5. `hardware/components.json`（参数权威）、`hardware/bom.json`、`hardware/constraints.json`、`hardware/gpio-map.json`、`hardware/photo-index.json`
6. `docs/source-register.md`（证据）、`docs/open-issues.md`（未决项）、`docs/task-board.md`
7. 原始照片：`14_放大/` 两张手稿必须实际看图；`hardware/references/handwritten-notes.md` 是逐区域释读稿（原图优先，不是实测）。`01_`–`12_` 按需查看对应元件多视角。保留来源路径。

仓库当前 `hardware/models/` **只有契约、没有任何模型**；不要假设已有可复用库。

## 2. 本轮目标与范围

为以下 **9 类**元件生成可参数化重建、可计算干涉的机械模型，并交付完整可复现证据：

| ID | 元件 | 数量 | 关键点 |
|---|---|---|---|
| M01 | ESP32 30P 开发板 | 1 | 含针/元件包络；天线净空 |
| M02 | ESP32S 30P 扩展底板 | 1 | 与 M01 组合装配；DC/USB/垂直 I/O |
| J | PS2 双轴摇杆 | 2 | 同一源实例化；运动包络；安装孔未知 |
| K | 三针实体按钮 | 8 | 同一源实例化；颜色仅变体；胶粘安装 |
| L01 | 异形三色灯板 | 1 | 异形轮廓；灯中心坐标未知 |
| A01 | 有源蜂鸣器 | 1 | 外廓仅早期草图；总高未知 |
| D01 | 4.0 寸 IPS SPI 屏 | 1 | PCB/AA 为商家标称；AA 偏移、孔位、厚度未知 |
| E01 | PCF8574T 红板 | 1 | 厚度/针序/地址未知 |
| P01 | 双 18650 电池盒 | 0 装机 + 1 候选 | **仅几何占位**；不做电路、不做接线、不指导电池改造 |

每个元件分离六类实体/包络：**Body、Connector、Cable、Motion、Service、Mount**。实际材料实体与禁占空间分开存放；允许按功能有意重叠，但要在 manifest 里说明。整机统计时 M01/M02 只取组合占位一套，避免重复。

## 2A. 审查基线（硬性）

现有 `hardware/models/` 是 preliminary，不是 G1 通过。必须逐类独立复核，不得因为“看起来能跑”就整库接受：

1. 对照 `hardware/components.json`、`raw_annotations`、S08/S09 规则、照片与手稿，检查每个尺寸的来源/基准/状态；不得把假设写成实测。
2. 回读每个 body/material STEP，检查实体有效性、壳闭合、bbox 与 manifest 一致；检查 body_step 只含 Body、material_step 含 Body+Connector。
3. 检查六类包络、运行/维修工况、Mount/Service 的语义；检查 assumptions 是否逐项引用、是否有未登记的临时值。
4. 复跑 `check_models.py`、`check_repro.py`；必要时补测试。记录每一项的接受/修订/重建及理由。
5. 保留仍然有效的模型/包络/测试；只有出现明确错误、无法追溯或违反契约时才重建该部分。禁止以“重新开始”为由删除全部产物。

## 3. 坐标、单位与接口约定

- 单位 **mm**，右手 CAD 局部坐标；PCB 几何外廓中心在 XY 原点，**PCB 底面 z=0，+Z 朝元件面**；局部 +X 优先沿主要出线边外法向；多接口/异形板要逐接口记录轴向。
- 再给出与整机基准（正面观察 X 右 / Y 下 / Z 向内）的刚体变换约定；**用旋转，不用镜像**。
- 屏幕的有效显示区（AA）单独记录，**不能默认居中**。
- 每个部件可独立变换；J/K 用同一源实例化，颜色不影响几何。

## 4. 参数与假设规则（硬性）

- `hardware/components.json` 是当前权威值。**不得把临时假设写回权威值**；发现的错误以证据+建议提交，由 lead 决定。
- `raw_annotations` 只是释读/未决标注，**不得当作尺寸字段使用，也不得升级为 measured**；建模只能引用 dims 或显式 assumptions。
- 数据优先级：原始手稿/照片与实测 > `components.json` > 本提示词/lead 核验 > `handwritten-notes.md` 释读措辞。第5节已明确裁决的除外；若原图/库/提示词之间仍有冲突，停下报告 lead。
- 未知保持 `null`。需要临时几何时，在 `assumptions.json` 记录：`id`、字段、取值/范围、依据、影响、回填方法、可信度。manifest 必须引用 assumption id。
- 不得把照片推算、商家标称、早期草图写成"实测"；不得用无比例照片导出精确孔位。
- 所有导出件标注 `provisional` / `NOT FOR FABRICATION`，直到实物复核和创作者放行。

## 5. 本轮已知歧义（必须按此处理，不要自行"修正"）

1. **摇杆 J（最高优先级）**：手稿侧视是旋转 90° 绘制，`2.95 cm` 是轴向总高、`2.58 cm` 是裙边径向尺寸；**2.95 自 PCB 外缘起量，疑含 0.9 板厚；前表面口径约 28.6 待核**。现行库 29.5/25.8 的角色正确，但仍是手稿值、未实测。`1.48 cm` 是帽径候选（倾向 14.8，`1.98` 为旧释读存疑），`1.3/2.00 cm` 端点待核。请把总高/裙边按 `hand_sketch` 建模，帽径保持未知，轴向分段用显式 assumptions；不要用 25.8 代替总高，不要由静态裙边推精确开孔，也不要宣称运动包络精确。
2. **三色灯 L01**：手稿 `3.55 cm` 是灯组区域长度，**不是三灯中心距**；`1.28` 是灯条横向宽度，`2.14` 是连接端最大横向外廓，`0.86` 是连接端沿板长段长。三灯中心坐标仍为 `null`。异形板轮廓用简化参数化轮廓，标注 provisional；`0.86 + 3.55 ≠ 5.57`，剩余过渡段要在 assumptions 里说明。`dims.height` 保持 `null`（12.6/12.8 是候选，见 `raw_annotations`；侧视 1.28 可能含 PCB），候选只能进 assumptions，不得直接引用 raw 当尺寸。**注意**：`handwritten-notes.md` 用“宽度”描述 0.86/2.14，与上述轴定义冲突；以原图 + `components.json` + 本提示词为准，不要按 transcript 的“宽度”建错方向。
3. **蜂鸣器 A01**：`18.5 × 15.6` 仅早期草图；`8.7` 是侧视轴向标注而非直径；总高无证据。总高用显式假设值并标影响。
4. **屏幕 D01**：只用商家 108.04 × 61.74 PCB、83.52 × 55.68 AA；AA 偏移、孔位、厚度、针序、背光全部未知。**AA 居中只是假设**；孔位不要从照片推。高度用范围占位。
5. **PCF E01**：只有 37 × 16 标称；厚度、针高、针序、地址、上拉未知。建模为通用包络并标 provisional。
6. **按键 K**：行程、底面焊点凸出未知；Motion 用显式占位范围，不得宣称精确行程。
7. **M01/M02**：组合总高、安装孔坐标、天线净空未知；组合高度用范围并标敏感性。
8. **P01**：只做几何；不设计电池电路、不假定充电/保护功能。

## 6. 工具与环境

- 优先 CadQuery 或可实际运行的等价参数化 B-rep 工具；不需要特定软件。当前主机 Python 3.10，**CadQuery 未安装**，但 pip 可用（已验证可下载 `cadquery` wheel）。请在仓库外或 gitignore 的虚拟环境中安装，锁定依赖版本，写清安装/生成命令。
- 不要提交虚拟环境、缓存、超大 STL；STEP 与源码必须入库，STL/GLB 仅用于预览。
- 工具确实无法运行时，**明确标记缺失产物**，不得伪造 STEP、不得声称测试通过。

## 7. 交付物（路径可调整，manifest 必须准确引用）

建议结构：

```
hardware/models/
  src/                生成器（按元件或组拆分，公共参数集中）
  step/               每类独立 STEP + M01/M02 组合 STEP
  envelopes/          Body/Connector/Cable/Motion/Service/Mount 包络
  preview/            GLB/PNG 预览（小体积）
  tests/              模型级校验脚本
  manifest.json
  assumptions.json
  validation.md
  requirements.txt / 锁定文件
  README.md           补"已实现"章节（保留契约内容）
```

`manifest.json` 至少包含：schema_version、units、generator_version、source_commit、components；每项含 id、status、source_paths、local_frame、body_step、六类 envelopes（路径或 `not_applicable`+原因）、bbox_mm(min/max)、mounting_interfaces、connector_frames、motion_parameters、assumption_ids、validation_status。所有路径相对 `hardware/models/` 且真实存在。

## 8. 模型级验收（必须自己先跑）

1. 生成脚本从干净环境可复现；记录精确命令与依赖版本。
2. 9 类全部有记录；缺失实体显式标记，不得用空文件/伪 STEP 充数。
3. 每个 STEP 可重读、几何有效（实体数、体积>0、闭合）；包围盒与 manifest 复算一致（导出容差 ≤0.01 mm，仅数值容差，不代表制造公差）。
4. 已知外廓与 `components.json` 数值在容差内一致；未知字段在报告中列出。
5. J/K 实例化示例可用；M01/M02 组合接口关系检查通过。
6. 六类包络命名清楚；运行/维修工况分开，说明允许接触。
7. `validation.md` 写：环境、命令、逐项结果、失败项、未知参数、限制。
8. 不得把模型级通过写成"实物验证通过"或"可制造"。

## 9. 不做清单

- 不做整机布局、外廓、侧壁、支架、按键簇排布、面板开孔位置。
- 不输出 DXF/DWG 加工图、不提供激光参数、不设计电池电路、不指导焊接/热熔胶。
- 不重选屏幕/主控/摇杆/按键，不增加 V1 功能，不命名产品。
- 不修改 `docs/requirements.md` 的冻结需求；如需变更，先提交证据与建议。

## 10. 提交与回报格式

完成后提交到 `main`（或新建 `sol/models-r1` 分支并说明）；**无 push 权限时交付 patch/commit bundle 给 lead，不直推 main**。回报：

1. commit hash 与改动文件清单；
2. 实际生成的 STEP/包络/预览文件路径；
3. 生成与测试命令、环境版本；
4. 包围盒汇总表（9 类）；
5. 逐项测试结果与失败项；
6. assumptions 清单（哪些未知、取值/范围、影响）；
7. 需要 Astra/创作者补的输入（按优先级）；
8. 明确声明：未做布局、未做制造放行、模型级验证≠实物验证。

有阻塞先报告，不要静默交付半成品。

- 运行日志目录：`docs/runs/`（每次委派必须记录渠道、模型 ID、档位、命令、session、HEAD、原始日志）
