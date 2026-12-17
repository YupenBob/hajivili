"""从 R3 的安装位图、逐件轮廓及本版三张 DXF 构建离线图册。"""

import argparse
import base64
import json
from functools import lru_cache
from pathlib import Path

import ezdxf
from flip import FIDUCIALS
from guides import ART, ASM, CUT, HERE, R3, STATUS, H, W, placements, read, wood
from markings import REG

MANUAL = "r3.1.1-assembly-manual.html"
DOCS = HERE.parents[2] / "docs"


def photo(stem):
    data = (R3 / "preview" / (stem + ".jpg")).read_bytes()
    return f'<img alt="R3 装配 CAD · {stem}" src="data:image/jpeg;base64,{base64.b64encode(data).decode()}">'


def dxf_path(e):
    if e.dxftype() == "CIRCLE":
        x, y, _ = e.dxf.center
        r = e.dxf.radius
        return f"M{x - r} {-y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0Z"
    return "M" + " ".join(f"{x:.6f},{-y:.6f}" for x, y in e.get_points("xy")) + "Z"


def drawing(entities, bounds, color="#673b24", edge=None):
    x, y, w, h = bounds
    shapes = "".join(dxf_path(e) for e in entities)
    stroke = f'stroke="{edge}" stroke-width="{max(w, h) / 170}"' if edge else ""
    return (
        f'<svg viewBox="{x} {-y - h} {w} {h}" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="{shapes}" fill="{color}" {stroke} fill-rule="evenodd"/></svg>'
    )


@lru_cache(None)
def cut_view(k):
    return ezdxf.readfile(R3 / "machine" / (k + ".dxf")).modelspace()


def tray(parts):
    result = []
    for k, count, desc in parts:
        w, h = wood[k]["size"][:2]
        body = cut_view(k)
        gap = max(w, h) * 0.065
        icon = drawing(
            [e for e in body if e.dxf.layer in CUT],
            (-gap, -gap, w + 2 * gap, h + 2 * gap),
            "#efbb69",
            "#653b20",
        )
        result.append(f'<div class="tile">{icon}<b>{k} × {count}</b><small>{desc}</small></div>')
    return '<div class="cards">' + "".join(result) + "</div>"


def lookup(root, front, back):
    """按落盘句柄展示每一件的原轮廓及完整件号，含转移到承件的字形。"""
    options, cards = [], []
    entities = {
        (side, e.dxf.handle): e
        for side, items in [("FRONT", front), ("BACK", back)]
        for e in items
        if e.dxf.layer == ASM
    }
    marks = json.loads((root / "formal" / "registration.json").read_text(encoding="utf8"))["marks"]
    for k, b in wood.items():
        title = f"{k}　{b['name']}"
        options.append(f'<option value="{k}">{title}</option>')
        p = placements[k]
        w, h, t = b["size"]
        found = [(i, r) for i, r in enumerate(marks, 1) if r["text"] == k]
        found.sort(key=lambda item: item[1]["id"] != k)
        if not found:
            raise ValueError(k)
        tags = []
        for i, r in found:
            a, c, d, f = r["bounds_mm"]
            icon = drawing(
                [entities[r["side"], handle] for handle in r["handles"]],
                (a - 0.28, c - 0.28, d - a + 0.56, f - c + 0.56),
                "#174c59",
            )
            tags.append(
                f"<div>{icon}<span>{r['side']} · {r['id']}　#{i}<br>"
                f"字框中心 ({(a + d) / 2:.3f}, {(c + f) / 2:.3f})</span></div>"
            )
        ref = "本件有完整号" if found[0][1]["id"] == k else "完整件号在配合件上"
        cards.append(f"""<template id="card-{k}">
<div class="partgrid">{tray([(k, 1, "正读轮廓")])}
<div><b>{title}</b><p>{w:.3f} × {h:.3f} × {t:g} mm<br>基准面 {b["plane"]}　正读翻轴 {b["flip"] or "无"}</p>
FRONT 展开框左下<br>({p["x"]:.3f}, {H - p["y"] - p["h"]:.3f})</div></div>
<div class="bar">{ref}</div>
<div class="tags">{"".join(tags)}</div></template>""")
    return (
        '<select id="parts" aria-label="按件号查找">'
        + "".join(options)
        + "</select>"
        + "".join(cards)
    )


def build(root):
    def file(op):
        return list(ezdxf.readfile(root / "formal" / "machine" / f"R3.1.1-{op}.dxf").modelspace())

    front, back, cut = map(file, ["ENGRAVE-FRONT", "ENGRAVE-BACK", "CUT-FRONT"])
    pages = []

    def step(category, title, parts, graphic, caption, actions, check, rework):
        i = len(pages) + 1
        prompts = "".join(f"<li><b>{x}</b>{y}</li>" for x, y in actions)
        pages.append(f"""<article id="p{i:02}">
<header><strong>{i:02}</strong><div><small>HajiVILI-H1　/　R3.1.1　/　{category}</small>
<h1>{title}</h1></div><em>NOT FOR FABRICATION</em></header>
<div class="bar"><b>本页核对</b><span>{parts}</span></div>
<section><figure>{graphic}<figcaption>{caption}</figcaption></figure>
<div><ol>{prompts}</ol><div class="check"><label><input type="checkbox"> <b>检查</b>　{check}</label></div>
<div class="stop"><b>返查</b>　{rework}</div></div></section>
<footer><span>哈基维利　·　HajiVILI_official　·　Yulsoh &amp; Jutzly</span><span>无电审阅　/　mm　/　{i:02} — @@TOTAL@@</span></footer></article>""")

    step(
        "总览",
        "木壳掌机装配图册",
        "正面 F01　·　可拆背板 F02　·　四角层片　·　四边直板",
        photo("hero"),
        "R3 总装 CAD。图册沿用原硬件与外廓，背面最新署名见合盖页。图中为设计值，无实测结论。",
        [
            (
                "先分清左右",
                "面对屏幕，左上为 CA，沿顺时针到 CB、CC、CD。X 向右、Y 向下、Z 向背。翻到背侧看时左右互换。",
            ),
            (
                "分组核对",
                "角框与前板构成基架，前组和两轴由后侧入位，最后是共架、线束与背板。名义木壳 220 × 118 × 40.5。",
            ),
            (
                "审阅方法",
                "用方向键或目录换页，点「查件」核对轮廓与内标。勾选仅供当次阅读。全册可离线打印，图形随版面缩放，尺寸查 1:1 DXF。",
            ),
        ],
        "整机无电池。加工负责人负责工艺及现场安全，创作者负责审批。",
        "未取得实测、同材试验与签字。本版不得加工，勾选不代表验收。",
    )

    counts = read("construction.json")
    assert sum(counts["wood_families"].values()) == 136 and sum(counts["installed"].values()) == 16
    bom = [
        ("壳体", "F01、F02、S01–04", "6"),
        ("角片", "CA、CB、CC、CD 各 18", "72"),
        ("键托", "K1、K2 各 6 柱片、4 垫、1 托", "22"),
        ("双轴", "JL、JR 各 1 圈、1 暗片、2 条、2 梁、4 脚", "20"),
        ("屏及声光", "DR × 2、LR × 3、AR × 4", "9"),
        ("共架", "MR × 1、MF × 4、ER × 2", "7"),
        ("木件合计", "R3 parts.csv，每号一件", "136"),
        ("可拆连接", "M2 × 9 四枚、× 7 两枚、× 5 八枚", "14 对"),
        ("界面及通道", "垫 41 处，线道 21 段", "待核"),
    ]
    table = (
        "<table><tr><th>组别</th><th>明细</th><th>数量</th></tr>"
        + "".join("<tr>" + "".join("<td>" + v + "</td>" for v in row) + "</tr>" for row in bom)
        + "</table>"
    )
    step(
        "备料",
        "分盘与点件",
        "136 件木件　·　16 件装机电子件　·　14 钉与 14 母　·　41 处垫",
        table,
        "数量来自 R3 construction.json、assembly.json 与 BOM。总图和翻面图共用同一批件。图中不同大小的单件卡片各自缩放。",
        [
            (
                "电子件 BOM",
                "M01、M02、E01、D01、L01、A01 各 1，摇杆 2，按键 8。E01 另备 1，P01 装机 0。主控和底板合为 M 一个装配组。",
            ),
            (
                "工装盘",
                "木靠模、平垫板、隔离纸、分布配重、胶带、橡皮筋、分格盘、卡尺、直角尺及匹配驱动头。工装不进 BOM。",
            ),
            (
                "接合材料",
                "永久木接合候选为创作者认可的 PVA。可拆界面垫的绝缘、遮光与可替换性待核。",
            ),
        ],
        "四角独立分盘，逐号清点，螺母与同号螺钉成对。",
        "不明件隔离。按正式原图与零件索引回查，严禁混入其他版次的替代件。",
    )

    step(
        "总装关系",
        "从正板到背板",
        "F01 → 前组 → 角框与轴组 → ME 共架 → F02",
        photo("exploded"),
        "R3 总装 CAD 分组爆炸。图中间距为展示间距，实际装配顺序见后续步骤。",
        [
            (
                "先核无胶试排",
                "前板是整机基准。角框承担背钉载荷，直板端部贴在角片搭舌。暗圈留在前板。",
            ),
            (
                "把可拆组单列",
                "轴组、四臂键托、ME 共架和背板都要能从背侧检修。插头和线束需保留脱开空间。",
            ),
            (
                "图纸与实件分开记录",
                "2 mm 为板厚名义值。五点厚度、叠高、切缝、孔配和纸板样机结果待录入。",
            ),
        ],
        "屏、键、两轴及主控后抽方向均可辨识。",
        "若排线被夹或须先破坏木接合才能取件，停止合盖并重查组界。",
    )

    # 两面各自独立绘制。灰线只用于图册位置示意，不进入雕刻图。
    panels = []
    for face, items in [("BACK", back), ("FRONT", front)]:
        shapes = drawing(items, (0, 0, W, H), "#174c59")
        refs = "".join(dxf_path(e) for e in cut if e.dxf.layer == "CUT_OUTER")
        transform = f'transform="translate({W} 0) scale(-1 1)"' if face == "BACK" else ""
        overlay = f'<path d="{refs}" fill="none" stroke="#bea984" stroke-width=".45" {transform}/>'
        panels.append(
            f"<div><b>{face}</b>" + shapes.replace("</svg>", overlay + "</svg>") + "</div>"
        )
    step(
        "图纸交接",
        "先核反面，再核正面",
        "ENGRAVE-BACK · Fill　→　手动翻面　→　ENGRAVE-FRONT · Fill　→　CUT-FRONT · Line",
        '<div class="compare">' + "".join(panels) + "</div>",
        "来自本版 DXF。两视图独立，浅线仅为图册轮廓。整板 FRONT 上包含不同位置的 F01、F02 两个外饰。BACK 是六块外板的内侧。",
        [
            (
                "整板方向",
                "局部框 423 × 422，坐标从 DXF 左下起。反面已作 X′ = 423 − X，Y 不变。两面都保留同一边基准，不能重复镜像或按图元边界重新居中。",
            ),
            (
                "文件审查",
                "两雕刻文件均为闭合 Fill 边界。唯一贯通文件含 68 个内轮廓和 136 个外轮廓，Line 内孔先于外轮廓。机端顺序未实证。",
            ),
            (
                "屏窗内有两片角件",
                "CB07、CD07 位于 F01 窗内。窗口释放会影响两片支承，须由加工负责人验证保持方案。",
            ),
        ],
        "机端导入、内外顺序及套排支承都有记录才可复审。",
        "设备无自动双面对位。未解决翻面、移片或工艺映射，整板保持停切。",
    )

    fids = [e for e in front if e.dxf.layer == REG]
    views = []
    for i, (x, y) in enumerate(FIDUCIALS, 1):
        views.append(
            '<div class="tile">'
            + drawing(fids, (x - 3.4, y - 3.4, 6.8, 6.8), "#135d68")
            + f"<b>D{i} · {x:g}, {y:g}</b></div>"
        )
    step(
        "翻面停检",
        "六点配准记录",
        "四角 D1–D4　·　上下边中点 D5、D6　·　全部位于 8 mm 废边",
        '<div class="cards">' + "".join(views) + "</div>",
        "正读 DXF 的局部放大。十字中心为量取点，短角标指示边角，非对称点码区分站位。背面对应同一物理站。",
        [
            (
                "独立读数",
                "不透光木板不能透视另一面。工艺记录需有同一实物边角基准下的双面坐标、板号及测量不确定度。废边十字不代替翻面靠模。",
            ),
            (
                "比较三类偏差",
                "将 BACK 坐标映回正读。核对两面互差和各自到名义点的距离，最大值再加测量不确定度。",
            ),
            (
                "超差停切",
                "筛查上限暂取 R3 配准情景 0.10 mm，实际限值须创作者确认。超限、点码不符、缺项均停。",
            ),
        ],
        "flip-record.json 目前缺实测与批准值，状态 STOP。",
        "回查坐标原点、边角和板材变形。不能用移动单个零件的办法补偿整板误差。",
    )

    # 局部视窗仅放大 DXF 原向闭环，避免重新排字掩盖问题。
    def detail(k, side, view):
        p = placements[k]
        x = p["x"] if side == "FRONT" else p["inside_x"]
        y = H - p["y"] - p["h"]
        u, v, w, h = view
        selection = []
        for e in front if side == "FRONT" else back:
            if e.dxf.layer != ASM:
                continue
            points = e.get_points("xy")
            if any(x + u <= a <= x + u + w and y + v <= b <= y + v + h for a, b in points):
                selection.append(e)
        return drawing(selection, (x + u, y + v, w, h), "#174c59")

    icons = detail("CA01", "FRONT", (13.5, 25.8, 10.5, 6))
    strip = detail("S01", "BACK", (158.7, 16.22, 5.2, 6.08))
    pairs = detail("S03", "BACK", (56.7, 14.19, 5.2, 6.08))
    step(
        "内标图例",
        "先找件号和配对层",
        "CA01 局部　·　S01 与 S03 的 CA 端　·　图示均按各自读图面",
        '<div class="diagram">' + icons + '</div><div class="legend">' + strip + pairs + "</div>",
        "本轮机器文件的实际闭环。上图是角片局部，下方左列为目标件号，右列为相应直板层位。观察方向不同，数字行序随板面改变。",
        [
            (
                "读编号与箭头",
                "CA09 表示 A 角第 09 层。直箭头表示该角片读图面朝 F01，折返箭头朝 F02。实心小尖标指向螺轴或接合基准。",
            ),
            (
                "看胶线与配重位",
                "成对短框、短线界定永久接合带。加号是隔平木垫板的分压参考，不能直接压电子件。废边带点码的十字只管配准。",
            ),
            (
                "查相邻承板",
                "CA09–12、CB05、CB07–08 的完整号看 S01。CA14 的方向看 S03 第 14 行。窄立脚从承板找，字列中心对应足印。",
            ),
        ],
        "四角 01–18 各自连续。字形、细线与胶面结合强度均需同材复核。",
        "看不清或与零件索引不符就按托盘及设计图回查，不向外饰补号。",
    )

    step(
        "子装配 A",
        "四角各排十八层",
        "CA、CB、CC、CD　·　每角 18 片　·　4 枚背钉螺母",
        tray(
            [
                ("CA01", 13, "01–13 同截面"),
                ("CA14", 1, "加宽实底"),
                ("CA15", 1, "钉尾让位"),
                ("CA16", 1, "六角捕获"),
                ("CA17", 1, "圆孔"),
                ("CA18", 1, "靠背板"),
            ]
        ),
        "A 角的 R3 逐件 DXF 正读图。首格为前十三层的同截面代表。不同读图面有左右差异，不能照搬排版方向。",
        [
            (
                "01 → 14",
                "按内标和原图翻轴复位。01 在前，14 加宽。四只浅盘分别点清，先无胶试叠并核对弧边。",
            ),
            (
                "15 → 16",
                "核对钉尾让位和六角腔。在封闭前逐角核对 HBAN、HBBN、HBCN、HBDN 的止转与防窜。",
            ),
            (
                "17 → 18",
                "两片圆孔与背板孔同轴。PVA 仅限永久实贴区，避开母座与孔。配重经木垫板分散，胶的开放和固化时间待审。",
            ),
        ],
        "四角名义各高 36.472 mm，核对实测差值、翘曲和孔轴。",
        "母座松转、片序不清或出现错台，隔离该角复排。不能用背钉强拉。",
    )

    step(
        "子装配 B",
        "四边合框",
        "S01 顶　·　S02 底　·　S03 左　·　S04 右　·　四角组　·　F01",
        photo("bottom"),
        "R3 底侧 CAD。S02 的阶梯窗口与独立窗口给出端口方向。朝向以上一页正面坐标为准。",
        [
            (
                "先长边，后短边",
                "正视时 S01 连 A/B，S02 连 D/C，S03 连 A/D，S04 连 B/C。内搭舌接触直板内面，外框平齐。",
            ),
            (
                "前板定位",
                "F01 临时套准四角，F02 仅试盖。核对两条对角线和四角共面，检查每端 4.92 mm 名义搭长。",
            ),
            (
                "只压实贴带",
                "由加工负责人指导固定永久木接合。木靠模控制直角，胶带或橡皮筋限制侧移。端口、外缝、锁母和 F02 全面禁胶。",
            ),
        ],
        "S02 窗对准 M 接口，侧板编号朝内。",
        "溢胶、搭舌干涉或斜框立即停在干装检查。固化异常单独记录，不挤压屏窗纠偏。",
    )

    step(
        "子装配 C",
        "声光与屏幕承轨",
        "AR × 4　·　LR × 3　·　DR × 2　·　A01、L01、D01 各 1",
        tray(
            [
                ("AR11", 1, "另有 AR12"),
                ("AR21", 1, "另有 AR22"),
                ("LR1", 1, "灯轨一"),
                ("LR2", 1, "灯轨二"),
                ("LR3", 1, "灯轨三"),
                ("DR1", 1, "另有 DR2"),
            ]
        ),
        "各卡片为 R3 立板的独立展开轮廓。立板薄边不放字，承轨足印在 F01 内面。屏板先核对，待键托完成再入位。",
        [
            (
                "先核固定脚",
                "F01 内面识别 DR、LR、AR 和四只 MF 脚。木脚贴合线与可更换的电子件界面分开，垂直度先以靠模复核。",
            ),
            (
                "A01 → L01",
                "四个短承边让开蜂鸣器中部排针。三条灯轨落在灯座间，正读从左到右为红、黄、绿。",
            ),
            (
                "预留 D01",
                "屏边轨中心 X 为 61.5 和 158.5。三处基准共线，玻璃和排线禁压，四孔位置未核。",
            ),
        ],
        "声孔、灯轴和显示窗无遮挡，两个插头方向正确。",
        "板偏或承轨压到器件时，按实件重新核准 AA、排线和边带，暂停对应分组。",
    )

    step(
        "子装配 D",
        "先右键，再左键",
        "K2、K1 各 11 木件　·　共 8 键　·　HK2、HK1 各一对",
        tray(
            [
                ("K1P1", 3, "P1–P3 实片"),
                ("K1P4", 1, "P4 让位"),
                ("K1P5", 1, "P5 捕获"),
                ("K1P6", 1, "P6 通孔"),
                ("K1R", 1, "四臂托"),
                ("K1T1", 4, "T1–T4 分向"),
            ]
        ),
        "K1 的实际单件 DXF。数量按一组计，P1 与 T1 分别代表所列片组。四键整体旋向由 F01 脚位和中心钉决定。",
        [
            (
                "键柱 P1–P6",
                "每组 6 片。P1 靠前板，P5 核对螺母，P6 对准四臂托 R。中央孔与螺母保持清洁。",
            ),
            (
                "键垫 T1–T4",
                "按四臂末端方向核对每键。垫片与电子件之间为可释放界面，不把中钉、活动帽或焊点固封。",
            ),
            (
                "可拆连接",
                "HK2、HK1 各为名义 M2 × 7。中心钉需保留退出路径，按键没有已验证的定位槽。",
            ),
        ],
        "左右各四键均能独立回弹。右侧 X 黄、A 红、B 蓝、Y 绿。",
        "偏按带动整组或焊点顶托时，退回垫厚、柱高和抗转复核。",
    )

    step(
        "前组合并",
        "屏幕入位与前组检查",
        "A01 → L01 → K2 → K1 → D01　·　两片暗圈归基架",
        photo("front-group"),
        "R3 前组 CAD 内视，左右与正读方向相反。红色为模型中的屏板区域，预留脚位不能作为电气接线依据。",
        [
            (
                "屏板最后入位",
                "按可视区中心 (110, 59) 核对屏幕。名义窗 84.72 × 56.88。承轨只支承 PCB 允许受力边带。",
            ),
            (
                "核查暗圈",
                "JLC、JRC 与轴孔同心，留在 F01 内面。不要把两片固定暗圈当作随轴组移动的背暗片。",
            ),
            (
                "从外侧复查",
                "检查屏框、灯孔、声孔、八个键孔与两处轴孔。外表、窗口和板缝不得显露件号、胶线或箭头。",
            ),
        ],
        "名义玻璃前隙 0.40 mm。实物间隙、透光和内标遮蔽待核。",
        "玻璃受力、中心偏移或斜视露标均需退回图纸复核，不能以外部遮贴代替。",
    )

    step(
        "子装配 E",
        "右轴组与左轴组",
        "JR → JL　·　每组 10 木件含前板暗圈　·　每组 4 对 M2 × 5",
        tray(
            [
                ("JLC", 1, "固定暗圈"),
                ("JLM", 1, "背暗片"),
                ("JLB1", 2, "B1、B2 垫条"),
                ("JLR1", 1, "第一横梁"),
                ("JLR2", 1, "第二横梁"),
                ("JLF1", 4, "F1–F4 分向"),
            ]
        ),
        "左组实际 DXF。立脚有长短，左右件有方向差异。右组使用 JR 件号，不按左组图形直接复制。",
        [
            (
                "暗片与垫条",
                "M 的方窗及四边弧让位跟随轴组。按 B1、B2 区分垫条，确认插头侧让位，轴板下方界面可拆。",
            ),
            (
                "横梁与立脚",
                "R1、R2 对应两排孔，F1–F4 在 F01 的配对标识处落脚。每组四对通孔紧固为假设，禁止据图改动实物板。",
            ),
            (
                "整组行程",
                "回中后先右再左核对入位。无电核对下压、各斜向回中、裙边和暗片间隙，不得强迫通过。",
            ),
        ],
        "轴孔、板内走线、螺母受压区须逐件实测。",
        "擦圈、肩部受阻或垫条悬空时整组退出。先复核孔阵列和垫厚，再审图。",
    )

    step(
        "子装配 F",
        "主控共架与走线",
        "MR × 1　·　MF1–4 × 4　·　ER1–2 × 2　·　M01、M02、E01 各 1",
        photo("open"),
        "R3 开盖 CAD。青色和橙色为两组预留通道，不能当成实际电线、线长或引脚表。",
        [
            (
                "共架脚与支承",
                "MF1–4 归前板。MR 用六处 MP 垫托 M，ER1、ER2 抬高 E01。MP11、MP12 上的配对号指向对应架脚，不能把架脚放到垫上。",
            ),
            (
                "按坐标核对",
                "前视 ER1、ER2 足印中心为 (74,60)、(74,88)。两枚方向尖标从 (97,55)、(97,82) 指向它们。MG 界面可拆，禁压屏背。",
            ),
            (
                "归束",
                "Keys 与 Signals 分组，确认接口肩部、背板、插拔余线与天线净空。两束共 21 段模型预留。",
            ),
        ],
        "后抽路径无夹线。主控到背板名义 2.15 mm。",
        "背板压线、端口偏移或插头受力时，退出共架复核。禁止用压盖强行收纳。",
    )

    p = placements["F02"]
    left, low = p["x"], H - p["y"] - p["h"]
    panel = drawing([e for e in front if e.dxf.layer in ART], (left, low, 220, 118))
    step(
        "合盖",
        "可拆背板与外观",
        "F02 × 1　·　HBA、HBC、HBB、HBD　·　4 对 M2 × 9",
        '<div class="diagram">' + panel + "</div>",
        "从正式 ENGRAVE-FRONT 截取 F02 外饰矢量。星核 H 中心菱形留白。背板署名 Yulsoh &amp; Jutzly。孔位看设计图。",
        [
            (
                "无胶试盖",
                "确认四角共面，四孔与螺母对正。背板全面无胶，外侧只保留正式图案与品牌路径。",
            ),
            (
                "对角复核",
                "按 HBA → HBC → HBB → HBD 检查。角号按前视定义，背视时左右相反。扭矩和拆装寿命均未验证。",
            ),
            (
                "内标不可见",
                "六面正视和斜视都要核对。特别检查屏窗、轴孔、边缝、底侧阶梯窗与独立端口。",
            ),
        ],
        "核对头部遮线、晃动、板缝、螺母止转和外饰。",
        "空转、开裂、夹线或露标立即停止并隔离。不得以胶锁死可拆界面。",
    )

    step(
        "返工与记录",
        "逆序拆检，闭环复核",
        "背钉与 F02 → 公共线道 → ME → JL → JR → D01 → K1 → K2 → L01 → A01",
        photo("front"),
        "R3 正面 CAD。几何与图案基线保持不变。实物、教师或设备验证均未取得。",
        [
            (
                "按组后抽",
                "维修路径为无电审查顺序。先释放对应界面与中钉，局部插头随组移出，禁止原位硬撬。垫片更换与余线随动待验。",
            ),
            (
                "记录异常",
                "记录版号、件号、批次、基准、三次读数和照片。贴合失效回到对应子组，卡滞回到运动与孔配复核。",
            ),
            (
                "审批边界",
                "G2 来料、G2b 同材试验、G3 选案、G4 电气和 G5 无电样机均未关闭。G6 只审修订图。加工负责人承担现场安全，创作者负责签字。",
            ),
        ],
        "数据来自 R3 parts.csv、assembly.json、施工方案及本版 DXF。",
        "无实测、验收或审批记录时保持未放行。加工、焊接与热熔胶由加工负责人负责或指导。",
    )

    template = (HERE / "manual.html.in").read_text(encoding="utf8")
    template = template.replace("@@PARTS@@", lookup(root, front, back))
    return template.replace("@@PAGES@@", "\n".join(pages)).replace("@@TOTAL@@", str(len(pages)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--html", type=Path, default=DOCS / MANUAL)
    args = parser.parse_args()
    body = build(args.out)
    args.html.write_text(body, encoding="utf8")
    print(args.html, body.count("<article"), "pages", STATUS)
