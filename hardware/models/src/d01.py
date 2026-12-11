"""D01 4.0 寸 IPS SPI 屏（ST7796S；provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝显示面；
+X 沿横置 PCB 长边（108.04），针排/排线在背面 -Z。

只使用商家标称：PCB 108.04×61.74、AA 83.52×55.68。其余（AA 偏移、孔位、厚度、针序、
背光）全部未知，用显式假设；AA 居中只是假设，不得用于前框开孔。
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
    holes = p.assume_raw("A-D01-06")
    fpc = p.assume_raw("A-D01-07")

    half_l, half_w = L / 2, W / 2
    panel_top = t + panel_h
    aa_cx, aa_cy = aa_off["dx"], aa_off["dy"]

    # ---- Body：PCB + 显示叠层 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(box(-panel["width"] / 2, panel["width"] / 2,
                    -panel["height"] / 2, panel["height"] / 2, t, panel_top))

    # ---- Connector：背面 1×14 排针（针数/针序未知，仅包络） + FPC 座 ----
    span = (header["pins"] - 1) * header["pitch"]
    hdr_x0 = -span / 2
    hdr_y0 = -half_w
    connector = [
        box(hdr_x0 - header["pitch"] / 2, hdr_x0 + span + header["pitch"] / 2,
            hdr_y0, hdr_y0 + header["pitch"], -t - 2.5, -t),
    ]
    for i in range(header["pins"]):
        connector.append(
            cyl(hdr_x0 + i * header["pitch"], hdr_y0 + header["pitch"] / 2,
                -t - header["below_mm"], 0.64, header["below_mm"], "Z")
        )
    connector.append(
        box(half_l - 15.0 - fpc["width"], half_l - 15.0,
            half_w - 12.0 - fpc["height"], half_w - 12.0,
            -t - fpc["thickness"], -t)
    )

    # ---- Cable：背面排线向 -Z 的占位（假设） ----
    cable = [
        box(hdr_x0 - header["pitch"] / 2, hdr_x0 + span + header["pitch"] / 2,
            hdr_y0, hdr_y0 + 2.54, -t - header["below_mm"] - 14.0, -t - header["below_mm"]),
    ]

    # ---- Service ----
    service_normal = [
        # AA 可视净空（假设 AA 居中；仅元件级，不是前框开孔）
        box(aa_cx - AA_W / 2, aa_cx + AA_W / 2, aa_cy - AA_H / 2, aa_cy + AA_H / 2,
            panel_top, panel_top + 5.0),
    ]
    service_maintenance = [
        # 背面排线/排针插拔走廊
        box(-half_l, half_l, -half_w, -half_w + 20.0,
            -t - 20.0, -t - header["below_mm"]),
        # 模块拆卸走廊：假设从背面 -Z 退出（前框固定）
        box(-half_l, half_l, -half_w, half_w, -t - 20.0, 0.0),
    ]

    # ---- Mount：底面接触面 + 四角孔目标区（假设） ----
    mount = [box(-half_l, half_l, -half_w, half_w, -0.1, 0.0)]
    hx, hy = half_l - holes["inset_x"], half_w - holes["inset_y"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            mount.append(cyl(sx * hx, sy * hy, -0.1, holes["diameter"], t + 0.2, "Z"))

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
            {
                "id": "D01-MI-02",
                "type": "mounting_holes_assumed",
                "count": holes["count"],
                "diameter_mm": holes["diameter"],
                "positions_mm": [
                    [round(sx * hx, 3), round(sy * hy, 3)] for sx in (-1, 1) for sy in (-1, 1)
                ],
                "status": "assumed_not_measured",
                "note": "商家照片可见四角孔，孔坐标/孔径未给出；不得从无比例照片导出（A-D01-06）",
            },
        ],
        connector_frames=[
            {
                "id": "D01-CF-01",
                "type": "generic_pin_header_assumed",
                "pins": header["pins"],
                "pitch_mm": header["pitch"],
                "axis": "-Z",
                "position_mm": [0.0, round(-half_w, 3), round(-t, 3)],
                "note": "针数/针序/朝向未知，仅按 14P 2.54 占位；不代表真实接口",
            },
            {
                "id": "D01-CF-02",
                "type": "fpc_connector_assumed",
                "axis": "-Z",
                "position_mm": [round(half_l - 15.0 - fpc["width"] / 2, 3),
                                 round(half_w - 12.0 - fpc["height"] / 2, 3), round(-t, 3)],
                "note": "白色排线座位置/尺寸为占位",
            },
        ],
        assumption_ids=[
            "A-D01-01", "A-D01-02", "A-D01-03", "A-D01-04",
            "A-D01-05", "A-D01-06", "A-D01-07", "A-GLOBAL-01",
        ],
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
