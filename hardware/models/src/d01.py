"""D01 4.0 寸 IPS SPI 屏（ST7796S；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝显示面；
+X 沿横置 PCB 长边（108.04），针排/排线在背面 -Z。

只使用商家标称：PCB 108.04×61.74、AA 83.52×55.68。其余（AA 偏移、孔位、厚度、针序、
背光）全部未知，用显式假设；AA 居中只是假设，不得用于前框开孔。
"""

from __future__ import annotations

from common import (
    Component,
    Params,
    box,
    check_known,
    compound,
    cyl,
    reference_face,
)

CID = "D01"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")                # 108.04
    W = p.need("width")                 # 61.74
    AA_W = p.need("active_width")       # 83.52
    AA_H = p.need("active_height")      # 55.68
    t = p.assume("A-D01-01")            # 1.6
    aa_off = p.assume_raw("A-D01-02")
    panel_h = p.assume("A-D01-03")
    panel = p.assume_raw("A-D01-04")
    header = p.assume_raw("A-D01-05")
    detail = p.assume_raw("A-D01-08")
    generic = p.assume_raw("A-GLOBAL-01")
    fpc = p.assume_raw("A-D01-07")

    half_l, half_w = L / 2, W / 2
    panel_top = t + panel_h
    aa_cx, aa_cy = aa_off["dx"], aa_off["dy"]

    # ---- Body：PCB + 显示叠层 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    panel_half_l = AA_W/2 + panel["margin_x"]
    panel_half_w = AA_H/2 + panel["margin_y"]
    body.append(box(aa_cx-panel_half_l, aa_cx+panel_half_l,
                    aa_cy-panel_half_w, aa_cy+panel_half_w, t, panel_top))

    # ---- Connector：背面 1×14 排针（针数/针序未知，仅包络） + FPC 座 ----
    span = (header["pins"] - 1) * header["pitch"]
    hdr_x0 = -span / 2
    hdr_y0 = -half_w
    fpc_x1 = half_l - fpc["edge_dx"]
    fpc_y1 = half_w - fpc["edge_dy"]
    connector = [
        box(hdr_x0 - header["pitch"] / 2, hdr_x0 + span + header["pitch"] / 2,
            hdr_y0, hdr_y0 + header["pitch"], -generic["housing_height"], 0.0),
    ]
    for i in range(header["pins"]):
        connector.append(
            cyl(hdr_x0 + i * header["pitch"], hdr_y0 + header["pitch"] / 2,
                -header["below_mm"], generic["pin_diameter"], header["below_mm"], "Z")
        )
    connector.append(
        box(fpc_x1 - fpc["width"], fpc_x1, fpc_y1 - fpc["height"], fpc_y1,
            -fpc["thickness"], 0)
    )

    # ---- Cable：背面排线向 -Z 的占位（假设） ----
    cable = [
        box(hdr_x0 - header["pitch"] / 2, hdr_x0 + span + header["pitch"] / 2,
            hdr_y0, hdr_y0 + header["pitch"], -header["below_mm"] - detail["cable_length"], -header["below_mm"]),
    ]

    # ---- Service ----
    service_normal = [
        # AA 可视净空（假设 AA 居中；仅元件级，不是前框开孔）
        box(aa_cx - AA_W / 2, aa_cx + AA_W / 2, aa_cy - AA_H / 2, aa_cy + AA_H / 2,
            panel_top, panel_top + detail["view_depth"]),
    ]
    service_maintenance = [
        # 背面排线/排针插拔走廊
        box(-half_l, half_l, -half_w, -half_w + detail["header_access_width"],
            -header["below_mm"] - detail["cable_length"] - detail["withdrawal"], -header["below_mm"] - detail["cable_length"]),
        # 模块拆卸走廊：假设从背面 -Z 退出（前框固定）
        box(-half_l, half_l, -half_w, half_w, -header["below_mm"] - detail["withdrawal"], 0.0),
    ]

    mount = [reference_face(p, L, W)]

    body_bb = compound(body).BoundingBox()
    checks = [
        check_known("pcb_length", 108.04, L, source="components.json length（商家标称）"),
        check_known("pcb_width", 61.74, W, source="components.json width（商家标称）"),
        check_known("aa_width", 83.52, AA_W, source="components.json active_width（商家标称）"),
        check_known("aa_height", 55.68, AA_H, source="components.json active_height（商家标称）"),
        check_known("pcb_thickness_assumed", t, t, tol=0.0, source="A-D01-01"),
        check_known("panel_stack_height_assumed", round(panel_top, 4),
                    body_bb.zmax - body_bb.zmin, source="A-D01-03 + A-D01-01"),
    ]

    return Component(
        id="D01",
        name="4.0 寸 IPS SPI 屏",
        slug="tft_40_st7796s",
        qty=1,
        local_frame={
            "origin": "PCB 外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "横置长边（PCB 108.04 方向）",
                "+Y": "横置短边（PCB 61.74 方向）",
                "+Z": "朝显示面；排针/排线在 -Z 背面",
            },
            "notes": "AA 尺寸按商家标称，位置居中仅为假设；AA 单独记录在 active_area。",
        },
        body=body,
        connector=connector,
        cable=cable,
        motion=None,
        service_normal=service_normal,
        service_maintenance=service_maintenance,
        mount=mount,
        motion_parameters=None,
        active_area={
            "width_mm": AA_W,
            "height_mm": AA_H,
            "center_offset_mm": [aa_cx, aa_cy],
            "known_offset_mm": p.dim("active_offset"),
            "plane_z_mm": round(panel_top, 4),
            "offset_assumption": "A-D01-02",
            "status": "centered_is_assumption_not_measurement",
            "note": "AA 不能默认居中；实测偏移前不得用于前框开孔",
        },
        mounting_interfaces=[
            {
                "id": "D01-MI-01",
                "type": "back_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
                "note": "PCB 背面为安装/压紧面（显示面朝外）",
            },
            {"id": "D01-MI-02", "type": "mounting_holes", "positions_mm": None, "status": "unknown"},
        ],
        connector_frames=[
            {
                "id": "D01-CF-01",
                "type": "generic_pin_header_assumed",
                "pins": header["pins"],
                "pitch_mm": header["pitch"],
                "axis": "-Z",
                "position_mm": [0, hdr_y0 + header["pitch"]/2, -header["below_mm"]],
                "note": "针数/针序/朝向未知，仅按 14P 2.54 占位；不代表真实接口",
            },
            {
                "id": "D01-CF-02",
                "type": "fpc_connector_assumed",
                "axis": "-Z",
                "position_mm": [fpc_x1 - fpc["width"]/2, fpc_y1 - fpc["height"]/2, -fpc["thickness"]],
                "note": "白色排线座位置/尺寸为占位",
            },
        ],
        assumption_ids=sorted(p.used_assumptions | {"A-D01-06"}),
        source_paths=[
            "hardware/components.json",
            "docs/source-register.md",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W, 4), round(t, 4)],
            "note": "X/Y 为商家标称；厚度为假设",
        },
        notes=(
            "PCB 与 AA 为商家标称；AA 偏移、孔位、厚度、针序、背光全部未知。"
            "AA 居中只是假设。总高 4.6 为板厚+面板叠层假设，权威 height 仍为 null。"
            "不得把本模型的孔位/AA 边界用于前框加工。"
        ),
        na_reasons={
            "Motion": "屏幕无运动件",
        },
    )
