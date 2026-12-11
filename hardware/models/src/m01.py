"""M01 ESP32 30P 开发板（provisional / NOT FOR FABRICATION）。

局部坐标：PCB 外廓中心为 XY 原点，PCB 底面 z=0，+Z 朝元件面。
+X 指向 Micro-USB 端（主出线短边），-X 为天线模组端；两排排针沿 ±Y 长边。
"""

from __future__ import annotations

from common import (
    Component,
    Params,
    box,
    box_center,
    check_known,
    compound,
    cyl,
    pin_row,
)

CID = "M01"
L, W = Params(CID).need("length"), Params(CID).need("width")


def build() -> Component:
    p = Params(CID)
    L = p.need("length")
    W = p.need("width")
    t = p.assume("A-M01-01")
    tail = p.assume("A-M01-02")
    mod = p.assume_raw("A-M01-03")
    usb = p.assume_raw("A-M01-04")
    pitch = p.assume("A-M01-05")
    keep = p.assume_raw("A-M01-06")
    misc_h = p.assume("A-M01-08")

    half_l, half_w = L / 2, W / 2
    row_y = 12.7  # 两排排针中心距 25.4（A-M01-05/A-M01-06 系列推导，标准 30P 布局）
    per_row = 15
    pin_span = (per_row - 1) * pitch
    x_start = -pin_span / 2
    mod_l, mod_w, mod_h = mod["length"], mod["width"], mod["height"]
    usb_w, usb_h, usb_d = usb["width"], usb["height"], usb["depth"]

    # ---- Body：PCB + 模组 + USB + 按键 + 代表性贴片 ----
    body = [box(-half_l, half_l, -half_w, half_w, 0.0, t)]
    body.append(box(-half_l, -half_l + mod_l, -mod_w / 2, mod_w / 2, t, t + mod_h))
    body.append(box(half_l - usb_d, half_l, -usb_w / 2, usb_w / 2, t, t + usb_h))
    # BOOT / EN 两只贴片按键（位置为示意，不影响包络）
    body.append(box_center(17.0, -8.0, t, 4.0, 4.0, 1.5))
    body.append(box_center(17.0, 8.0, t, 4.0, 4.0, 1.5))
    # 代表性贴片（LDO/USB-UART/阻容）最大高度占位
    body.append(box_center(12.0, 0.0, t, 5.0, 4.0, misc_h))
    body.append(box_center(8.0, -6.0, t, 3.0, 3.0, misc_h))
    body.append(box_center(8.0, 6.0, t, 3.0, 3.0, misc_h))

    # ---- Connector：两排 15P 排针（塑料座 + 贯穿针），针尾向 -Z 伸入 M02 母座 ----
    connector = []
    for y in (row_y, -row_y):
        for i in range(per_row):
            connector.append(
                cyl(x_start + i * pitch, y, -tail, 0.64, tail + t + 2.5, "Z")
            )
        connector.append(
            box(x_start - pitch / 2, x_start + pin_span + pitch / 2,
                y - 1.27, y + 1.27, t, t + 2.5)
        )

    # ---- Cable：正常运行无外接线（USB 编程线属维修工况） ----
    cable: list = []

    # ---- Motion：无用户运动件；BOOT/EN 为维修按键，行程包含在本体内 ----
    motion = None

    # ---- Service ----
    top = t + max(mod_h, usb_h, misc_h)
    service_normal = [
        # 天线净空：模组端 -X 向外 15、宽 18、模组顶面以上 5
        box(-half_l - keep["depth"], -half_l, -keep["width"] / 2, keep["width"] / 2,
            t, top + keep["height"]),
    ]
    service_maintenance = [
        # Micro-USB 插头插拔走廊（+X 端）
        box(half_l, half_l + 14.0, -6.0, 6.0, 0.0, 7.0),
        # M01 整体上提/拆卸走廊
        box(-half_l, half_l, -half_w, half_w, top, top + 20.0),
    ]

    # ---- Mount：PCB 底面接触面；孔归属未核，不建孔 ----
    mount = [box(-half_l, half_l, -half_w, half_w, -0.1, 0.0)]

    checks = [
        check_known("pcb_length", 51.1, L, source="components.json length"),
        check_known("pcb_width", 28.3, W, source="components.json width"),
        check_known("pin_count", 30, 2 * per_row, tol=0.0, source="components.json pins"),
        check_known("pin_span", pin_span, (per_row - 1) * pitch, tol=0.0, source="15x2.54"),
    ]

    return Component(
        id="M01",
        name="ESP32 30P 开发板",
        slug="esp32_devboard",
        qty=1,
        local_frame={
            "origin": "PCB 几何外廓中心，PCB 底面 z=0",
            "axes": {
                "+X": "PCB 长边方向，指向 Micro-USB 短边（主出线）",
                "+Y": "PCB 宽度方向（右侧排针）",
                "+Z": "朝元件面（模组/USB 所在面）",
            },
            "notes": "排针针尾伸入 -Z；天线在 -X 端。整机正面观察基准变换见 manifest.frame_convention。",
        },
        body=body,
        connector=connector,
        cable=cable,
        motion=motion,
        service_normal=service_normal,
        service_maintenance=service_maintenance,
        mount=mount,
        motion_parameters=None,
        mounting_interfaces=[
            {
                "id": "M01-MI-01",
                "type": "bottom_contact_face",
                "plane": "z=0",
                "size_mm": [round(L, 3), round(W, 3)],
                "note": "PCB 底面为安装/支撑接触面；接触方式由 Astra 设计",
            },
            {
                "id": "M01-MI-02",
                "type": "pin_header_interface",
                "rows": 2,
                "pins_per_row": per_row,
                "pitch_mm": pitch,
                "row_y_mm": [12.7, -12.7],
                "pin_tip_z_mm": round(-tail, 3),
                "note": "针尾插入 M02 母座；插入深度见组合装配",
            },
            {
                "id": "M01-MI-03",
                "type": "mounting_holes",
                "status": "unknown",
                "note": "四角孔归属 M01/M02 未核，dims.mount_holes=null；本模型不建孔（A-M01-07）",
            },
        ],
        connector_frames=[
            {
                "id": "M01-CF-01",
                "type": "male_pin_header",
                "pins": per_row,
                "pitch_mm": pitch,
                "axis": "-Z",
                "row_y_mm": 12.7,
                "x_range_mm": [round(x_start, 3), round(x_start + pin_span, 3)],
                "z_tip_mm": round(-tail, 3),
            },
            {
                "id": "M01-CF-02",
                "type": "male_pin_header",
                "pins": per_row,
                "pitch_mm": pitch,
                "axis": "-Z",
                "row_y_mm": -12.7,
                "x_range_mm": [round(x_start, 3), round(x_start + pin_span, 3)],
                "z_tip_mm": round(-tail, 3),
            },
            {
                "id": "M01-CF-03",
                "type": "micro_usb_receptacle",
                "axis": "+X",
                "position_mm": [round(half_l, 3), 0.0, round(t + usb_h / 2, 3)],
                "note": "仅按照片定位在 +X 端；针序与开口尺寸未测",
            },
        ],
        assumption_ids=[
            "A-M01-01", "A-M01-02", "A-M01-03", "A-M01-04", "A-M01-05",
            "A-M01-06", "A-M01-07", "A-M01-08",
        ],
        source_paths=[
            "hardware/components.json",
            "14_放大/14-02_尺寸图-ESP32扩展板与各模块.jpg",
            "01_ESP32主控板/01-01_ESP32开发板-俯视正面.jpg",
            "01_ESP32主控板/01-02_ESP32开发板-侧面.jpg",
            "01_ESP32主控板/01-03_ESP32开发板-接口侧.jpg",
            "01_ESP32主控板/01-06_ESP32开发板-背面.jpg",
        ],
        checks=checks,
        pcb_bbox_mm={
            "size": [round(L, 4), round(W, 4), round(t, 4)],
            "note": "X/Y 来自 components.json；厚度为假设 A-M01-01",
        },
        notes=(
            "完整高度含针未测；PCB 厚为假设，未复制 M02 的 1.6 作为证据。"
            "四角孔归属未核，未建孔。天线净空为保守占位。模型级 provisional，不代表实物验证。"
        ),
        na_reasons={
            "Cable": "正常运行无外接线；Micro-USB 编程线属维修工况，已由 Service(maintenance) 覆盖",
            "Motion": "无用户运动件；BOOT/EN 为维修按键，行程包含在本体包络内（未建模）",
        },
    )


if __name__ == "__main__":
    c = build()
    print(compound(c.material()).BoundingBox())
