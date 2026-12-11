"""M02 ESP32S 30P 扩展底板（provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝元件面；
+X 指向 DC/USB 接口短边（主出线），母座在 +Z。

与 M01 组合时：M01 位于 +Z 方向，M01 的 +X（USB 端）与 M02 的 +X 同向。
M01 中心偏移 A-M02-03；板间净距取 components.json dims.stack_gap 并登记角色假设 A-M02-02。
"""

from __future__ import annotations

from common import (
    Component,
    Params,
    box,
    check_known,
    cyl,
)

CID = "M02"


def build() -> Component:
    p = Params(CID)
    L = p.need("length")
    W = p.need("width")
    t = p.need("pcb")  # 1.6 hand_sketch
    stack_gap = p.need("stack_gap")  # 12.0 hand_sketch（角色假设 A-M02-02）
    fem_h = p.assume("A-M02-01")
    dx = p.assume("A-M02-03")
    vio = p.assume_raw("A-M02-04")
    dc = p.assume_raw("A-M02-05")
    usbc = p.assume_raw("A-M02-06")
    usbm = p.assume_raw("A-M02-07")
    holes = p.assume_raw("A-M02-08")
    caps = p.assume_raw("A-M02-09")

    half_l, half_w = L / 2, W / 2
    pitch = 2.54
    per_row = 15
    pin_span = (per_row - 1) * pitch
    hdr_y = 12.7                 # 与 M01 排针中心距 25.4 一致
    m01_pin_x0 = -pin_span / 2 + dx  # 母座与 M01 针列对位
    fem_x0 = m01_pin_x0 - pitch / 2
    fem_x1 = m01_pin_x0 + pin_span + pitch / 2
    fem_top = t + fem_h

    # ---- Body：PCB + 电解电容 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    cap_d, cap_h = caps["diameter"], caps["height"]
    for cx, cy in ((20.0, -5.0), (20.0, 3.0)):
        body.append(cyl(cx, cy, t, cap_d, cap_h, "Z"))

    # ---- Connector：2×15 母座 + 1×15 垂直 I/O 排针 + DC/USB 座 ----
    connector = []
    for y in (hdr_y, -hdr_y):
        connector.append(box(fem_x0, fem_x1, y - 1.27, y + 1.27, t, fem_top))
    # 垂直 I/O 排针（+Y 前沿）
    vio_y = vio["y"]
    vio_span = (vio["pins"] - 1) * vio["pitch"]
    vio_x0 = -vio_span / 2
    connector.append(box(vio_x0 - pitch / 2, vio_x0 + vio_span + pitch / 2,
                         vio_y - 1.27, vio_y + 1.27, t, t + 2.5))
    for i in range(vio["pins"]):
        connector.append(cyl(vio_x0 + i * vio["pitch"], vio_y, t, 0.64, 9.4, "Z"))
    # DC 桶形座：+X 端、靠 -Y 侧
    connector.append(
        box(half_l - dc["depth"], half_l, -22.5, -22.5 + dc["width"], t, t + dc["height"])
    )
    # USB-C：+X 端、偏 +Y
    connector.append(
        box(half_l - usbc["depth"], half_l, 8.0, 8.0 + usbc["width"], t, t + usbc["height"])
    )
    # Micro-USB：+X 端、靠 +Y 角
    connector.append(
        box(half_l - usbm["depth"], half_l, 18.0, 18.0 + usbm["width"], t, t + usbm["height"])
    )

    # ---- Cable：垂直 I/O 排针上方的线束占位（直角保守块） ----
    cable = [
        box(vio_x0 - pitch / 2, vio_x0 + vio_span + pitch / 2,
            vio_y - 2.0, vio_y + 2.0 + 14.0, t + 9.4, t + 9.4 + 4.0),
    ]

    # ---- Service ----
    service_normal = [
        # DC 插头走廊
        box(half_l, half_l + 14.0, -23.0, -13.0, 0.0, 14.0),
        # USB-C / Micro-USB 插头走廊
        box(half_l, half_l + 14.0, 7.0, 26.0, 0.0, 6.0),
    ]
    service_maintenance = [
        # M01 插拔/拆卸走廊（母座上方）
        box(-half_l, half_l, -half_w, half_w, fem_top, fem_top + 20.0),
    ]

    # ---- Mount：底面接触面 + 四角孔目标区（假设位置，未在 PCB 上切孔） ----
    mount = [box(-half_l, half_l, -half_w, half_w, -0.1, 0.0)]
    hx, hy = half_l - holes["inset_x"], half_w - holes["inset_y"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            mount.append(cyl(sx * hx, sy * hy, -0.1, holes["diameter"], t + 0.2, "Z"))

    checks = [
        check_known("pcb_length", 65.8, L, source="components.json length"),
        check_known("pcb_width", 51.3, W, source="components.json width"),
        check_known("pcb_thickness", 1.6, t, source="components.json pcb"),
        check_known("stack_gap_value", 12.0, stack_gap, source="components.json stack_gap"),
        check_known("fem_header_top", round(fem_top, 4), t + fem_h, tol=0.001,
                    source="A-M02-01"),
    ]

    return Component(
        id="M02",
        name="ESP32S 30P 扩展底板",
        slug="esp32s_expansion_board",
        qty=1,
        local_frame={
            "origin": "PCB 几何外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "PCB 长边方向，指向 DC/USB 接口短边（主出线）",
                "+Y": "PCB 宽度方向（垂直 I/O 排针一侧）",
                "+Z": "朝元件面（母座/接口所在面）",
            },
            "notes": "M01 从 +Z 方向插入；母座排与 M01 针列对位。接口位置为坡位假设，见 connector_frames。",
        },
        body=body,
        connector=connector,
        cable=cable,
        motion=None,
        service_normal=service_normal,
        service_maintenance=service_maintenance,
        mount=mount,
        motion_parameters=None,
        mounting_interfaces=[
            {
                "id": "M02-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
                "note": "底板底面；固定方式由 Astra 设计",
            },
            {
                "id": "M02-MI-02",
                "type": "mounting_holes_assumed",
                "count": holes["count"],
                "diameter_mm": holes["diameter"],
                "positions_mm": [
                    [round(sx * hx, 3), round(sy * hy, 3)] for sx in (-1, 1) for sy in (-1, 1)
                ],
                "status": "assumed_not_measured",
                "note": "照片可见四角孔，孔距/孔径未测；孔目标区为占位，不得用于加工（A-M02-08）",
            },
            {
                "id": "M02-MI-03",
                "type": "m01_socket_interface",
                "rows": 2,
                "pins_per_row": per_row,
                "pitch_mm": pitch,
                "row_y_mm": [12.7, -12.7],
                "socket_top_z_mm": round(fem_top, 3),
                "note": "M01 针尾从 +Z 插入；母座内部簧片未建模，母座按实体块保守占位",
            },
        ],
        connector_frames=[
            {
                "id": "M02-CF-01",
                "type": "female_header_2x15",
                "axis": "+Z",
                "pitch_mm": pitch,
                "row_y_mm": [12.7, -12.7],
                "x_range_mm": [round(m01_pin_x0, 3), round(m01_pin_x0 + pin_span, 3)],
                "socket_top_z_mm": round(fem_top, 3),
            },
            {
                "id": "M02-CF-02",
                "type": "vertical_io_header_1x15_assumed",
                "axis": "+Z",
                "pins": vio["pins"],
                "pitch_mm": vio["pitch"],
                "y_mm": vio["y"],
                "z_top_mm": round(t + 2.5, 3),
                "note": "数量/位置按照片占位，未点数",
            },
            {
                "id": "M02-CF-03",
                "type": "dc_barrel_jack_assumed",
                "axis": "+X",
                "position_mm": [round(half_l, 3), -18.0, round(t + dc["height"] / 2, 3)],
                "note": "接口位置/型号未测；DC6.5–16V 丝印仅记录，不构成电气结论",
            },
            {
                "id": "M02-CF-04",
                "type": "usb_c_receptacle_assumed",
                "axis": "+X",
                "position_mm": [round(half_l, 3), 12.5, round(t + usbc["height"] / 2, 3)],
            },
            {
                "id": "M02-CF-05",
                "type": "micro_usb_receptacle_assumed",
                "axis": "+X",
                "position_mm": [round(half_l, 3), 21.75, round(t + usbm["height"] / 2, 3)],
            },
        ],
        assumption_ids=[
            "A-M02-01", "A-M02-02", "A-M02-03", "A-M02-04", "A-M02-05",
            "A-M02-06", "A-M02-07", "A-M02-08", "A-M02-09", "A-GLOBAL-01",
        ],
        source_paths=[
            "hardware/components.json",
            "14_放大/14-02_尺寸图-ESP32扩展板与各模块.jpg",
            "02_ESP32扩展底板/02-01_扩展底板含ESP32-斜侧.jpg",
            "02_ESP32扩展底板/02-02_扩展底板含ESP32-斜俯.jpg",
            "01_ESP32主控板/01-01_ESP32开发板-俯视正面.jpg",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W, 4), round(t, 4)],
            "note": "X/Y/厚度均来自 components.json（hand_sketch）",
        },
        notes=(
            "6.58×5.13 与 1.6 板厚为手稿值；6.28 为装配链、1.20 为堆叠间隙，均不是孔距或总高。"
            "母座高度/四角孔/接口位置为假设。组合总高见 M01_M02 条目，仍为 null 的权威值未回填。"
        ),
        na_reasons={
            "Motion": "底板无运动件；M01 插拔属维修工况，已由 Service(maintenance) 覆盖",
        },
    )


if __name__ == "__main__":
    from common import compound

    print(compound(build().material()).BoundingBox())
