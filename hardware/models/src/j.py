"""J PS2 双轴摇杆（同一源实例化 2 个；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝摇杆面；
+X 沿 PCB 长边指向 5 针排针所在的短边。

手稿侧视是旋转 90° 绘制：dims.height=29.5 为自 PCB 外缘起量的轴向总高（疑含 0.9 板厚），
dims.skirt_diameter=25.8 为裙边径向尺寸。帽径/裙边顶径/轴向分段均为显示假设。
运动包络取连续倾转和下压的圆柱上界。
"""

from __future__ import annotations

import cadquery as cq

from common import (
    Component,
    Params,
    box,
    check_known,
    cyl,
    deflection_envelope,
    reference_face,
)

CID = "J"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")            # 33.4
    W = p.need("width")             # 26.8
    t = p.need("pcb")               # 0.9
    H = p.need("height")            # 29.5 手稿轴向总高
    skirt_d = p.need("skirt_diameter")  # 25.8 手稿裙边径向
    pot = p.assume_raw("A-J-02")
    skirt_top_z = p.assume("A-J-03")
    skirt_top_d = p.assume("A-J-04")
    cap_d = p.assume("A-J-05")
    cap_thick = p.assume("A-J-06")
    shaft_d = p.assume("A-J-07")
    deflection = p.assume("A-J-08")
    press = p.assume("A-J-09")
    detail = p.assume_raw("A-J-11")
    generic = p.assume_raw("A-GLOBAL-01")
    angle_range = p.assumption_range("A-J-08")
    travel_range = p.assumption_range("A-J-09")

    half_l, half_w = L / 2, W / 2
    pot_top = pot["axial_top"]          # 13.0
    cap_bottom = H - cap_thick          # 25.0
    pivot_z = pot_top                   # 运动枢轴 = 裙边底面（假设）
    cx, cy = detail["axis_xy"]

    # ---- Body：PCB / 电位器本体 / 裙边 / 杆 / 帽 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(box(cx-pot["width"]/2, cx+pot["width"]/2, cy-pot["width"]/2, cy+pot["width"]/2, t, pot_top))
    body.append(
        cq.Solid.makeCone(skirt_d / 2, skirt_top_d / 2, skirt_top_z - pot_top,
                          cq.Vector(cx, cy, pot_top), cq.Vector(0, 0, 1))
    )
    body.append(cyl(cx, cy, skirt_top_z, shaft_d, cap_bottom - skirt_top_z, "Z"))
    cap = cq.Solid.makeCylinder(cap_d / 2, cap_thick, cq.Vector(cx, cy, cap_bottom),
                                cq.Vector(0, 0, 1))
    cap = cq.Workplane(obj=cap).faces(">Z").edges().chamfer(detail["cap_chamfer"]).val()
    body.append(cap)

    # 排针沿 +X 离开横跨板宽 26.8 mm 的短边。
    pins = len(p.data["pins"])
    pitch = detail["pin_pitch"]
    shell_h = generic["housing_height"]
    header_half = pins * pitch / 2
    tip = half_l + detail["exposed_pin"]
    connector = [box(half_l-pitch, half_l, -header_half, header_half, t, t+shell_h)]
    for i in range(pins):
        y = (i - (pins-1)/2) * pitch
        connector.append(cyl(half_l-pitch, y, t+shell_h/2, generic["pin_diameter"], tip-half_l+pitch, "X"))

    sections = [(skirt_d / 2, pot_top, skirt_top_z),
                (shaft_d / 2, skirt_top_z, cap_bottom),
                (cap_d / 2, cap_bottom, H)]
    motion = [deflection_envelope(radius, low, high, pivot_z, angle_range[1], travel_range[1])
              .translate(cq.Vector(cx, cy, 0)) for radius, low, high in sections]

    y = detail["plug_width"]/2
    z = detail["plug_bottom"]
    cable_end = half_l + detail["cable_reach"]
    cable = [
        box(tip, cable_end, -y, y, z, z+detail["plug_height"]),
        box(cable_end-detail["bend_wall"], cable_end, -y, y, z-detail["bend_depth"], z+detail["plug_height"]),
    ]
    service_normal = []
    service_maintenance = [
        box(cable_end, cable_end+detail["plug_pull"], -y, y, z, z+detail["plug_height"]),
        box(-half_l, half_l, -half_w, half_w, -detail["removal"], 0),
    ]
    mount = [reference_face(p, L, W)]

    # ---- 尺寸检查 ----
    skirt_bb = body[2].BoundingBox()
    cap_bb = body[4].BoundingBox()
    body_bb = cq.Compound.makeCompound(body).BoundingBox()
    checks = [
        check_known("pcb_length", 33.4, L, source="components.json length"),
        check_known("pcb_width", 26.8, W, source="components.json width"),
        check_known("pcb_thickness", 0.9, t, source="components.json pcb"),
        check_known("total_height", H, body_bb.zmax - body_bb.zmin, source="components.json height（手稿）"),
        check_known("skirt_diameter", skirt_d, skirt_bb.xlen, source="components.json skirt_diameter"),
        check_known("cap_diameter_assumed", cap_d, cap_bb.xlen, source="A-J-05（候选 14.8，非实测）"),
        check_known("pot_top_assumed", pot_top, pot["axial_top"], tol=0.001, source="A-J-02"),
    ]

    placements = [
        {"id": "J-EX-01", "translation_mm": [-40.0, 0.0, 0.0], "rotation_z_deg": 0.0},
        {"id": "J-EX-02", "translation_mm": [40.0, 0.0, 0.0], "rotation_z_deg": 180.0},
    ]

    return Component(
        id="J",
        name="PS2 双轴摇杆",
        slug="ps2_joystick",
        qty=2,
        local_frame={
            "origin": "PCB 几何外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "PCB 长边方向，指向 5 针排针所在的短边",
                "+Y": "PCB 宽度方向",
                "+Z": "朝摇杆面（帽/裙边）",
            },
            "notes": "帽、杆和裙边同轴；旋转中心与连续扫掠见 motion_parameters。",
        },
        body=body,
        connector=connector,
        cable=cable,
        motion=motion,
        service_normal=service_normal,
        service_maintenance=service_maintenance,
        mount=mount,
        motion_parameters={
            "deflection_deg": {"value": deflection, "range": angle_range,
                               "assumption": "A-J-08", "status": "placeholder_not_measured"},
            "press_travel_mm": {"value": press, "range": travel_range,
                                "assumption": "A-J-09", "status": "placeholder_not_measured"},
            "pivot_local_mm": [cx, cy, round(pivot_z, 3)],
            "pivot_basis": "假设：裙边底面/电位器顶面",
            "envelope_method": "裙边、杆、帽分别取完整角度范围的圆柱上界；覆盖任意方位及竖向下压上限",
            "precision_claim": "none",
        },
        mounting_interfaces=[
            {
                "id": "J-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
            },
            {"id": "J-MI-02", "type": "mounting_holes", "positions_mm": None, "status": "unknown"},
        ],
        connector_frames=[
            {"id": "J-CF-01", "type": "male_pin_header", "pins": pins, "pitch_mm": pitch,
             "axis": "+X", "position_mm": [half_l, 0, t + shell_h/2], "pin_tip_x_mm": tip}
        ],
        assumption_ids=sorted(p.used_assumptions | {"A-J-01", "A-J-10"}),
        source_paths=[
            "hardware/components.json",
            "14_放大/14-02_尺寸图-ESP32扩展板与各模块.jpg",
            "06_PS2双轴摇杆模块/06-01_摇杆模块-斜侧.jpg",
            "06_PS2双轴摇杆模块/06-02_摇杆模块-侧前.jpg",
            "06_PS2双轴摇杆模块/06-03_摇杆模块-正面.jpg",
            "06_PS2双轴摇杆模块/06-06_摇杆模块-正视.jpg",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W, 4), round(t, 4)],
            "note": "均来自 components.json（hand_sketch）",
        },
        instance_placements=placements,
        instances_note=(
            "同一源实例化 2 个的示例：间距 80 mm 仅用于验证变换与互不重叠，不是整机布局；"
            "每个实例可独立平移/绕 Z 旋转，颜色不改变几何。"
        ),
        notes=(
            "总高 29.5 为手稿值、自 PCB 外缘起量；前表面口径 28.6 为另一读法（A-J-01）。"
            "帽径 14.8 只是候选（1.98 旧释读存疑）。Motion 为显式假设的保守扫掠，不是精确运动包络，"
            "不得据此冻结面板开孔。"
        ),
        na_reasons={
            "Service/normal": "正常运行无插拔/访问需求；运动包络已单独给出",
        },
    )
