"""J PS2 双轴摇杆（同一源实例化 2 个；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝摇杆面；
+X 沿 PCB 长边，5 针排针在 -Y 长边（侧向出线）。

手稿侧视是旋转 90° 绘制：dims.height=29.5 为自 PCB 外缘起量的轴向总高（疑含 0.9 板厚），
dims.skirt_diameter=25.8 为裙边径向尺寸。帽径/裙边顶径/轴向分段均为显示假设。
运动包络按“绕枢轴倾斜 + 回转”生成，属保守占位，绝不宣称精确。
"""

from __future__ import annotations

import cadquery as cq

from common import (
    Component,
    Params,
    box,
    check_known,
    cyl,
    motion_sweep_axisymmetric,
    rounded,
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
    holes = p.assume_raw("A-J-10")

    half_l, half_w = L / 2, W / 2
    pot_top = pot["axial_top"]          # 13.0
    cap_bottom = H - cap_thick          # 25.0
    pivot_z = pot_top                   # 运动枢轴 = 裙边底面（假设）

    # ---- Body：PCB / 电位器本体 / 裙边 / 杆 / 帽 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(box(-pot["width"] / 2, pot["width"] / 2,
                    -pot["width"] / 2, pot["width"] / 2, t, pot_top))
    body.append(
        cq.Solid.makeCone(skirt_d / 2, skirt_top_d / 2, skirt_top_z - pot_top,
                          cq.Vector(0, 0, pot_top), cq.Vector(0, 0, 1))
    )
    body.append(cyl(0, 0, skirt_top_z, shaft_d, cap_bottom - skirt_top_z, "Z"))
    cap = cq.Solid.makeCylinder(cap_d / 2, cap_thick, cq.Vector(0, 0, cap_bottom),
                                cq.Vector(0, 0, 1))
    cap = cq.Workplane(obj=cap).faces(">Z").edges().chamfer(0.6).val()
    body.append(cap)

    # ---- Connector：-Y 侧 1×5 排针 ----
    connector = [box(-6.35, 6.35, -half_w, -half_w + 2.54, t, t + 2.5)]
    pins = 5
    for i in range(pins):
        px = -2 * 2.54 + i * 2.54
        connector.append(cyl(px, -half_w + 2.54, t + 1.25, 0.64, 7.54, "-Y"))

    # ---- Motion：帽 + 杆绕枢轴倾斜，三档倾角回转成保守包络 ----
    sections = [
        (-cap_d / 2, cap_d / 2, cap_bottom - press, H),       # 帽（含下压行程）
        (-shaft_d / 2, shaft_d / 2, skirt_top_z, cap_bottom),  # 杆
    ]
    motion = motion_sweep_axisymmetric(
        sections, [0.0, deflection / 2, deflection], pivot_z
    )

    # ---- Cable：-Y 出线后的直角占位（假设，不代表真实线束） ----
    cable = [
        box(-7.5, 7.5, -half_w - 19.0, -half_w - 5.0, 0.5, 4.5),
        box(-7.5, 7.5, -half_w - 19.0, -half_w - 15.0, -9.5, 4.5),
    ]

    # ---- Service ----
    service_normal: list = []
    service_maintenance = [
        # 排线插拔走廊（-Y）
        box(-7.5, 7.5, -half_w - 33.0, -half_w - 19.0, 0.0, 5.0),
        # 模块拆卸走廊：假设从背面 -Z 退出
        box(-half_l, half_l, -half_w, half_w, -12.0, 0.0),
    ]

    # ---- Mount：底面接触面 + 四角孔目标区（假设） ----
    mount = [box(-half_l, half_l, -half_w, half_w, -0.1, 0.0)]
    hx, hy = half_l - holes["inset_x"], half_w - holes["inset_y"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            mount.append(cyl(sx * hx, sy * hy, -0.1, holes["diameter"], t + 0.2, "Z"))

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
        {"id": "J-EX-02", "translation_mm": [40.0, 0.0, 0.0], "rotation_z_deg": 0.0},
    ]

    return Component(
        id="J",
        name="PS2 双轴摇杆",
        slug="ps2_joystick",
        qty=2,
        local_frame={
            "origin": "PCB 几何外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "PCB 长边方向",
                "+Y": "PCB 宽度方向（针排在对侧 -Y）",
                "+Z": "朝摇杆面（帽/裙边）",
            },
            "notes": "5 针排针沿 -Y 长边侧向出线；帽/裙边同轴于 (0,0)。摇杆旋转中心假设在 z=13.0。",
        },
        body=body,
        connector=connector,
        cable=cable,
        motion=motion,
        service_normal=service_normal,
        service_maintenance=service_maintenance,
        mount=mount,
        motion_parameters={
            "deflection_deg": {"value": deflection, "range": [20.0, 35.0],
                               "assumption": "A-J-08", "status": "placeholder_not_measured"},
            "press_travel_mm": {"value": press, "range": [0.5, 1.5],
                                "assumption": "A-J-09", "status": "placeholder_not_measured"},
            "pivot_local_mm": [0.0, 0.0, round(pivot_z, 3)],
            "pivot_basis": "假设：裙边底面/电位器顶面",
            "envelope_method": "帽与杆截面在 0/12.5/25° 三档倾角下绕 Z 轴回转，取并集；方位角全覆盖，属保守包络",
            "precision_claim": "none",
        },
        mounting_interfaces=[
            {
                "id": "J-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
            },
            {
                "id": "J-MI-02",
                "type": "mounting_holes_assumed",
                "count": holes["count"],
                "diameter_mm": holes["diameter"],
                "positions_mm": [
                    [round(sx * hx, 3), round(sy * hy, 3)] for sx in (-1, 1) for sy in (-1, 1)
                ],
                "status": "assumed_not_measured",
                "note": "手稿可见四角孔，孔距/孔径未测；不得用于开孔（A-J-10）",
            },
        ],
        connector_frames=[
            {
                "id": "J-CF-01",
                "type": "male_pin_header",
                "pins": pins,
                "pitch_mm": 2.54,
                "axis": "-Y",
                "position_mm": [[0.0, round(-half_w, 3), round(t + 1.25, 3)]],
                "pin_tip_y_mm": round(-half_w - 5.0, 3),
                "note": "GND/+5V/VRx/VRy/SW 顺序按手稿俯视；电气兼容未验证",
            }
        ],
        assumption_ids=[
            "A-J-01", "A-J-02", "A-J-03", "A-J-04", "A-J-05",
            "A-J-06", "A-J-07", "A-J-08", "A-J-09", "A-J-10", "A-GLOBAL-01",
        ],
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
