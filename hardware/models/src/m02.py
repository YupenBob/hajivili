"""M02 ESP32S 30P 扩展底板（provisional / NOT FOR FABRICATION）。"""

from common import Component, Params, box, box_center, check_known, cyl, reference_face
from m01 import build as build_m01

CID = "M02"


def build() -> Component:
    p = Params(CID)
    length, width, thickness = (p.need(key) for key in ("length", "width", "pcb"))
    half_l, half_w = length / 2, width / 2
    offset = p.assume("A-M02-03")
    socket_top = thickness + p.assume("A-M02-01")
    io = p.assume_raw("A-M02-04")
    caps = p.assume_raw("A-M02-09")
    space = p.assume_raw("A-M02-10")
    generic = p.assume_raw("A-GLOBAL-01")
    m01 = build_m01()

    pcb = box_center(0, 0, 0, length, width, thickness)
    body = [pcb, box_center(*space["jumper"][:2], thickness, *space["jumper"][2:])]
    for x, y in caps["xy"]:
        body.append(cyl(x, y, thickness, caps["diameter"], caps["height"]))

    connector, cable, service_normal, service_maintenance, frames = [], [], [], [], []
    socket_rows = [f for f in m01.connector_frames if f["type"] == "male_pin_header"]
    for index, row in enumerate(socket_rows, 1):
        pitch = row["pitch_mm"]
        x_start, x_end = (x + offset for x in row["x_range_mm"])
        y = row["row_y_mm"]
        connector.append(box(x_start - pitch / 2, x_end + pitch / 2,
                             y - pitch / 2, y + pitch / 2, thickness, socket_top))
        frames.append(dict(id=f"M02-SOCKET-{index}", type="m01_socket_row",
                           axis="+Z", pitch_mm=pitch, row_y_mm=y, pins=row["pins"],
                           x_range_mm=[x_start, x_end], socket_top_z_mm=socket_top))

    def add_bank(index, label, center_x, rows_y, pins_per_row):
        pitch = io["pitch"]
        half_span = pins_per_row * pitch / 2
        x0, x1 = center_x - half_span, center_x + half_span
        y0, y1 = min(rows_y) - pitch / 2, max(rows_y) + pitch / 2
        z = io["pin_top"]
        connector.append(box(x0, x1, y0, y1, thickness, thickness + generic["housing_height"]))
        for y in rows_y:
            for pin in range(pins_per_row):
                connector.append(cyl(x0 + (pin + .5) * pitch, y, thickness,
                                     generic["pin_diameter"], z - thickness))
        cable.append(box(x0, x1, y0, y1, z, z + space["cable_up"]))
        extension = (y0-space["cable_runout"], y1) if y1 < 0 else (y0, y1+space["cable_runout"])
        cable.append(box(x0, x1, *extension, z + space["cable_up"] - space["cable_turn"],
                         z + space["cable_up"]))
        service_maintenance.append(box(x0, x1, y0, y1, z + space["cable_up"],
                                       z + space["cable_up"] + space["lift"]))
        frames.append(dict(id=f"M02-IO-{index}", type=label, axis="+Z",
                           position_mm=[center_x, (y0+y1)/2, z], pitch_mm=pitch,
                           row_centers_y_mm=rows_y, pins_per_row=pins_per_row))

    for sign, aux_x in zip((-1, 1), io["aux_x_by_side"], strict=True):
        side = "L" if sign < 0 else "R"
        add_bank(side, "vertical_gvs_bank_assumed", offset - io["pitch"],
                 [sign*y for y in io["y"]], io["pins_per_row"])
        add_bank(f"{side}-AUX", "auxiliary_bank_assumed", aux_x,
                 [sign*y for y in io["aux_rows_y"]], io["aux_pins_per_row"])

    for aid, name, access in (
        ("A-M02-05", "dc_barrel_jack", space["dc_access"]),
        ("A-M02-06", "usb_c_receptacle", space["usb_access"]),
        ("A-M02-07", "micro_usb_receptacle", space["usb_access"]),
    ):
        f = p.assume_raw(aid)
        y, w, h = f["y"], f["width"], f["height"]
        connector.append(box(half_l - f["depth"], half_l, y - w/2, y + w/2, thickness, thickness+h))
        run, gap_w, gap_h = access
        service_normal.append(box(half_l, half_l + run, y - gap_w/2, y + gap_w/2, 0, gap_h))
        service_maintenance.append(box(half_l + run, half_l + 2*run, y - gap_w/2, y + gap_w/2, 0, gap_h))
        frames.append(dict(id=f"M02-{name}", type=f"{name}_assumed", axis="+X",
                           position_mm=[half_l, y, thickness + h/2]))

    m01_size = m01.pcb_bbox_mm["size"]
    service_maintenance.append(box_center(offset, 0, socket_top, m01_size[0],
                                          m01_size[1], space["lift"]))
    return Component(
        id=CID, name="ESP32S 30P 扩展底板", slug="esp32s_expansion_board", qty=1,
        local_frame={
            "origin": "PCB 几何外廓中心，PCB 底面 z=0",
            "axes": {"+X": "指向 DC/USB 端", "+Y": "朝 DC 口一侧（从 +Z 观察时 +X 向右、+Y 向上）",
                     "+Z": "朝母座/排针面"},
        },
        body=body, connector=connector, cable=cable, service_normal=service_normal,
        service_maintenance=service_maintenance, mount=[reference_face(p, length, width)],
        mounting_interfaces=[
            {"type": "bottom_contact_face", "plane": "z=0", "size_mm": [length, width]},
            {"type": "mounting_holes", "positions_mm": None, "status": "unknown"},
        ],
        connector_frames=frames,
        assumption_ids=sorted(p.used_assumptions | {"A-M02-02", "A-M02-08", "A-M01-05", "A-M01-09"}),
        source_paths=[
            "hardware/components.json",
            "14_放大/14-02_尺寸图-ESP32扩展板与各模块.jpg",
            "01_ESP32主控板/01-01_ESP32开发板-俯视正面.jpg",
            "01_ESP32主控板/01-06_ESP32开发板-背面.jpg",
            "02_ESP32扩展底板/02-01_扩展底板含ESP32-斜侧.jpg",
            "02_ESP32扩展底板/02-02_扩展底板含ESP32-斜俯.jpg",
        ],
        checks=[check_known(key, p.need(key), actual, source=f"components.json dims.{key}")
                for key, actual in zip(("length", "width", "pcb"), (pcb.BoundingBox().xlen,
                                        pcb.BoundingBox().ylen, pcb.BoundingBox().zlen))],
        pcb_bbox_mm={"size": [length, width, thickness], "note": "S02 手稿，65.8 是否含 DC 突出待核"},
        notes="双侧 G/V/S 及辅助排针、DC 与两种 USB 均表达几何占位。孔位、DC 突出、母座内部和针高待核。",
        na_reasons={"Motion": "无运行运动件，拆装由 Service/maintenance 表达"},
    )
