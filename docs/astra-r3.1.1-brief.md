# R3.1.1 · 机器图安装辅助标记与切雕分层

**只做 R3.1.1；R3.1.2 暂不启动。**

- 基线：`astra/r3` `bed1e8e`
- 分支/worktree：`astra/r3.1.1` / `/home/ubuntu/hajivili-astra-r3.1.1`
- 执行：Codex `gpt-6.3-astra` / xhigh，全新会话
- 审批/确认主体：创作者 HajiVILI / HajiVILI_official / Yulsoh & Jutzly

## 问题

- 机器图 CAD 缺少安装辅助标记的雕刻表达；现有 `MARK_POSITION` 未进入 `ENGRAVE_*` 层。
- 切割层与雕刻层必须明确分开；正/反必须分开处理，不能叠面。
- 先快速产出可用于机器试刻的 DXF；再补正式版。

## 任务

1. 快速试刻 DXF（优先）：
   - 前/后各一份，只含雕刻层；
   - 新增 `ENGRAVE_ASSEMBLY`（安装辅助标记/对位标记）；
   - 保留 `ENGRAVE_ART`、`ENGRAVE_LOGO`；
   - 不含 `CUT_*`、`REF_*`、尺寸/件号；
   - 标记只允许内部接合面，装配后外部不可见。
2. 正式 R3.1.1：
   - 切层与雕层可分开文件或同文件严格分层；必须能独立导出；
   - 正/反分开（`FRONT`/`BACK` 或 `MASTER`/`MASTER-I` 对应）；
   - `ENGRAVE_ASSEMBLY` 与实际装配定位一致，不得只把旧 `MARK_POSITION` 原样改名；
   - 机器文件无 REF；原始设计图保留 REF_DIM/PART_NO/NOTES；
   - 切雕图元不得重叠/混层；标记不得出现在外表面。
3. 验证：
   - 图层/图元计数、切雕零混层、REF 过滤、正反不叠、内部标记可见性；
   - 1:1 mm、AC1024 DXF；无 DWG；
   - 生成前后试刻包与正式包；全部 `NOT FOR FABRICATION`。
4. 不改硬件、不合并 main、不改 R2.2.2；不做 R3.1.2。

## 交付

- `R3.1.1-ENGRAVE-FRONT-QUICK.dxf`、`...BACK...`（可先交）；
- 正式切/雕分层文件、图层映射、验证记录、试刻说明；
- 不伪造机器/教师/真机结果。
