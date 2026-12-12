# 审计与处置记录

> 目的：把独立审计的发现、采纳/否决理由和最终落库位置固定下来，避免"审计说过了但仓库没改"或"改过又漂移"。
> 审计方均为**只读**代理；审计意见不自动等于事实，必须对照原图/数据/代码复核后处置。
> 本文件只记录影响工程数据、门槛、安全边界或移交的发现，不复述完整对话。

## R1（2026-12-11，HEAD `2224a34` 前后）

| ID | 审计方 | 发现 | 处置 | 状态 |
|---|---|---|---|---|
| A01 | doc-audit | G2 同时要求"板厚/切缝"，与 T30/T50 形成循环 | G2 拆为来料尺寸；新增 G2b 试切；T50b 回填修订 DXF；G6 审修订版 | 已修 |
| A02 | doc-audit | measurement-plan 要求 `measured` 但 check_repo 不接受；且误用 S08 | 脚本接受 `measured` 并强制 `S09 实测 YYYY-MM-DD`；S09 预留；S08 仅释读 | 已修并加测试 |
| A03 | doc-audit | BOM installed 17 把候选 P01 算作装机 | BOM 改为 16 装机 + 1 候选 + 1 备用；D34；脚本逐项校验 | 已修 |
| A04 | doc-audit | Astra 任务书"未过门槛停止"与"先做可逆布局"矛盾 | 两处都改为停止并回报；Astra 门槛改用 G1/G2 | 已修 |
| A05 | doc-audit | D33 CAD 格式、D34 计数口径缺失 | 新增 D33/D34；task-board 更新 D01–D35 | 已修 |
| A06 | param-audit | 数值标签无高置信度转写错误；L01 2.14 被误判为灯条宽 | 原图复核否决该判读：2.14 为连接端高度、1.28 为灯条宽；0.86 改名 `end_tab_length` | 已修/已否决 |
| A07 | param-audit | J 1.48 倾向帽径 14.8；2.95 起面不明 | `cap_diameter` 保持 null、basis 写候选 14.8；2.95 标"疑含 0.9 板厚" | 已修 |
| A08 | safety-scope | S01 被写成"实测手稿"；README"经原图核验"夸大；电池盒数字缺来源标签 | 改为"手绘标注/非实测""关键点抽查""手稿含电池" | 已修 |
| A09 | safety-scope | GPT 释读稿正文"手稿实测标注"可能误导 | 文首加归档警语；记录原文 sha256；正文保留 | 已修 |
| A10 | checker-review | 脚本漏检 repeated ID、空 JSON、measured S08、reserved GPIO、坏链范围等 | 脚本加固；新增 `tests/test_check_repo.py` 7 项回归 | 已修并验证 |

## R2（2026-12-11，HEAD `9d051f0` 前后，6 路 max 只读审计）

| ID | 审计方 | 发现 | 处置 | 状态 |
|---|---|---|---|---|
| B01 | l01-forensic | 2.14=连接端高度、1.28=灯条宽、0.86=沿板长段长，均与现行库一致；侧视 1.28 与详图 1.26 可能含/不含 PCB | 保留 L01 轴向判定；`dims.height` 降为 `null`，12.8/12.6 候选进 `raw_annotations`，待实测 | 已修 |
| B02 | joy-m02-forensic | 摇杆侧视旋转 90°确认；2.95 起面可能含 0.9 板厚（前表面约 28.6）；1.48 更像帽径 14.8；1.98 未确认 | 更新 J basis/raw；帽径仍 null；M02 `board_separation` 改名 `stack_gap`；6.28/0.85/0.24 降级为装配链/连接器候选 | 已修 |
| B03 | repo-consistency | 移交提示词固定旧 hash；依赖图与台账不一致；T50 后无 DXF 回填 | 提示词改为 `git rev-parse HEAD`；重画依赖图；新增 T50b；T42 改 BLOCKED；P01 移出 G2 强制项 | 已修 |
| B04 | repo-consistency | Astra 守卫只查 O01/O02/O04，manifest 存在≠G1 通过 | 改为核对 task-board G1/G2 + O01/02/03/04/05/06/14 + O09 板厚/幅面；未过只读回报 | 已修 |
| B05 | handoff-review | `handwritten-notes.md` 用"宽度"描述 0.86/2.14，与 Sol 提示词的轴定义冲突 | 在 Sol 提示词与 references README 明确优先级：原图+components > 提示词 > transcript；transcript 仅历史 | 已修 |
| B06 | handoff-review | Sol/Codex 基线漂移；J 起面缺失；raw_annotations 规则未写入 | Sol 提示词补 2.95 起面、帽径、raw_annotations 与优先级；基线改为动态 HEAD | 已修 |
| B07 | handoff-review | Codex 提示词的额度表述与 task-board 的 Astra 表述冲突；且侵入 T41 真实驱动、CI 验收不可执行 | 按用户 2026-12-11 政策统一为“Codex 为唯一额度方”；ESP32 仅 stub；CI 仅在授权时要求；写权限分支 | 已修 |
| B08 | handoff-review | Astra 提示词缺 R06/R07、J 起面、constraints 假设，且让 Astra 改台账 | 补 R06/R07/起面/假设；改为只回报 lead | 已修 |
| B09 | checker-review | 脚本重复 ID、空对象、GPIO 语义、measured 来源、BOM 类型、链接解析等盲区 | 加固脚本；新增注入测试；`tests/test_check_repo.py` 通过 | 已修 |

## 未关闭

- 实物尺寸、AA 偏移、屏幕/PCF 厚度与针序、摇杆帽径与运动包络、灯板总高、按键行程/焊点、蜂鸣器总高、主控组合高度：全部等待到货实测（G2）。
- G1 模型库尚未交付；G2 尚未开始；Astra 不得启动。
- 审核方审批点：G2b 试切、G4 电气、G6 加工。

## 处置规则

1. 审计发现先进入本表，不直接改权威数据；改动必须同时给出来源与影响。
2. 审计结论与原图/实测冲突时，以原图和实测为准，并在本表记录否决理由。
3. 任何 `measured` 只能引用 S09；S08 永远是释读。
4. 任何加工文件在 G6 前保持 `NOT FOR FABRICATION`。

## R2b 最终复核（2026-12-11，HEAD `9fcce2c`）

| ID | 审计方 | 发现 | 处置 | 状态 |
|---|---|---|---|---|
| C01 | final-data | L01 高度 12.6/12.8 存在含/不含 PCB 歧义，1.28 在平面/侧视两处含义不同；J 说明仍有旧起面/19.8 残留；S08 规则允许不确定值用 hand_sketch | L01 `dims.height` 降 null，候选进 raw；J notes 统一“PCB 外缘、疑含 0.9”；删 19.8 候选；S08/落库规则改为“不确定一律 null” | 已修 |
| C02 | final-handoff | 工作区脏；Sol 冲突处置与 L01 裁决表述打架；Astra G2 转述漏 P01/O09 细节；Codex T42 与游戏要求冲突；README 状态把 Astra 写成可转交 | 提交后再转交；Sol 改为“第5节已裁决除外”；Astra G2 逐字引用并限定 O09 仅来料；Codex C 降为 T40 后 stretch；README 改为 Sol 可转/Codex 待批/Astra 暂缓 | 已修 |
| C03 | final-consistency | 运行超时，已中断，无独立结论 | 由 C01/C02 与 repo-consistency 覆盖；未发现新的未修项 | 已关闭（无结论） |

## R3 工具链更正（2026-12-11，HEAD `7079584`）

| ID | 审计方 | 发现 | 处置 | 状态 |
|---|---|---|---|---|
| D01 | 用户/lead | 项目要求的 Sol/Astra 是 Codex `gpt-6.2-sol` / `gpt-6.2-astra`；此前 `sol`/`astra` 是 DSH 子代理名，底层为 DeepSeek V4.1 Flash；DSH Sol 产物被误记 G1 通过 | 停止 DSH Astra；DSH Sol 产物标 preliminary；G1 重开；台账/README/验收记录更正；新增 D37 执行模型绑定；待 Codex Sol 重做/复核后重新验收 | 已修 |
