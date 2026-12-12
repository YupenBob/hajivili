# Astra R3 执行单（新建工程会话）

> **不要接续 R2 美学会话。** R3 是新工程任务，使用新的 Codex 会话。

- 模型/档位：`gpt-6.3-astra` / `xhigh`
- 渠道：Codex CLI（新 `codex exec` 会话，不是 `resume` 美学会话）
- 基线：**R2.2.2 最终验收**（main `cc5cdc8`；R2.2.2 报告/STEP/雕刻层）
- 任务书：`docs/astra-r3-brief.md`
- 切雕分层硬约束：`docs/r3-layer-spec.md`
- 建议 worktree/branch：`/home/ubuntu/hajivili-astra-r3` / `astra/r3`
- 输出：`hardware/assembly/round3/`、`docs/astra-round3.md`、`docs/runs/…`
- 状态：**NOT FOR FABRICATION**；加工放行前教师签字

## 核心

以 R2.2.2 为工业设计基线，把完整数字模型转为学校现有 2 mm 木板激光切割/雕刻可制造方案。四角层叠 + 四边直板混合木壳；一体化承力角件探索；PVA 优先；内部托架/线束/屏幕/按键/摇杆工程化；公差参数化；完整 DXF/SVG/STEP/PDF、板件编号/清单/排版、装配/维修/剖面文档、碰撞/公差/可制造性验证。**取消独立 R3.1**；未知尺寸参数化并列出放行前复核，不得停工等硬件。

## 硬约束

- 保留 220×118×40.5、28 mm 角区、超椭圆、C14 操控、摇杆遮蔽、C 操控装饰、星核 H、无电池供电、现有硬件；局部制造冲突须量化。
- 不假设 CNC/3D 打印；加工/胶/材料由教师审核。
- **切割层与雕刻层明确分开**：`CUT_*` / `ENGRAVE_*`；机器文件只含 CUT/ENGRAVE + 仅内部 `MARK_POSITION`；`REF_*`（尺寸/件号/说明/图框）保留在原始设计图，导出机器文件时过滤。
- **定位标记必须有，且只在内部结构/接合面，装配后外部不可见。**
- 不得伪造 DWG；DWG 只有在真实生成+验证能力时才交。
- 全部 mm、1:1；品牌字标/文字为实际矢量路径。
- 无加工放行；所有输出 NOT FOR FABRICATION。

## 交付

参数化源、整机 STEP、独立零件、AutoCAD 兼容 DXF、SVG 雕刻、PDF 工程图/索引、板件清单/排版、编号爆炸图、四角层叠/接合剖面、正背板连接、装配/维修顺序、尺寸复核清单、教师审核/加工放行清单、碰撞/公差/可制造性报告、R2.2.2→R3 差异、GitHub 归档/复现。

## 运行

- 新建 Codex 会话，核验实际 `gpt-6.3-astra` / xhigh / session / 日志。
- 只提交 `astra/r3`，不 push main；lead 独立交叉验收后合并。
- 额度不足保留 WIP/commit/日志；不得用 DSH 替代 3D/工程图。
