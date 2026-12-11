"""K 三针实体按钮（同一源实例化 8 个；颜色仅变体；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝按钮帽；
+X 沿 PCB 长边，3 针排针在 +X 短边侧向出线，胶粘安装（无固定孔）。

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
    reference_face,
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
    lower_w = p.need("lower_structure_width")
    stem_w = p.need("stem_width")
    travel = p.assume("A-K-01")
    solder = p.assume("A-K-02")
    body_cfg = p.assume_raw("A-K-03")
    off = p.assume_raw("A-K-04")
    conn = p.assume_raw("A-K-05")
    detail = p.assume_raw("A-K-06")
    generic = p.assume_raw("A-GLOBAL-01")
    travel_range = p.assumption_range("A-K-01")

    half_l, half_w = L / 2, W / 2
    body_h = body_cfg["height"]
    cx, cy = off["x"], off["y"]
    cap_bottom = H - cap_h

    pcb = box(-half_l, half_l, -half_w, half_w, 0.0, t)
    switch = box(cx - lower_w/2, cx + lower_w/2, cy - lower_w/2, cy + lower_w/2, t, t + body_h)
    stem_bottom = t + body_h - body_cfg["stem_insertion"]
    stem = cyl(cx, cy, stem_bottom, stem_w, cap_bottom - stem_bottom)
    cap = cyl(cx, cy, cap_bottom, cap_d, cap_h)
    cap = cq.Workplane(obj=cap).faces(">Z").edges().chamfer(body_cfg["chamfer"]).val()
    solder_solids = [cyl(x, y, -solder, detail["solder_diameter"], solder)
                     for x, y in detail["solder_xy"]]
    body = [pcb, switch, stem, cap, *solder_solids]

    pitch = conn["pitch"]
    row_half = conn["pins"] * pitch / 2
    pin_z = t + conn["housing_height"] / 2
    tip = half_l + conn["length"]
    connector = [box(half_l-pitch, half_l, -row_half, row_half, t, t+conn["housing_height"])]
    for i in range(conn["pins"]):
        y = (i-(conn["pins"]-1)/2)*pitch
        connector.append(cyl(half_l-pitch, y, pin_z, generic["pin_diameter"], tip-half_l+pitch, "X"))

    # 圆柱外包覆盖帽和杆从静止到最大下压的整段行程。
    stroke = travel_range[1]
    motion = [cyl(cx, cy, cap_bottom - stroke, cap_d, cap_h + stroke),
              cyl(cx, cy, stem_bottom - stroke, stem_w, cap_bottom - stem_bottom + stroke)]
    end = half_l + detail["plug_reach"]
    z_top = t + generic["cable_height"]
    cable = [box(half_l, end, -row_half, row_half, t, z_top),
             box(end-detail["bend_width"], end, -row_half, row_half, t-detail["bend_depth"], z_top)]
    service_normal = []
    service_maintenance = [
        box(end, end+detail["plug_pull"], -detail["plug_width"]/2, detail["plug_width"]/2, 0, t+detail["plug_height"]),
        box(-half_l, half_l, -half_w, half_w, -detail["removal"], t),
    ]

    # 参考面保持 z=0；胶区从内缩矩形中扣除焊点在 PCB 底面的投影。
    inset = detail["adhesive_inset"]
    layer = p.assume("A-GLOBAL-02")
    adhesive = box(-half_l+inset, half_l-inset, -half_w+inset, half_w-inset, -layer, 0)
    adhesive = adhesive.cut(*solder_solids)
    mount = [reference_face(p, L, W), *adhesive.Solids()]
    body_bb = compound(body).BoundingBox()
    checks = [
        check_known("pcb_length", 19.9, L, source="components.json length"),
        check_known("pcb_width", 13.3, W, source="components.json width"),
        check_known("pcb_thickness", 1.5, t, source="components.json pcb"),
        check_known("total_height", H, body_bb.zmax,
                    source="components.json height（手稿，基准待复核）"),
        check_known("cap_diameter", cap_d, cap.BoundingBox().xlen,
                    source="components.json cap_diameter（手稿顶宽）"),
        check_known("lower_structure_width", lower_w, switch.BoundingBox().ylen,
                    source="components.json lower_structure_width"),
        check_known("solder_protrusion_assumed", solder, -body_bb.zmin, source="A-K-02"),
    ]

    pitch = detail["example_pitch"]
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
                "+X": "PCB 长边方向（帽在 +Z，针在 +X 短边）",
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
            "travel_mm": {"value": travel, "range": travel_range,
                          "assumption": "A-K-01", "status": "placeholder_not_measured"},
            "motion_type": "linear along -Z (cap press)",
            "envelope_method": "帽及杆的连续行程外包圆柱（取假设行程上限）",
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
                "inset_mm": inset,
                "size_mm": [L - 2*inset, W - 2*inset],
                "note": "已扣除焊点示意投影；胶区和支承仍需实物核对",
            },
        ],
        connector_frames=[
            {
                "id": "K-CF-01",
                "type": "male_pin_header",
                "pins": conn["pins"],
                "pitch_mm": conn["pitch"],
                "axis": "+X",
                "position_mm": [half_l, 0, pin_z],
                "pin_tip_x_mm": tip,
                "note": "VCC/OUT/GND 顺序按手稿俯视；实际接插件方向按视角对应",
            }
        ],
        assumption_ids=sorted(p.used_assumptions),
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
            "同一源实例化 8 个的示例：30 mm 间距仅为验证变换/互不重叠，不是按键簇排布；"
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
