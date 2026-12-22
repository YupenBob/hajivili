# 项目任务台账 · 哈基维利 V1

> 维护：lead（项目总控）｜首次建立：2026-12-11｜正式事实来源：GitHub `YupenBob/hajivili`
> 规则：任何交付、状态变化、设计决策都必须落到仓库并提交；聊天记录、口头结论不作为交付依据。
> 状态取值：`DONE` 已完成并入库 ｜ `READY` 无阻塞可开始 ｜ `IN_PROGRESS` 进行中 ｜ `REVIEW` 待总控验收 ｜ `HOLD` 主动暂缓 ｜ `WAITING` 等外部输入 ｜ `BLOCKED` 被前置任务阻塞。

## 1. 当前快照

- **阶段**：P2「元件库已交付 + 到货核验准备」，并进入 **ESP32 驱动自检（bring-up）**。需求与选型已冻结；**R2 已有名义装配级碰撞复算，实测复核、电气验证及加工放行仍待完成**。
- **已完成**：需求冻结（R01–R10）、设计基线、决策记录 D01–D61、59 张照片归档与索引校验、Sol 建模任务书、模型交付契约、Astra 任务书、本台账、仓库数据核验脚本；GPT 手稿释读稿已归档并经原图关键点抽查（`hardware/references/`，S08）；**Sol R1 已由 Codex `gpt-6.2-sol` / high 独立审查与必要修订，并通过 G1 模型级验收**（`hardware/models/`，记录见 `docs/sol-r1-acceptance.md`）；**Astra R1 已由 Codex `gpt-6.2-astra` / xhigh 交付 9 维 4 案，A/B 均已否决**（`docs/astra-round1.md`）；**R2 V 已由 Codex `gpt-6.3-astra` / xhigh 交付并验收**，**R2.1 C14 精修已验收，推荐 C14**（`docs/astra-round2.1.md`）；[R2.2](astra-round2.2.md) 保留回退，**[R2.2.1 短弧与方向标、品牌减重](astra-round2.2.1.md)已交付/验收**；**R2.2.2 启动：三叶草退出，星核 H 正背统一 + 品牌资源体系**。
- **尚不存在（main）**：实测参数、冻结的整机布局、已合并的固件代码、DXF 或加工文件。`hardware/models/` 已有 9 类 + M01_M02 组合的 provisional 模型库；模型级通过 ≠ 实物验证。
- **软件候选（未合 main）**：HOS R1 `hos/r1` @ `490b5fd`、HOS R2 `hos/r2` @ `5c45780`、FC R1.1 `astra/fc-r1` @ `5050e00`；2026-12-22 新增 `hos-drivers` @ `3e621bd` 驱动自检固件（目标编译 + 宿主渲染/测试，未烧录、未真机）。
- **外部等待**：G2 实测回填、屏幕/PCF8574T 商家资料、创作者对电源与加工的审核。2026-12-22 用户报告硬件已到货并按候选引脚接线（lead 未现场核实）；自检固件仍待创作者烧录和结果回填。
- **智能体通道**：R2 依 D44 单独升级至 Codex `gpt-6.3-astra` / xhigh。历史轮次见下。**工具链更正**：项目要求的 Sol/Astra 是 Codex 的 `gpt-6.2-sol` / `gpt-6.2-astra`；此前 DSH 代跑已停止并仅作 preliminary。Codex Sol 已用 `gpt-6.2-sol` / high 执行；Codex Astra 已用 `gpt-6.2-astra` / xhigh 完成 R1，均留日志。每次运行按 `docs/runs/` 核验模型与档位。
- **总门槛**：在实物复核与创作者放行前，任何 DXF/加工文件保持 `NOT FOR FABRICATION`；电源安全、焊接、热熔胶、激光操作由加工负责人负责。

## 2. 里程碑与放行门槛

| 门槛 | 名称 | 关闭条件 | 状态 |
|---|---|---|---|
| G0 | 需求与资料基线 | 需求冻结、照片入库、决策记录完整 | **已通过 2026-12-11** |
| G1 | 元件模型库验收 | **Codex GPT-6.2-Sol** 交付 9 类模型、脚本可复现、manifest/校验报告完整，lead 抽查通过 | **已通过 2026-12-11（Codex `gpt-6.2-sol` / high；模型级；见 `docs/sol-r1-acceptance.md`）** |
| G2 | 来料关键尺寸实测 | 屏幕、PCF、摇杆、按键、灯、蜂鸣器、M01/M02 及来料板厚/幅面完成实测并回填；P01 仅在保留候选时测，创作者否决则记录并移出 G2；**不含切缝** | 等待到货 |
| G2b | 试切工艺参数 | T50 试切测得切缝/公差/螺丝配合，T50b 回填并修订 DXF，激光文件规则确认；在 T50b 后关闭 | 未开始 |
| G3 | 布局方案选定 | R1 A/B 不作为最终；R2.2.2 完成星核 H 品牌统一终审，York/Jutzly 与 lead 在 G2 后选案 | **R2.2.2 已交付/验收：正 11.5 mm、背 20 mm 星核 H；宣传图 8 张；C14/R2.2/R2.2.1 回退；G2/G3 未关闭** |
| G4 | 电气安全放行 | 创作者确认供电、电平、上拉、电流、电池方案 | 未开始 |
| G5 | 纸板/无电样机 | 装配顺序、握持、维修、开孔全行程通过 | 未开始 |
| G6 | 加工放行 | G2b 完成，T50b 修订版 DXF 单位/图层/公差审核完成，创作者签字确认 | 未开始 |
| G7 | 整机验收 | `tests/acceptance.md` 全部关闭，游戏可玩、连续运行稳定 | 未开始 |

## 3. 任务台账

### A. 资料与决策

| ID | 任务 | 负责 | 状态 | 前置 | 产物 / 验收 |
|---|---|---|---|---|---|
| T01 | 需求冻结与设计基线 | lead | DONE | — | `docs/requirements.md`、`docs/design-baseline.md`、`docs/design-decisions.md` |
| T02 | 59 张照片归档、改名、blob 索引 | lead | DONE | — | `hardware/photo-index.json`；本轮复核 59/59 存在且 SHA-1 全匹配 |
| T03 | Sol/Astra 任务书与模型契约 | lead | DONE | T01 | `docs/sol-modeling.md`、`docs/astra-handoff.md`、`hardware/models/README.md` |
| T04 | 建立任务台账、测量清单与数据核验 | lead | DONE | T01–T03 | 本文件、`docs/measurement-plan.md`、`tools/check_repo.py` |
| T05 | 手稿释读归档、原图关键点抽查与参数回填 | lead | DONE | T02 | `hardware/references/`、`components.json` 的 `raw_annotations`、`source-register.md` S08 |
| T06 | 独立审计 R2（图像基准/一致性/安全检查器/提示词） | lead + 审计代理 | DONE | T04/T05 | 6 路只读审计结论；发现项并入参数库、门槛、BOM 与提示词；C03 超时中断，无独立结论 |

### B. 元件库（Sol）

| ID | 任务 | 负责 | 状态 | 前置 | 产物 / 验收 |
|---|---|---|---|---|---|
| T10 | 9 类元件参数化建模（M01/M02/J/K/L01/A01/D01/E01/P01） | Codex Sol `gpt-6.2-sol` | DONE | T03、G0；审查 DSH preliminary | `hardware/models/`；commit `25d59b0`；保留 24 STEP，修订 55 STEP |
| T11 | 模型级自检与交付报告 | Codex Sol | DONE | T10 | `check_models.py` 449/0；`check_repro.py` 79 STEP / 0 失败；`validation.md` |
| T12 | 模型库总控验收 | lead | DONE | T10、Codex Sol 交付 | 独立复跑 449/0、79/0；审查测试未放宽；G1 关闭 |
| T13 | 模型库缺陷复核（仅明确缺陷） | Codex Sol | DONE | T12 退回 | 审查中的局部修订已随 `25d59b0` 交付；无退回重做 |

### C. 到货与测量

| ID | 任务 | 负责 | 状态 | 前置 | 产物 / 验收 |
|---|---|---|---|---|---|
| T20 | 到货确认、订单 SKU 与商家资料归档 | York/Jutzly | WAITING | 快递到货 | 去隐私的 SKU/针脚/图纸信息进入 `docs/source-register.md` 与 `components.json` |
| T21 | 来料尺寸与运动实测（不含切缝） | York/Jutzly（现场审核更佳） | BLOCKED | T20 | `docs/measurement-plan.md` 表格填满；三次读数、量具、日期、基准齐全；切缝留给 T50 |
| T22 | 参数回填与未决项关闭 | lead | BLOCKED | T21 | 更新 `components.json`/`gpio-map.json`/`open-issues.md`；实测值用 S09 并改为 `measured` |
| T23 | 电源与电平安全审核 | STEM 创作者 | WAITING | T20/T21 | 书面结论：供电方案、电平、上拉、电流、电池是否可用 |

### D. 整机设计（Astra）

| ID | 任务 | 负责 | 状态 | 前置 | 产物 / 验收 |
|---|---|---|---|---|---|
| T30 | 布局 Round 1：多分类 + 冗余方案（G2 前可逆） | Codex Astra `gpt-6.2-astra` | DONE（不作最终） | G1 已过；G2 未完成，按 D36 | `docs/astra-round1.md`：9 维、4 案、2 finalist；R1 A/B **均不接受为最终布局**，仅保留研究 |
| T31 | R1 方案选定与冻结 | York/Jutzly + lead | BLOCKED | T30；R1 A/B 否决 | R1 不选案；由 R2（T37）重新求解后再进入选案 |
| T32 | 详细结构、侧壁、支架、预补偿 DXF、装配图 | Astra | BLOCKED | T31/R2 选案 | 参数化源、STEP、预切缝补偿 DXF 分层 1:1、爆炸图、装配说明；最终版由 T50b 修订；全程 NOT FOR FABRICATION |
| T33 | 装配级碰撞、维修、重心、天线净空 | Astra | BLOCKED | T32 | 逐对检查表、最小间隙、未测参数敏感性；不得称为最终验证 |
| T37 | Astra R2：紧凑化 + 标准操控 + ID 重构 | Codex Astra `gpt-6.3-astra` / xhigh | DONE | 用户 D44；R2 任务书；G1；G2 未完成 | [T37 四案报告](astra-round2.md)；V 224×120×42 保留回退；NOT FOR FABRICATION |
| T38 | R2 总控验收 | lead | DONE | T37 | 独立复跑通过；四案/无电池/文件边界通过；V 保留 |
| T39 | R2 方案选定 | York/Jutzly + lead | BLOCKED | T38；R2.1 重开 | R2.1 精修后再统一选案；V 保留回退 |
| T44 | Astra R2.1：雕刻精修 + 摇杆遮蔽 + 八键紧凑 + 整机同步优化 | Codex Astra `gpt-6.3-astra` / xhigh | DONE | R2 V 基线；D46；G2 未完成 | [R2.1 报告](astra-round2.1.md) · [C14 STEP](../hardware/assembly/round2.1/results/C14.step)。C14 220×118×40.5，r14，V 保留 |
| T45 | R2.1 总控验收 | lead | DONE | T44 | 独立 verify 5 STEP/20 视图/3 SVG/150000 J；标准操控、V 保留、真实布尔、C12/C14 下界通过；摇杆内部互叠待实物 |
| T46 | R2.1 方案选定 | York/Jutzly + lead | BLOCKED | T45；R2.2 重开 | 由 R2.2 终审后统一选案；C14 保留回退 |
| T47 | HajiVILI-H1 R2.2：品牌/边框/Logo/字标/像素艺术/圆角/四侧/背面 | Codex Astra `gpt-6.3-astra` / xhigh | DONE | C14 基线，D48，旧 6.3 会话 | [R2.2 报告](astra-round2.2.md) · [转台与图册](../hardware/assembly/round2.2/results/index.html)。B + 28 mm + 3.5 |
| T48 | R2.2 总控验收 | lead | DONE | T47 | 独立复核通过；C14 保留；圆角柱风险已记录 |
| T49 | HajiVILI-H1 最终选案 | York/Jutzly + lead | BLOCKED | T48；R2.2.1 重开 | 由 R2.2.1 终审后统一选案；C14/R2.2 保留回退 |
| T54 | HajiVILI-H1 R2.2.1：C 方案定稿 + 品牌减重/Logo/字标/背面克制 | Codex Astra `gpt-6.3-astra` / xhigh | DONE | D50、D51，09:23 UTC 从 `8b404b7` 续跑原会话 | [正背与结构复核](astra-round2.2.1.md) · [转台与图册](../hardware/assembly/round2.2.1/results/index.html) · [证据](runs/2026-12-12-codex-astra-r2.2.1-63.md) |
| T55 | R2.2.1 总控验收 | lead | DONE | T54 | 独立 verify 496,308 顶点/4,732 曲线/9 贴图；比例、轮廓非实心、文字、481 实体不变通过 |
| T56 | HajiVILI-H1 最终选案 | York/Jutzly + lead | BLOCKED | T55；R2.2.2 重开 | 由 R2.2.2 终审后统一选案；C14/R2.2/R2.2.1 保留回退 |
| T57 | HajiVILI-H1 R2.2.2：星核 H 正背统一 + 品牌体系 | Codex Astra `gpt-6.3-astra` / xhigh | DONE | R2.2.1 C；D52/D53；原会话 | [R2.2.2 报告](astra-round2.2.2.md) · [六面/360](../hardware/assembly/round2.2.2/results/index.html) · [宣传图](../hardware/assembly/round2.2.2/press/README.md)；T57 主体 `46b5959` |
| T58 | R2.2.2 总控验收 | lead | DONE | T57 | 独立 verify 496,308 顶点/7 遮罩/5 图/20 文件；正 11.5/背 20 mm、evenodd/菱形、C/机械不变、品牌资源同源 |
| T59 | HajiVILI-H1 最终选案 | York/Jutzly + lead | READY | T58；G2 回填后复核 | 在 C14/R2.2/R2.2.1/R2.2.2 间选案；冻结外廓/布局；G3 关闭 |
| T60 | R2.2.2 宣传效果图（真实 CAD 多角度） | lead（本机真实渲染管线） | DONE | T57；最终 R2.2.2 几何 | 8 张：front/back/hero/desk/square/mark/plaque/block；[manifest](../hardware/assembly/round2.2.2/press/manifest.json)；真实 CAD/雕刻层，无虚构细节 |
| T61 | R3 可制造性设计与工程图交付 | Codex Astra `gpt-6.3-astra` / xhigh（新会话） | READY_FOR_T62 | R3 完成；`astra/r3` `bed1e8e` 已推；ZIP 通过完整性检查 | 136 件；MASTER 423×422 mm，净 0.0845 m²，占料 0.1785 m²，余料 52.69%；222 STEP/149 对 DXF/176 页 PDF；D59/D60/D61 落实；未放行 |
| T70 | HOS R1 软件工程（中文系统/仿真/NES/原生游戏） | Codex `gpt-6.3-astra` / xhigh（新会话） | READY_FOR_T71 | HOS 完成；`hos/r1` `490b5fd` 已推 | SDL2 主机 10/10、ESP-IDF 5.4.2 真实编译、hos.bin 378K、四游戏三关、全屏像素、MIT agnes；未真机/商业 ROM |
| T71 | HOS R1 独立验收 | lead + 独立审计 | READY | T70 `490b5fd` | 复核四游戏/全屏/中文/许可证/内存/性能/仿真/目标编译；真机与商业 ROM 单列未验证；通过后才可合并 |
| T72 | HOS R2 真机适配与实测 | Codex + 创作者 | BLOCKED | T71；硬件到货 | 真机 SPI/帧率/输入延迟/存档/ROM/电源；HOS R1 不伪造 | 真机实测后再评估合并；商业 ROM/APU/Flash/PCF 地址与极性未验证 |
| T73 | FC 兼容与优化 R1.1（上传/Flash/PPU/APU/性能） | Codex Astra `gpt-6.3-astra` / xhigh（续跑） | READY_FOR_T74 | `astra/fc-r1` `5050e00` 已推；R1.1 完成 | 18/18 Release+ASan；UART/Flash 上传/断点/299 故障点；七探针；410,608 B；四目标仍合成测试，商业 ROM/真机未测 |
| T74 | FC 兼容 R1 独立验收 | lead + 合法 ROM 实测（待用户协商） | READY | T73；需合法 ROM | 逐标题验证、ROM 装载/存档/音频/性能/真机；无 ROM 前只承认“合成测试”，不写“可玩” |
| T75 | HOS R2「H1 Stream」PC 串流 + 双向操控 | Codex `gpt-6.3-astra` / xhigh（新会话） | READY_FOR_T76 | `hos/r2` `5c45780` 已推 | 主机 PTY/UDP 回环 30 Hz；12/12；串口/Wi-Fi/本地目标编译；实机 USB/Wi-Fi/FPS/延迟 null；Wi-Fi 主候选 |
| T76 | HOS R2 独立验收 | lead + PC/真机实测 | READY | T75 `5c45780`；需物理 USB/Wi-Fi/真机 | 复核 480×320 全屏、双向、30 Hz 主机路径、真实桥/网络/SPI/延迟；真机未测项 null，不虚报 |
| T77 | R3.1.1 背面署名 + 完整安装标记/HTML/填充分层 | Codex Astra `gpt-6.3-astra` / xhigh（续跑） | READY_FOR_T78 | `astra/r3.1.1` `13cf769` 已推；图头修复后的正式版 | 仅背面设计者署名更新为 Yulsoh & Jutzly 实路径；背Fill→翻面→正Fill→CUT Line最后；836组内标；HTML 15页；verify2/verify3 文件核验通过；STOP 待试切 |
| T78 | R3.1.1 独立验收 | lead + 创作者 + 实物 | WAITING | T77 `13cf769`；文件核验已过；待同材试切/翻面/实物 | verify2 `0a7de2b` / verify3 `84f4de5` 文件、重建与预览来源 PASS；复核 3 文件分层/无CUT-BACK/836 标记/HTML/flip STOP；实机遮蔽与可读性未测；不放行 |
| T62 | R3 图纸/模型/文档独立交叉验收 | lead + 独立审计 | READY | T61 `bed1e8e` | MASTER 双面/切雕层/REF 过滤、136 件、施工方案、ZIP 复现；通过后才合并 main；不放行加工 |
| T63 | R3 GitHub 归档与复现说明 | lead | BLOCKED | T62 | 完整工程包、复现命令、版本/证据；NOT FOR FABRICATION |
| T34 | 纸板/无电样机验证 | 指导 + York/Jutzly | BLOCKED | T32/T33 | 装配顺序、开孔全行程、握持平衡、维修可行性记录 |

### E. 固件与游戏（Codex）

| ID | 任务 | 负责 | 状态 | 前置 | 产物 / 验收 |
|---|---|---|---|---|---|
| T40 | 固件骨架、HAL、主机仿真、CI | Codex | READY | T03 | 可编译目标、无硬件主机仿真、数据校验 CI、构建说明；引脚仅作候选配置 |
| T41 | 显示/输入/灯/蜂鸣器驱动 | Codex | BLOCKED | T20/T21、T40 | 驱动层与硬件解耦；PCF8574 整字节读取；屏幕针序到货后接入 |
| T42 | 原创 2D 平台游戏原型 | Codex | BLOCKED | T40 | 可玩关卡、暂停/退出、启动器；不使用原作资产 |
| T43 | 硬件在环联调与性能实测 | Codex + 创作者 | BLOCKED | T23、T41 | SPI 稳定频率、FPS、内存、输入延迟实测记录（O10） |
| T79 | ESP32 驱动自检固件（bring-up） | lead（用户直接指定） | REVIEW | 用户报告到货接线；`hos/r1` 基线 | `hos-drivers` `3e621bd`：六页自检（屏/PCF 扫描/八键/四轴/L3R3/LED/蜂鸣器）、串口状态行、BOOT 翻页/反显；ESP-IDF v5.4.2 自检与正常 HOS 目标构建通过；主机 11/11、仓库 7/7；`hos.bin` 355,536 B；**未烧录/真机结果 null**；不关闭 G2/G4；分支未合 main |

### F. 制造与验收

| ID | 任务 | 负责 | 状态 | 前置 | 产物 / 验收 |
|---|---|---|---|---|---|
| T50 | 试切、切缝/公差/螺丝参数确认（G2b 前半） | 创作者 | BLOCKED | T34 | 试切件与工艺参数记录；O09 关闭；切缝**不进入**来料 G2 |
| T50b | 切缝/公差回填、最终 DXF 修订（G2b 后半） | Astra | BLOCKED | T50、T32 | 修订版 DXF/尺寸表与偏差说明；G6 只审修订版；不得只改台账 |
| T51 | 加工放行与最终加工 | 创作者 | BLOCKED | G4、G6、T50 | 创作者签字确认；`NOT FOR FABRICATION` 解除记录 |
| T52 | 装配、通电与整机验收 | York/Jutzly + 创作者 | BLOCKED | T51、T43 | `tests/acceptance.md` 全关闭；照片与测试记录入库 |
| T53 | 结课展示与工程档案 | lead | BLOCKED | T52 | 版本、测量依据、迭代与实测记录汇总 |

## 4. 依赖关系

```mermaid
graph TD
  G0[G0 需求与资料基线<br/>DONE] --> T10[T10 Sol 元件库]
  G0 --> T40[T40 Codex 固件骨架/仿真]
  T10 --> T12[T12 模型库验收]
  T12 --> G1{G1 模型库通过}
  T20[T20 到货与商家资料] --> T21[T21 实测]
  T21 --> T22[T22 参数回填]
  T22 --> G2{G2 来料尺寸通过}
  G1 --> T30[T30 Astra 布局两方案]
  G2 --> T30
  T30 --> T31[T31 方案选定]
  T31 --> T32[T32 详细结构/预补偿 DXF]
  T32 --> T33[T33 装配级碰撞]
  T32 --> T34[T34 纸板样机]
  T33 --> T34
  T34 --> T50[T50 试切]
  T32 --> T50b[T50b 切缝回填/DXF 修订]
  T50 --> T50b
  T50b --> G2b{G2b 试切参数通过}
  T20 --> T23[T23 电气安全审核]
  T21 --> T23
  T23 --> G4{G4 电气安全放行}
  T40 --> T41[T41 驱动]
  T22 --> T41
  T40 --> T42[T42 游戏原型]
  T23 --> T43[T43 硬件联调]
  T41 --> T43
  G4 --> T51[T51 加工放行]
  G2b --> G6{G6 加工放行}
  T50 --> T51
  G6 --> T51
  T51 --> T52[T52 整机验收]
  T43 --> T52
```

## 5. 下一轮移交队列

| 顺序 | 接收方 | 任务 | 状态 | 文件 |
|---|---|---|---|---|
| 1 | Codex Sol `gpt-6.2-sol` | T10/T11 元件库重做/复核 | **已完成；G1 通过** | `docs/handoffs/sol-r1.md` |
| 2 | Codex | T40/T42 固件骨架与主机仿真 | 待用户批准额度后转交 | `docs/handoffs/codex-r1.md` |
| 3 | York/Jutzly | T20/T21 到货核验与实测 | 等到货 | `docs/measurement-plan.md` |
| 4 | STEM 创作者 | T23 电源/电平/加工审核 | 等到货 | `docs/measurement-plan.md` 附录 |
| 5 | Codex Astra `gpt-6.3-astra` | T37 R2 紧凑化重构 | **待 T38 复核（D44，xhigh）** | `docs/handoffs/astra-r2.md` |

**Astra R2 待验收**：[四案比较](astra-round2.md)，V 推荐复核，U 探索极限，W 留余量，P 仅带盒占位。G2 实测后复核，G3 选案权在 York/Jutzly + lead。

## 6. 预审关注点（仅算术核对，不是设计结论）

以下数字来自已登记参数，用于提醒 Astra 重点检查，**不构成需求变更或布局裁定**：

| 项 | 计算 | 结果 | 含义 |
|---|---|---|---|
| 屏侧净宽 | `(220…226 − 108.04) / 2` | 55.98…58.98 mm | 屏侧可用宽度 |
| 屏上下净高 | `(124 − 61.74) / 2` | 31.13 mm | 上下功能带高度 |
| AA 水平边距（若居中） | `(108.04 − 83.52) / 2` | 12.26 mm | 仅"AA 居中"假设 |
| AA 垂直边距（若居中） | `(61.74 − 55.68) / 2` | 3.03 mm | 前框开孔余量偏紧，需实测偏移 |
| 四键单排宽 | `4 × 19.9` | 79.6 mm | 大于屏侧 59 mm，单排横置不可行 |
| 四键 2×2 占位 | `2×19.9 × 2×13.3` | 39.8 × 26.6 mm | 接近 31.13 mm 功能带，需留间隙 |
| 摇杆裙边 | 手稿 25.8 mm | 25.8 mm | 与 31.13 mm 功能带接近 |
| 电池盒 | 手稿 76.2 × 41 × 20.3（含电池，未实测） | — | 与屏/板/线的深度叠加需专门核算 |

**已知参数歧义（不得当作实测）**：
- 摇杆：侧视是旋转 90° 绘制；`2.95 cm` 为轴向总高（疑含 0.9 板厚，前表面约 28.6 待核）、`2.58 cm` 为裙边径向，现库 29.5/25.8 的角色正确，但仍为手稿值、未实测；`1.48 cm` 为帽径候选（倾向 14.8，1.98 旧释读存疑）；`1.3/2.00 cm` 端点待核。Sol 不得把 25.8 当总高或把 29.5 当裙边；Astra 不得据此冻结开孔。
- 交通灯：手稿 `3.55 cm` 是灯组区域长度，**不是**三灯中心距；`1.28 cm` 是灯条宽、`2.14 cm` 是连接端最大横向外廓（板面内 Y）、`0.86 cm` 是沿板长段长；`dims.height` 保持 `null`（12.6/12.8 候选见 raw_annotations），LED 中心坐标仍为 `null`。
- 蜂鸣器：外廓 18.5 × 15.6 仅早期草图；`8.7` 是侧视轴向标注而非直径；总高未知。
- 屏幕：AA 相对 PCB 偏移未知；不能从无比例照片导出孔位。

## 7. 风险登记

| ID | 风险 | 影响 | 应对 | 责任 |
|---|---|---|---|---|
| R01 | 摇杆为手稿值：轴向总高 29.5（疑含0.9板厚）/ 裙边 25.8 角色已确认，帽径 14.8（19.8旧释读存疑）与轴向分段待核 | 面板开孔、支撑深度、厚度预算 | 到货实测；Sol 标 hand_sketch 并对帽径/分段做敏感性；Astra 开孔前复核 | York/Jutzly + Sol |
| R02 | 屏幕 AA 垂直边距估算仅 3.03 mm | 前框开孔崩边、压屏、可视区偏心 | 实测 AA 偏移；前框局部加强；纸板验证 | 创作者 + Astra |
| R03 | 屏侧宽度放不下四键单排 | 初始外廓/布局被迫调整 | Astra 比较 2×2 簇、错层、外廓演进；不预先锁定 | Astra |
| R04 | 无 Sol/Astra 直连通道 | 协作延迟、版本错配 | 提示词 + 仓库契约 + lead 验收；每轮以 commit 为准 | lead |
| R05 | Astra 轮次返工成本高 | 返工成本高 | G1+G2 后一次性派发 Round 1；Round 1 只比较不细化 | lead |
| R06 | 屏幕/PCF 商家资料缺失 | 电气与开孔无法冻结 | 到货前只做元件库/资料准备；Astra 布局等 G1+G2；未知保持 null | York/Jutzly + lead |
| R07 | 电源安全与电池方案未批 | 不可通电、不可内置电源 | 创作者书面审核；开发仅用成品 USB 供电 | 创作者 |
| R08 | 板厚/切缝/公差未知 | DXF 装配间隙失准 | 试切件 + 测量；参数化补偿 | 创作者 |
| R09 | 屏幕针序/PCF 极性未知 | 固件引脚与输入逻辑返工 | HAL 抽象 + 配置化；不硬编码 | Codex |
| R10 | 产品名未定 | 外部雕刻无法定稿 | 保留可编辑留白；不擅自命名 | York/Jutzly |

## 8. 协作与验收规则

1. 每轮交付必须给出：commit hash、实际生成文件清单、可复现命令、验证结果、限制与未决参数。
2. 任何"已测试/已验证/可制造"的表述，必须有仓库内报告和证据；元件模型验证 ≠ 实物验证。
3. 未知尺寸保持 `null`；临时值必须写入 assumptions 并标注影响与回填方法；不得把照片推算或商家标称写成实测。
4. 不擅自改冻结需求、不重选型、不扩大 V1 功能；确需变更时先提交证据与建议，由 lead 记入决策记录。
5. 不命名产品、不雕刻最终名称；不给出激光设备操作参数；不指导锂电池改造。
6. 跨智能体不重复建模：Astra 直接消费 Sol 模型；Codex 不生成 CAD 模型，Sol 不写整机结构。

## 9. 变更记录

| 日期 | 变更 | 依据 |
|---|---|---|
| 2026-12-11 | 建立台账、任务编号、门槛与移交队列 | 总控接管；仓库现状 |
| 2026-12-11 | 新增数据核验脚本与测量清单 | 防止参数/索引漂移，降低重复询问 |
| 2026-12-11 | Astra 改为 G1+G2 后派发 | 避免基于未测尺寸返工 |
| 2026-12-11 | 归档 GPT 手稿释读稿并核验：摇杆侧视旋转90°，2.95=轴向总高、2.58=裙边；1.48帽径候选/1.98旧释读等不确定项进 raw_annotations | 原图核验；S08 |
| 2026-12-11 | 审计修复：G2 拆为来料/G2b 试切；新增 measured 状态与 S09 实测来源；P01 候选不计装机；Astra 未过门槛停止；补 D33/D34 | doc-audit R1 |
| 2026-12-11 | param-audit 交叉复核：数值转写无高置信度错误；L01 的 2.14/1.28 基准经原图复核维持（audit 判读不成立），0.86 改名 end_tab_length；J 帽径候选14.8写入 basis，数值仍 null | param-audit + 原图 |
| 2026-12-11 | 审计 R2 结构修复：依赖图与台账对齐；新增 T50b 切缝回填/DXF 修订；G2b/G6 拆清；T42 改阻塞；P01 移出 G2 强制项；补 git 基线/额度/审批检查 | repo-consistency + handoff-review |
| 2026-12-11 | 最终复核：L01 height 降 null、J 起面/帽径措辞统一、G2/O09/P01 澄清、T06 关闭；C03 超时无结论 | final-data/final-handoff |
| 2026-12-11 | Sol R1（DSH 代跑）合并：9 类 + M01_M02；161 项测试、复现 0 差异；**技术自检通过，但执行模型不符，G1 未关闭** | commit `2878fe2` / merge `391afba` |
| 2026-12-11 | **工具链更正**：DSH 子代理 `sol`/`astra` 不是 Codex GPT-6.2；DSH Sol 仅 preliminary，DSH Astra 已停；G1 重开 | 用户指出；`docs/audit-log.md` R3 |
| 2026-12-12 | T37 四案交 T38 复核，未定案，G2/G3/G6 状态不变 | D41–D45、[R2 报告](astra-round2.md) |
| 2026-12-12 | T44 交 T45 复核。保留 V，C14 先核，G2/G3/G6 不变 | D46、D47、[R2.1 报告](astra-round2.1.md) |
| 2026-12-12 | T47 整机设计交 T48，总控未验收。C14 保留回退，G2、G2b、G3、G6 未关闭 | D48、D49、[R2.2 评审](astra-round2.2.md) |
| 2026-12-12 | T54/T55 完成：C 保留；Logo 66%/64% 轮廓留白；字标 75.75%；481 实体不变；T56 待 G2 后选案 | D50、D51、[R2.2.1 报告](astra-round2.2.1.md) |
| 2026-12-12 | **R2.2.2 启动**：正面 E 型「星核 H」11.5 mm；背面保留 R2.2.1 小描边三叶草；其余不变 | `docs/astra-r2.2.2-brief.md` |
| 2026-12-12 | **R2.2.2 范围升级**：三叶草退出，正背统一星核 H；品牌目录/BRAND.md/GitHub 资源；WIP `93d4b7b` | D53、`docs/brand/` |
| 2026-12-12 | **R2.2.2 完成/验收**：正 11.5 / 背 20 mm 星核 H；宣传图 8 张；verify 通过；T57/T58/T60 完成 | D53、[R2.2.2 报告](astra-round2.2.2.md) |
| 2026-12-12 | **R3 已排程**：14:30 UTC 定时触发新 `gpt-6.3-astra` / xhigh 工程会话；R2.2.2 为基线 | `docs/handoffs/astra-r3.md` |
| 2026-12-12 | **R3 启动**：14:30 UTC 新会话 `astra/r3`；模型/档位已核验 | session `01a26aa9-c93b-7223-8d0f-ddcebd0f6f00` |
| 2026-12-12 | **补充协议**：采用 MIT License；版权人 HajiVILI；第三方/商标/加工放行边界见 `docs/license.md` | `LICENSE` |
| 2026-12-22 | 新增 T79 ESP32 驱动自检固件（`hos-drivers` `3e621bd`）：仅目标编译/宿主渲染，未烧录；用户报告实物到货并按候选引脚接线；G2/G4 未关 | 用户直接指定 lead 实现；自检说明与运行清单在分支 |
