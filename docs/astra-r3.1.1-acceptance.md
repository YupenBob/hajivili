# R3.1.1 正式验收记录（DSH 接管）

**NOT FOR FABRICATION · 交审候选**

- 基线：`astra/r3` `bed1e8e` + R3.1.1 WIP `fb13cad`
- 执行：DeepSeek V4.1 Flash max（DSH lead）+ 三个只读子代理；不冒充 Astra
- 工作树/分支：`/home/ubuntu/hajivili-r3.1.1` / `r3.1.1-dsh`
- 机构：136 件木壳；局部框 423 × 422 mm
- 机器文件：
  - `R3.1.1-CUT-FRONT.dxf`：136 外轮廓 + 68 内孔
  - `R3.1.1-ENGRAVE-FRONT.dxf`：ENGRAVE_LOGO 209、ENGRAVE_ART 157、ENGRAVE_ASSEMBLY 178
  - `R3.1.1-ENGRAVE-BACK.dxf`：ENGRAVE_ASSEMBLY 59
  - 设计原图：FRONT/BACK，含 REF_DIM/PART_NO/NOTES
- 安装辅助标记：237 个（178 正 / 59 背）；尖点为对位点、两翼为方向；按 STEP 接合面重新定位；非旧 `MARK_POSITION` 直接改名
- 离线验证：
  - 切/雕零混层：通过
  - 最小切雕边距：FRONT ART 0.309311 mm、FRONT ASM 0.431110 mm、BACK ASM 0.728454 mm、LOGO 10.4 mm
  - 136 件逐件轮廓/孔位：通过
  - REF 仅设计图、机器文件无 REF：通过
  - 快速包：FRONT 178、BACK 59；无切层/REF
  - STEP 穿窗：530 实体、186,345 三角形、6,944 目标、0 可见；反面 5,104 条对照；S02 端口斜视 18,969,120 条、0 可见
- 未完成/未放行：实物遮蔽、实际切缝/功率/深度、装夹、材料批次、创作者签字；背面字标改名待定；R3.1.2 未启动
- 快速试刻包：`R3.1.1-QUICK.zip`（修正版，前 178/后 59）

## 独立审计补充（2026-12-15）

- 三个只读子代理分别完成形式验收、R3 基线交叉核对、安装标记审计；均未修改文件。
- 几何结论：136 件、外轮廓/孔位、切雕分层、正背面、REF 过滤与 R3 `astra/r3` `bed1e8e` 一致；无漏件/多件/几何改动。
- 标记结论：237 个不是旧 `MARK_POSITION` 直接改名；181 个旧尖点保留、36 个移位、12 个基准移交、8 个新增、2 个删除；全部在接合面内，最小边界余量 0.43111 mm。
- 新增 `marks.csv` / `marks.json`（237 行），正式包内可逐标追溯 `id/side/normal/mate/target/uv/dxf_mm`。
- 机器 DXF 已补回图层工艺说明（CUT/ENGRAVE/ASM），Details 405 个 DXF 已重写；无几何变化。
- `R3.1.1-CUT-FRONT.dxf` 是正反共用贯通切割，**没有 CUT-BACK 不是漏件**；背面仅 `ENGRAVE-BACK` 内标 + `DESIGN-BACK` 参考。
- 标记尺寸约 0.30 × 0.36 mm，纸质/实物可读性和木纹遮蔽必须试刻确认；不能只凭离线 0 可见放行。
- 仍然待定：背面字标改名；切缝/功率/深度/装夹/材料批次/创作者签字；R3.1.2 未启动。
