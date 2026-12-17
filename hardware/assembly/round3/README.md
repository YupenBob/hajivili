# HajiVILI-H1 · R3 工程包

**NOT FOR FABRICATION**　哈基维利 · HajiVILI_official · Yulsoh & Jutzly　|　T61　|　mm

[装配与剖面图册](results/atlas.pdf)　[单件原大图](results/parts.pdf)　[板件排版](results/nest.pdf)　[完整 STEP](results/HajiVILI-H1-R3.step)　[工程报告](../../../docs/astra-round3.md)　[运行记录](../../../docs/runs/2026-12-12-codex-astra-r3-63.md)

[MASTER 总图 PDF](results/MASTER.pdf)　[施工方案](../../../docs/r3-construction-plan.md)　[施工打印版](results/r3-construction-plan.pdf)　[合框与背钉](results/frame61.pdf)

![混合木壳](results/preview/hero.jpg)

## 大板优先，四张 A3 备用

[MASTER 原图](results/design/MASTER.dxf) · [候选](results/machine/MASTER.dxf) · [带件号 PNG](results/preview/MASTER.png) · [坐标和翻面](results/master.csv) · [排版搜索](results/master.json)

[MASTER-I 内面原图](results/design/MASTER-I.dxf) · [仅内标候选](results/machine/MASTER-I.dxf) · [翻面 PNG](results/preview/MASTER-I.png)

一台共 136 件，各一件，MASTER 与 A3 方案二选一。大板可超过 3 × 2 m。MASTER 只占局部 423 × 422，按实际轮廓留件距 5、留边 8。35 对角片交错，CB07 和 CD07 在 F01 屏窗余料内。两者同样是独立件。原件翻轴与正读面保持，整体相对单件只平移。内件十字 188 个。六块外板内侧另外 43 个十字只在 MASTER-I，点 U′ = 423 − U，V 不变。母板整体翻面还需按实幅重定局部框左缘。两面不得叠成同面，翻面图不增件数。

木件净面积约 0.0845 m²。四张 A3 约 0.499 m²，差约 0.414 m²（83.07%）。MASTER 占 0.178506 m²，区内未成件 0.094047 m²，框外保留整材。切缝、木纹、试样及用料由创作者确认。[接触与止转](results/interfaces.json) · [施工与 BOM 核对](results/construction.json)

## 从图号找文件

| 需求 | 入口 |
|---|---|
| 件号、数量、材料、局部原点、排版位置 | [parts.csv](results/parts.csv) · [nest.json](results/nest.json) |
| 组号、紧固件、贴合垫、通道和 STEP 对应 | [assembly.json](results/assembly.json) · [独立 STEP](results/step) |
| 保留标注的设计图 | [design](results/design) · [正板](results/design/F01.dxf) · [正板内标](results/design/F01-I.dxf) |
| 已过滤参考层的候选副本 | [machine](results/machine) · [SVG](results/svg) · [图层规范](../../../docs/r3-layer-spec.md) |
| 审查证据 | [输入](results/inputs.json) · [跨格式回读](results/crosscheck.json) · [归档 SHA-256](results/sha256.json) |
| 运动、碰撞、维修 | [连续带与扰动](results/motion.json) · [装配](results/validation.json) · [后抽](results/service.json) |
| 工艺与内标 | [角区搜索](results/search.json) · [配合](results/fit.json) · [遮盖件](results/registration.json) · [斜视抽查](results/sight.json) |
| 走线和图案 | [线道表](results/harness.csv) · [弯曲试探](results/harness.json) · [雕刻审核](results/engraving.json) · [视图](results/preview) |

装配从正面左上起算，X 右、Y 下、Z 向背。所有独立 STEP 保持安装位，可在同一原点叠放。整机包含青橙色空间预留。Body、Connector、Cable 使用分名实体，Motion、Service、Mount 只参与分工况检查。装配的 J-L、J-R 板在副本上带暂定通孔。原始 Sol 板保持无孔，孔中心不具备实测效力。

### 图层与方向

| 图层 | ACI | 线型 | 内容 |
|---|---:|---|---|
| CUT_OUTER | 1 | CONTINUOUS | 一件一个闭合外轮廓 |
| CUT_INNER | 3 | CONTINUOUS | 闭合内窗、六角腔、圆孔 |
| ENGRAVE_LOGO | 30 | CONTINUOUS | 星核 H、名称、团队、署名及仓库字标 |
| ENGRAVE_ART | 5 | CONTINUOUS | 边框、像素、方向标、端口字形等闭合雕刻边界 |
| MARK_POSITION | 6 | CONTINUOUS | 仅内部接合面短十字，中心坐标见 registration.json |
| REF_DIM | 4 | CONTINUOUS | 原图外接尺寸、孔径、中心线 |
| REF_PART_NO | 7 | CONTINUOUS | 原图图号、排版件号 |
| REF_NOTES | 8 | CONTINUOUS | 原图说明、内面参考轮廓和图框 |

- DXF 为 AC1024，模型空间 1:1，INSUNITS=4。颜色用于识别，工艺以图层语义和审核为准。机器副本重建时只复制白名单实体。DXF 系统空层 0、Defpoints 不承载候选图元。状态写在文件头 999 注释，避免生成外露文字。没有 DWG。
- 外板 F01、F02、S01–S04 的正读图只有切割与外饰。相应 `-I` 是左右翻面的内标专图，机器副本只保留 MARK_POSITION，不能与外表同面叠加。N01-I 是整幅镜向，内面专图均不另计件。N02、N03 分别放上方两角、下方两角。N04 收纳内件。
- 独立图坐标看向制图面。CSV 与 SVG 的 U、V 从左上向右下，DXF 坐标为 (U, 展开高−V)。非外板的 XY 件翻轴 u 表示从 +Z 向前看，空白表示从 −Z 向后看。切后按装配位置复位，不能按排版朝向直接叠层。23 片立板通过水平承板定位。F01-I 覆盖各承脚、屏、灯、声、键组和侧框。MR 的两枚左臂基准在 ER1 下，ER2 沿 +Y 移 28。R 系列横梁基准朝轴板。
- SVG 与 DXF 的深色为奇偶填充边界。只保留路径，星核 H 的中央菱形保留木色。相邻同色像素共边已并集。键帽图案使用 [T57 独立参考](../round2.2.2/results/caps.svg)，无木件切雕图元。雕刻深度、切缝、设备映射未定，创作者签字确认前任何文件不得用于加工。

## 在 GitHub 检出版本上复核

从含 R3 的提交检出完整仓库。脚本通过相对路径复用 R1、R2、R2.1、R2.2、R2.2.2 和 Sol 模型。先按根目录 [MIT 与第三方边界](../../../docs/license.md) 核对项目归属。测试环境为 Linux aarch64、Python 3.10.12、g++ 11.4、OpenMP、Cairo、Droid Sans Fallback、DejaVu Sans、Noto Sans CJK。字体路径见 sheets61.py 和 round2/views.py。需系统软件包 libcairo2、fonts-droid-fallback、fonts-dejavu-core、fonts-noto-cjk 及 C++17 编译环境。Sol 锁定的 CadQuery 2.7 与 OCP 7.9 版本声明有冲突，沿用[原库的安装约定](../../models/README.md)。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --no-deps -r hardware/models/requirements.lock.txt
.venv/bin/python -m pip install -r hardware/assembly/round3/requirements.txt
source .venv/bin/activate
python tools/check_repo.py
cd hardware/assembly/round3
python verify.py
```

快速复查候选与分层用 `python verify.py --draw`。完整复核还会用 XCAF 读取 222 个一级子件，比较独立文件与总装、按安装平面逐边比对切口、检查 149 对 DXF、六张 SVG、两张 MASTER 大图和所有 PDF 的页幅、件号及状态，最后核对归档摘要。该命令不改交付。未用学校端 AutoCAD 实机验开，导入与图层映射待 T62 和创作者确认。

在独立空目录重新生成并登记新的摘要，保留仓内结果作对照。

```bash
export H1_OUT="$(mktemp -d)"
export H1_CACHE="$(mktemp -d)"
bash rebuild.sh
python verify.py
```

不设置 H1_OUT 时默认写回本轮 results，H1_CACHE 只缓存编译与渲染中间物。OCCT、DXF 与 PDF 可含时间、句柄和图元排序差异，跨构建核对几何与报告。sha256.json 仅校验该次交付。缺少任一输入、出现未解释碰撞、图元不合规、内标抽查外露或回读不一致均须回查，不能以重新登记摘要消除问题。

## 修改路径

1. [parameters.json](parameters.json) 分开记录名义值、试探范围和实测空值。另存参数副本后用 H1_PARAMS 指向绝对路径。调整板厚、胶层、搭舌、角片截形、孔配、假设轴孔、屏偏、按钮开口、端口留量或线道增量后重建全部结果。板厚与胶层直接改变叠高，脚本不会缩放薄板来维持外廓。偏离 40.5 时应重审侧饰和视图基准。
2. 切缝字段只用于配合扫描，候选轮廓补偿为零。按钮高度、外径、焊点、摇杆运动参数用于净空试算，不会改写 Sol 原始 STEP。来料几何变化先按 S09 修订模型库及其证据，再复核重建。改变 C14 位姿、名义总高、层数或幅面时同步审查排版、图册标注及分组，基线断言不应被跳过。
3. [core.py](core.py)、[assembly61.py](assembly61.py) 给出全部板件与三维安装关系。[corner_search.py](corner_search.py)、[audit61.py](audit61.py)、[fit.py](fit.py)、[harness.py](harness.py) 复核几何和边界。[art61.py](art61.py)、[drawings.py](drawings.py)、[step61.py](step61.py)、[sheets61.py](sheets61.py) 导出图纸。[views61.py](views61.py) 和 [sight.cpp](sight.cpp) 复用真实 CAD 网格。校验入口为 [verify.py](verify.py)。

4. [master61.py](master61.py) 和 [poster61.py](poster61.py)生成总图与双面大图。[construction61.py](construction61.py)读取施工 Markdown、BOM 与木件定义，[interfaces61.py](interfaces61.py)计算每个贴合垫两侧的支承面积。施工方案中的数字与当前配置绑定。更换参数或排版后必须核对工序卡与对应批注，过期的方案会触发校验。

所有图纸为创作者和项目组审查候选。实测、材料、胶、接口、电气与安全审核仍开放。**NOT FOR FABRICATION**。
