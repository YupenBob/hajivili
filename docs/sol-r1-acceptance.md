# Sol R1 元件模型库 · Codex Sol 验收记录

- 验收日期：2026-12-11
- 验收人：lead（项目总控）
- 结论：**G1 模型级验收通过**。这是模型级通过，**不是实物验证、不是装配级碰撞、不是电气或制造放行**。

## 1. 执行身份与证据

| 项 | 记录 |
|---|---|
| 角色 | Sol（Codex GPT-6.2-Sol） |
| 渠道 | Codex CLI 0.169.0，`session_meta.originator=codex_exec` |
| 模型 / 档位 | `gpt-6.2-sol` / `high`（`turn_context` 与 session rollout 核验） |
| 提供方 / 认证 | `openai`；`codex login status` = `Logged in using ChatGPT` |
| 工作目录 / 分支 | `/home/ubuntu/hajivili-codex-sol` / `sol/codex-r1` |
| 基线 / 生成源提交 | `c4861ba` / `3d64f78` |
| 交付 commit | `25d59b0`（模型库）；`00dc12c`（运行清单） |
| 合并 commit | `7affc03` |
| Session | `01a265d3-99db-71e2-9422-ff25ec30420b` |
| 运行清单 | [docs/runs/2026-12-11-codex-sol.md](runs/2026-12-11-codex-sol.md) |
| 原始日志 / 模型摘录 | [raw/codex-sol-r1.jsonl](runs/raw/codex-sol-r1.jsonl) / [raw/codex-sol-r1.model.json](runs/raw/codex-sol-r1.model.json) |

模型 ID 与推理档位不是推测：`turn_context` 与 session rollout 均为 `gpt-6.2-sol` / `high` / provider `openai`；运行清单记录了命令、session、基线与退出码。此前的 DSH preliminary 产物只作为被审查输入，未被直接验收。

## 2. 审查方式

Codex Sol 没有推倒重建，而是逐类独立复核 DSH preliminary 库：

- 对照 `hardware/components.json`、S01/S02、S03 照片和 S08 规则；
- 逐件回读 body/material/envelopes，检查有效性、壳闭合、正体积、Body/Connector 分离；
- 复跑并扩展 `check_models.py` / `check_repro.py`；
- 保留 24 个 STEP 的原始几何与 DATA 区（仅补文件头制造状态），其余 55 个按证据修订；
- 修订记录写入 `hardware/models/validation.md`，决策记录 D39。

**未修改** `components.json` / `bom.json` / `gpio-map.json` / 冻结需求；无 `measured` 值；无 DXF/DWG/NC。所有导出标记 `provisional / NOT FOR FABRICATION`。

## 3. 独立复验结果

| 检查 | 结果 |
|---|---|
| manifest | 10 条（9 类 + M01_M02），`partial=false`，路径全部存在 |
| 模型级检查 | `check_models.py`：**449 项通过 / 0 失败** |
| 复现性 | `check_repro.py`：**79 个 STEP 全部逐实体复现，0 失败** |
| 仓库检查 | `tools/check_repo.py`：0 错误 / 0 警告 |
| 单元测试 | 仓库 7 项通过 |
| 假设 | 72 条，均有来源/依据/影响/回填/可信度，且被 manifest 引用 |
| 权威数据 | 指纹一致；无 `measured`；无越界修改 |
| 依赖 | CadQuery 2.7.0 + OCP 7.9.3.1.1；`pip check` 1 项声明区间差异，已记录 |

## 4. 关键修订与仍需 G2 的项

- M01/M02：针座/针尾、I/O 排、DC/辅助排针干涉、M01 在 M02 上的实际刚体变换与 USB 位置。
- J/K：摇杆轴向与裙/杆/帽连续运动包络；按键中段、焊点、胶区避让与下压扫掠。
- L01：连接耳—窄颈—灯区轮廓；灯心仍为低可信占位。
- A01/D01/E01：连接器/线束方向、D01 背面贴合、E01 侧向 I2C 电缆。
- **G2 仍必须实测**：D01 AA 偏移/孔/厚度、J 帽径/起面/运动、K 行程/焊点、L01 灯心/总高、M01/M02 板厚/母座/堆叠、E01 针序、A01 总高、P01 候选；不得据本模型冻结开孔或外廓。

## 5. 放行

- **G1 关闭（模型级）**：Codex Sol 产物通过独立复验，可作为 Astra 输入。
- **G2 未开始**：来料实测仍待完成；Astra 按 D36 只做可逆概念，不冻结。
- **G3 未开始**：布局方案需 Astra 交付后由 York/Jutzly/lead 选择。
- 任何 DXF/加工文件在 G6 前保持 `NOT FOR FABRICATION`。
