# HajiVILI-H1　R3.1.1 正式审图包

**NOT FOR FABRICATION · STOP**　创作者为 Yulsoh & Jutzly，团队为哈基维利（HajiVILI_official）。本包供离线审查。加工负责人负责工艺与现场安全，创作者负责确认和签字。没有实测、机端导入、试切或放行结论。

打开包内 `r3.1.1-assembly-manual.html`。全册 15 页，支持离线翻页、查件和 A4 横向打印。选「查件」可按 136 个木件号查 CAD 轮廓、展开位置及每处完整字形。第 4–6 页说明翻面和标记，第 7–14 页分组装配，第 15 页拆检返查。打印图随版面缩放。仓库内的手册在 `docs/`，本目录中的正式文件在 `results/formal/`。

## 三张机器候选图

整板顺序为 **ENGRAVE-BACK（Fill）→ 手动翻面 → ENGRAVE-FRONT（Fill）→ 翻面误差停检 → CUT-FRONT（Line，先内后外）**。设备无自动双面配准。此顺序是审图要求，DXF 本身无法锁定设备的任务顺序或模式。

| 包内 machine/ 文件 | 模型空间实际计数 | 复核要点 |
|---|---|---|
| R3.1.1-ENGRAVE-BACK.dxf | ENGRAVE_ASSEMBLY 1045，ENGRAVE_REGISTER 21 | 六块外板内侧和废边，共 1066 环 |
| R3.1.1-ENGRAVE-FRONT.dxf | ENGRAVE_ART 157，ENGRAVE_LOGO 227，ENGRAVE_ASSEMBLY 1101，ENGRAVE_REGISTER 21 | 两块面板与各边板外饰、内部件内标和废边，共 1506 环 |
| R3.1.1-CUT-FRONT.dxf | CUT_INNER 68，CUT_OUTER 136 | 唯一贯通图，56 圆和 12 闭环内孔槽在先，136 闭环外廓在后 |

- 三图均为 AC1024，1:1 mm。DXF 左下为局部 (0,0)，框 423 × 422 mm，取 R3 master.json。8 mm 废边和 5 mm 排版间隙为名义值。机器图只以 999 注释注明审图状态，空的 0 和 Defpoints 不承载图元。不得按图元包围盒分别居中或缩放。
- `layers.csv` 记录五张图的图层、模式、ACI、线型和计数。雕刻用闭合 LWPOLYLINE 表达 Fill 边界，嵌套轮廓按奇偶留白。切层只含闭合外廓及孔槽。机器文件无 HATCH、SOLID、光栅、文字实体、尺寸或 REF。工艺不能从颜色推断。
- `design/` 下 FRONT 与 BACK 分别对应 R3 MASTER 与 MASTER-I。仅设计图保留 REF_DIM、REF_PART_NO、REF_NOTES 及原参考图框。禁止将设计图或兼容副本叠加到机器图。正式包内没有反面切割图、逐件副本或 DWG。
- **FRONT/BACK 指整板读图面**。背板 F02 与前板 F01 的外饰都位于 FRONT 的不同排版位置。F02 原署名 30 个闭环替换为 Yulsoh & Jutzly 的 48 个闭环，保留 T47 字库的一列字距、0.43 mm 像素和原七行字面中心 (110, 76.8)，坐标自 F02 正读左上向右、向下。缺字 J、z、y 按同库补齐，y 下伸两行。其余 336 条外饰逐顶点对照 R3，含 HajiVILI-H1、HajiVILI_official、星核 H 和原网址。

## 六站翻面停检

两面独立，BACK 已按 X′ = 423 − X、Y′ = Y 镜像。四角 D1–D4 与上下边中点 D5、D6 均为废边内的十字、角标和识别点码。每面 21 环。基准到最近切线的模型距离为 2.781596 mm。十字中心是对应点，角标指向边角。整板不透明，配准须有同一实物边角基准下两面的独立记录。基准图形不能代替翻面靠模。

`flip-record.json` 给出各面名义坐标。实测与批准限值为空。板号、复核人、六站点码、双面坐标、测量不确定度和创作者批准限值缺一即停。实际记录另存副本，保留归档空表。标准库脚本 `python3 flip.py flip-record.json` 仅离线读记录，当前应返回 STOP 和退出码 2。

每站将背面映回正面，取两面互差与两面各自对名义点的三个欧氏距离。六站全部距离的最大值加测量不确定度作为判据，不做拟合抵消。超过批准限值、批准限值高于 0.10 mm、名义点或点码不符均停。0.10 mm 仅取 R3 parameters.json 的首个非零配准情景作筛查上限，未实测或批准。合格记录也只返回 REVIEW_ONLY，绝不连接或解锁设备。

## 读懂内部安装标记

`part-index.csv` 按 R3 parts.csv 逐件核对数量和组别，列出本次局部总排版的 FRONT 展开框左下坐标。翻轴 u、v 是单件正读与装配坐标间的关系，整板翻面另算。标记序号从 1 起，对应 `registration.json` 的 marks 数组。每组包含承件 id、法向、接合对象及间隙 mate、目标 refers、承件所在装配平面坐标 center_mm、所在面 DXF 字框 bounds_mm 和实体句柄。尖标的 center_mm 为尖端。

| 内部符号 | 在装配中核对 |
|---|---|
| 角号与层号 | CA、CB、CC、CD 从正视左上顺时针，各 01–18。01 靠 F01，18 靠 F02。S01/S02 两端的 72 个完整编号逐行对应搭舌中面。S03/S04 的 02–17 行另标层数，首尾行标直板号。 |
| 件号和配对号 | 104 件本件有完整号，32 件在承件查号。CA09–12、CB05、CB07–08 查 S01，S01/S02 查 F01 或左右直板。其余 23 件窄脚和支承查前板或共架。ER1/ER2 由 MR 垫区尖标指向实际足印，见图册第 13 页。 |
| 方向与基准 | 直箭头表示角片读图面朝 F01，折返箭头朝 F02。CA14 方向在 S03 第 14 行。三角尖端指示轴或接合基准，窄脚以字列定位。 |
| 胶线与分压 | 短框和短线界定局部永久木接合带，加号标出分压参考位。避开电子件、可拆组与锁母座。F02 全面无胶。配方、结合强度、夹压力与时间待实测。 |

## 核验证据及未关闭事项

- `validation.json` 来自落盘回读。基线采用 astra/r3 的 bed1e8e 结果，核验过 567 个源文件摘要。五图与原切廓、设计 REF、字形、双面坐标及接合目标交叉比对。切雕混层、机器 REF、重复线、切层填充和开口路径均为零。内标距离切线最小 FRONT 0.325 mm、BACK 0.350 mm。几何值不含切缝和加工误差。
- 从总装 STEP 读取 530 个遮挡实体。836 组完整实面均在对应承件和配合面的投影内，至两侧面边界最小 0.325 mm。每组采用八向极值与一个内点，核对 31 个开孔的 6944 个目标点，再核对 S02 端口 15120 个斜视目标点。正确面两轮可见命中均为零，反向对照有 11297 次命中。胶隙视作空气，垫视作不透明，线束、通道和摇杆活动部不作遮挡。有限采样无法排除实物板缝、透光、装配偏差及其余视角，须实物六面和斜视复核。
- `trial-record.json` 列出同材复核矩阵与空白记录。内标字高 1.075–1.600 mm，最小字列宽约 0.187 mm，取自本次 10 档实际矢量外接框。可读性和断笔待核。2 mm 是名义板厚。五点厚度、切缝、胶合、夹持、机端映射、配准与全部工艺参数均待记录。CB07、CD07 套在 F01 窗内，窗口释放后的支承和移片风险未解决，保持停切。
- `SHA256SUMS` 覆盖包内除清单自身外的文件。解压后可用 `sha256sum -c SHA256SUMS` 核对。HTML 插图来自本项目 R3 装配 CAD、逐件 DXF 及本轮实际图元。许可见 LICENSE。无第三方商业素材。

## 在完整仓库中复算

使用 Python 3.10、requirements.txt 所列依赖、支持 OpenMP 的 g++ 和 Playwright Chromium。由仓库根目录执行下列离线检查。默认命令不会覆盖归档。

```sh
pkg=hardware/assembly/round3.1.1
python3 "$pkg/test_formal.py" -v
python3 "$pkg/verify.py"
python3 "$pkg/check_manual.py"
python3 "$pkg/pack.py" --check --aliases
```

在独立目录重建。导出脚本先生成正式图，再将两张雕刻图原样复制为旧索引别名。单件审图可另用 `export.py --part F02 --out build/r311-part`。配合件代标的零件需同时查阅承件。

```sh
pkg=hardware/assembly/round3.1.1
out=build/r311-check
python3 "$pkg/export.py" --out "$out"
python3 "$pkg/verify.py" --record --out "$out"
python3 "$pkg/manual.py" --out "$out" --html "$out/manual.html"
python3 "$pkg/check_manual.py" --html "$out/manual.html"
python3 "$pkg/pack.py" --out "$out" --html "$out/manual.html"
cmp "$pkg/results/R3.1.1-FORMAL.zip" "$out/R3.1.1-FORMAL.zip"
```
