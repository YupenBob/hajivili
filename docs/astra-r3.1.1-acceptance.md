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
