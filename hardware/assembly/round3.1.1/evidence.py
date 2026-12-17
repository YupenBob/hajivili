"""生成可从 DXF 反查的零件索引、图层表及空白同材复核记录。"""

import csv
import io
import json
import math
from collections import defaultdict

from guides import R3, STATUS, H, placements, read, wood


def csv_data(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return "\ufeff" + out.getvalue()


def part_index(marks):
    labels = defaultdict(list)
    for i, r in enumerate(marks, 1):
        if r["text"] in wood:
            labels[r["text"]].append((i, r))
    parts = list(csv.DictReader((R3 / "parts.csv").read_text(encoding="utf-8-sig").splitlines()))
    assert len(parts) == len(wood) == 136 and {r["件号"] for r in parts} == set(labels) == set(wood)
    rows = [
        [
            "件号",
            "名称",
            "组",
            "数量",
            "展开宽 mm",
            "展开高 mm",
            "厚 mm",
            "平面",
            "正读翻轴",
            "FRONT 左下 X mm",
            "FRONT 左下 Y mm",
            "完整件号所在面·承件·标记序号",
            "本件有完整号",
            "状态",
        ]
    ]
    for data in parts:
        k = data["件号"]
        p, b = placements[k], wood[k]
        assert (
            int(data["数量"]) == p["qty"] == 1
            and data["名称"] == b["name"]
            and data["组"] == b["group"]
        )
        assert b["flip"] == p["flip"] and b["plane"] == data["基准平面"]
        ref = " / ".join(f"{r['side']}·{r['id']}·{i}" for i, r in labels[k])
        direct = any(r["id"] == k for _, r in labels[k])
        rows.append(
            [
                k,
                b["name"],
                b["group"],
                1,
                *(round(a, 6) for a in b["size"]),
                b["plane"],
                b["flip"],
                round(p["x"], 6),
                round(H - p["y"] - p["h"], 6),
                ref,
                "是" if direct else "查承件",
                STATUS,
            ]
        )
    return csv_data(rows)


def layer_table(report, colors):
    definitions = {k: v["use"] for k, v in read("nest.json")["layers"].items()}
    definitions.update(ENGRAVE_ASSEMBLY="内部接合区完整矢量内标", ENGRAVE_REGISTER="仅废框六站配准")
    rows = [["文件", "图层", "模型空间计数", "ACI", "线型", "审图顺序", "模式", "用途", "状态"]]
    for op, stats in report["files"].items():
        for layer, n in stats["layers"].items():
            order, mode = {
                "ENGRAVE-BACK": ("1", "Fill"),
                "ENGRAVE-FRONT": ("2 翻面后", "Fill"),
                "CUT-FRONT": ("3 内孔" if layer == "CUT_INNER" else "4 外廓", "Line"),
            }.get(op, ("仅设计", "不加工"))
            rows.append(
                [
                    f"R3.1.1-{op}.dxf",
                    layer,
                    n,
                    colors[layer],
                    "CONTINUOUS",
                    order,
                    mode,
                    definitions[layer],
                    STATUS,
                ]
            )
    return csv_data(rows)


def trial(marks):
    # 由读回文字实面求最小外接矩形，旋转/窄排字均按实际轮廓统计。
    sizes = defaultdict(list)
    for i, row in enumerate(marks, 1):
        s = row["text"]
        if not s:
            continue
        corners = row["plane_ink"].minimum_rotated_rectangle.exterior.coords
        height, width = sorted(math.dist(corners[j], corners[j + 1]) for j in (0, 1))
        columns = 4 * len(s) + 2 * s.count("M") - 1
        sizes[round(width / columns, 6), round(height, 6)].append((i, s))
    return {
        "status": STATUS,
        "revision": "R3.1.1",
        "unit": "mm",
        "decision": "STOP",
        "stock_id": None,
        "source": "设计值取 R3 parts.csv 与本轮读回的矢量实面。每批另存副本，处理与实测记录由加工负责人提供，创作者复核。",
        "thickness_nominal_mm": 2,
        "thickness_mm": [None] * 5,
        "kerf_mm": None,
        "process_records": {
            op: {"power": None, "speed": None, "focus": None, "passes": None, "depth_mm": None}
            for op in ("BACK Fill", "FRONT Fill", "FRONT Line")
        },
        "internal_text": [
            {
                "column_mm": x,
                "height_mm": h,
                "count": len(examples),
                "mark_index": examples[0][0],
                "text": examples[0][1],
                "legible": None,
                "stroke_loss_mm": None,
            }
            for (x, h), examples in sorted(sizes.items())
        ],
        "checks": [
            {
                "item": name,
                "criterion": goal,
                "observation": None,
                "evidence": None,
                "accepted": None,
            }
            for name, goal in [
                ("材料与尺寸", "记录五点厚度、已知尺寸试样及切缝、平整度和碳化情况"),
                ("孔槽及叠层", "记录孔轴、窗口、卡合、十八层叠高和四角差值"),
                ("装配小字", "逐档记录字腔、缺笔、相邻层连字和不同木纹方向的辨读结果"),
                ("方向与胶区", "直箭头与折返可区分，尖点、短框、细线与配重十字可辨"),
                ("外饰", "0.43 mm 署名像素、下伸部、星核 H 中心留白完整，图形无异常热变形"),
                ("翻面", "配准与不确定度另见 flip-record.json，缺项或超差停切"),
                ("文件导入", "实体、原点、比例、奇偶留白、图层和任务次序一致，不重复或跨面"),
                ("窗口套排", "CB07 和 CD07 在 F01 窗内，须确认保持条件和窗口释放影响"),
                ("接合与维修", "记录胶合强度及夹压损伤，F02 可拆，垫与端口无干涉"),
                ("外观", "整机六面和端口斜视不露内标，复核遮光、板缝及装配偏差"),
            ]
        ],
        "process_owner": None,
        "creator_review": None,
        "release": None,
    }


def records(report, marks, colors):
    return {
        "part-index.csv": part_index(marks),
        "layers.csv": layer_table(report, colors),
        "trial-record.json": json.dumps(trial(marks), ensure_ascii=False, indent=2, allow_nan=False)
        + "\n",
    }
