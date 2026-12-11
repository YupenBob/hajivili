"""K 三针实体按钮（同一源实例化 8 个；颜色仅变体；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝按钮帽；
+X 沿 PCB 长边，3 针排针在 -X 短边侧向出线，胶粘安装（无固定孔）。

手稿：1.40 cm 总高（底部基准至帽顶）、1.5 mm PCB、1.13 cm 帽顶宽、0.53 cm 帽高、
0.68 cm 中段、1.19 cm 下部结构宽。1.19 不是帽底缘直径；0.10 薄缘单位待核。
行程与焊点凸出未测，用显式占位。
"""

from __future__ import annotations

import cadquery as cq

from common import (
    Component,
    Params,
    box,
    check_known,
    compound,
    cyl,
)

CID = "K"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")            # 19.9
    W = p.need("width")             # 13.3
    t = p.need("pcb")               # 1.5
    H = p.need("height")            # 14.0
    cap_d = p.need("cap_diameter")  # 11.3
    cap_h = p.need("cap_height")    # 5.3
    lower_w = p.need("lower_structure_width")  # 11.9
    travel = p.assume("A-K-01")
    solder = p.assume("A-K-02")
    body_cfg = p.assume_raw("A-K-03")
    off = p.assume_raw("A-K-04")
    conn = p.assume_raw("A-K-05")

    half_l, half_w = L / 2, W / 2
    body_h = body_cfg["height"]
    cx, cy = off["x"], off["y"]
    cap_bottom = H - cap_h

    # ---- Body：PCB / 开关本体 / 帽 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(box(cx - body_cfg["width"] / 2, cx + body_cfg["width"] / 2,
                    cy - body_cfg["width"] / 2, cy + body_cfg["width"] / 2,
                    t, t + body_h))
    cap = cq.Solid.makeCylinder(cap_d / 2, cap_h, cq.Vector(cx, cy, cap_bottom),
                                cq.Vector(0, 0, 1))
    cap = cq.Workplane(obj=cap).faces(">Z").edges().chamfer(0.5).val()
    body.append(cap)

    # ---- Connector：-X 短边 1×3 排针 ----
    connector = [box(-half_l, -half_l + 2.54, -3.81, 3.81, t, t + conn["housing_height"])]
    for i in range(conn["pins"]):
        py = -2.54 + i * 2.54
        connector.append(cyl(-half_l + 2.54, py, t + 1.25, 0.64, conn["length"] + 2.54, "-X"))

    # ---- Motion：帽下压 travel（线性），保守取静止+最大下压 ----
    cap_down = cap.translate(cq.Vector(0, 0, -travel))
    motion = [cap, cap_down]

    # ---- Cable：-X 出线后的直角占位（假设） ----
    cable = [
        box(-half_l - 14.0, -half_l, -3.81, 3.81, t, t + 4.0),
        box(-half_l - 14.0, -half_l - 10.0, -3.81, 3.81, -8.5, t + 4.0),
    ]

    # ---- Service ----
    service_normal: list = []
    service_maintenance = [
        # 排线插拔走廊（-X）
        box(-half_l - 24.0, -half_l - 14.0, -5.0, 5.0, 0.0, t + 5.0),
        # 模块拆卸走廊：假设从背面 -Z 退出（胶粘固定）
        box(-half_l, half_l, -half_w, half_w, -12.0, t),
    ]

    # ---- Mount：底面接触面 + 内缩胶粘区（无孔） ----
    mount = [
        box(-half_l, half_l, -half_w, half_w, -0.1, 0.0),
        box(-half_l + 2.0, half_l - 2.0, -half_w + 2.0, half_w - 2.0, -0.06, 0.0),
    ]

    body_bb = compound(body).BoundingBox()
    checks = [
        check_known("pcb_length", 19.9, L, source="components.json length"),
        check_known("pcb_width", 13.3, W, source="components.json width"),
        check_known("pcb_thickness", 1.5, t, source="components.json pcb"),
        check_known("total_height", H, body_bb.zmax - body_bb.zmin,
                    source="components.json height（手稿，基准待复核）"),
        check_known("cap_diameter", cap_d, cap.BoundingBox().xlen,
                    source="components.json cap_diameter（手稿顶宽）"),
        check_known("lower_structure_width", lower_w, body_cfg["width"],
                    source="components.json lower_structure_width"),
        check_known("solder_protrusion_assumed", solder, solder, tol=0.0, source="A-K-02"),
    ]

    pitch = 25.0
    placements = [
        {"id": f"K-EX-{i + 1:02d}", "translation_mm": [round((i - 3.5) * pitch, 2), 0.0, 0.0],
         "rotation_z_deg": 0.0, "color_variant": "black" if i < 4 else "color_placeholder"}
        for i in range(8)
    ]

    return Component(
        id="K",
        name="三针实体按钮",
        slug="tactile_button_module",
        qty=8,
        local_frame={
            "origin": "PCB 几何外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "PCB 长边方向（帽在 +Z，针在 -X 短边）",
                "+Y": "PCB 宽度方向",
                "+Z": "朝按钮帽",
            },
            "notes": "三针统一同一方向横向排针；同组四键排针同向（需求），但整机朝向由 Astra 决定。",
        },
        body=body,
        connector=connector,
        cable=cable,
        motion=motion,
        service_normal=service_normal,
        service_maintenance=service_maintenance,
        mount=mount,
        motion_parameters={
            "travel_mm": {"value": travel, "range": [0.6, 1.5],
                          "assumption": "A-K-01", "status": "placeholder_not_measured"},
            "motion_type": "linear along -Z (cap press)",
            "envelope_method": "帽静止位置与最大下压位置实体并集",
            "precision_claim": "none",
        },
        mounting_interfaces=[
            {
                "id": "K-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
            },
            {
                "id": "K-MI-02",
                "type": "adhesive_zone",
                "plane": "z=0",
                "inset_mm": 2.0,
                "size_mm": [round(L - 4.0, 3), round(W - 4.0, 3)],
                "note": "模块无固定孔，按胶粘安装（方案由老师指导）；胶粘区为占位",
            },
        ],
        connector_frames=[
            {
                "id": "K-CF-01",
                "type": "male_pin_header",
                "pins": conn["pins"],
                "pitch_mm": conn["pitch"],
                "axis": "-X",
                "position_mm": [round(-half_l, 3), 0.0, round(t + 1.25, 3)],
                "pin_tip_x_mm": round(-half_l - conn["length"], 3),
                "note": "VCC/OUT/GND 顺序按手稿俯视；实际接插件方向按视角对应",
            }
        ],
        assumption_ids=["A-K-01", "A-K-02", "A-K-03", "A-K-04", "A-K-05", "A-GLOBAL-01"],
        source_paths=[
            "hardware/components.json",
            "14_放大/14-01_尺寸图-按键-LED-电池盒.jpg",
            "04_蓝色按键模块/04-01_按键模块-斜侧.jpg",
            "04_蓝色按键模块/04-02_按键模块-正面.jpg",
            "04_蓝色按键模块/04-03_按键模块-近景.jpg",
            "04_蓝色按键模块/04-04_按键模块-背面.jpg",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W, 4), round(t, 4)],
            "note": "均来自 components.json（hand_sketch）",
        },
        instance_placements=placements,
        instances_note=(
            "同一源实例化 8 个的示例：25 mm 间距仅为验证变换/互不重叠，不是按键簇排布；"
            "颜色只是变体标记，不改变几何。R03 的按键簇宽度问题由 Astra 处理。"
        ),
        notes=(
            "1.19 是下部结构宽度，不是帽底缘直径；0.10 薄缘单位未定。"
            "行程/焊点凸出未测，Motion 与最低点为显式占位。胶粘固定，不建孔。"
        ),
        na_reasons={
            "Service/normal": "正常运行无插拔/访问需求；按压运动由 Motion 表达",
        },
    )
