# HajiVILI-H1 · R3.1.1 试刻图纸审查

**NOT FOR FABRICATION**　本版取代 0b074a8 中有穿窗视线的首轮文件，请按下表核对数量。仅供离线核对。未实测、未试刻、未获创作者放行。机器导入、实际可见性与加工结果均为 null。加工负责人负责工艺与现场安全。

| 整板文件 | 来源 | ENGRAVE_ART | ENGRAVE_LOGO | ENGRAVE_ASSEMBLY |
|---|---|---:|---:|---:|
| R3.1.1-ENGRAVE-FRONT-QUICK.dxf | R3 MASTER 正读 | 157 | 209 | 178 |
| R3.1.1-ENGRAVE-BACK-QUICK.dxf | R3 MASTER-I 内面 | 0 | 0 | 59 |

正反指排版的两面。两文件分开查看，不可叠成单面。正板、背板和四侧板的外饰同在 FRONT 的六个独立位置。FRONT 的开口尖标只在内部零件，含屏窗余料中的 CD07。CB07 的两个标记转到 S01、S04 内侧。BACK 只在六块外板的内接合面有尖标，不重复外饰。标记尖端是对位点，两翼中线给出装配方向。逐标记录见正式包 `marks.csv` / `marks.json`；本包不附文字。

离线核对以 R3 归档排版为准。AC1024，1:1 mm，局部框 423 × 422，DXF 原点在框左下，X 向右，Y 向上。BACK 已按 X′ = 423 − X 左右翻面，Y 不变。两面共用原点，不按图元外包框各自居中，不再镜像。局部框不代表实测板幅。0 与 Defpoints 是空系统层。无切线、参考、尺寸、件号、图框、字体或设备参数。原图与审核记录随正式包提供。任何图层、比例或面向偏差均需回查。创作者为 HajiVILI / HajiVILI_official / Yolsoh & Jutzly。
