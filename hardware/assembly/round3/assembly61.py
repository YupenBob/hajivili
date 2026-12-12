"""T61 • 整机与所有平板的唯一几何源。NOT FOR FABRICATION"""

from core import (
    C,
    F,
    H,
    I,
    Plate,
    R,
    REF,
    S,
    W,
    a,
    back,
    c,
    components,
    corner,
    front,
    g,
    height,
    hexagon,
    jholes,
    n,
    p,
    pitch,
    pos,
    prism,
    rect,
    reflect,
    routes,
    skin,
    t,
)
from shapely.geometry import LineString
from shapely.geometry import Point
from shapely import affinity as aff
import audit
from shapely.geometry import box
import numpy as np
from shapely.ops import unary_union as union

CORNERS = [("A", 1, 1), ("B", -1, 1), ("C", -1, -1), ("D", 1, -1)]
COVER = ["F01", "F02", "S01", "S02", "S03", "S04"]


def mirror(x, y, sx, sy):
    return x if sx == 1 else W - x, y if sy == 1 else H - y


class Project:
    def __init__(self):
        self.ps = list(components())
        self.boards = {}
        self.groups = {}
        self.hardware = []
        self.contacts = []
        for q in self.ps:
            self.groups[q.owner] = (
                "K1"
                if q.owner in c.KEYS[0]
                else "K2"
                if q.owner in c.KEYS[1]
                else "ME"
                if q.owner in ("M", "E01")
                else q.owner
            )
        self.shell()
        self.keys()
        self.sticks()
        self.instruments()
        self.bridge()
        self.registration()
        self.paths = list(routes(self.ps))
        for bus, points, r in self.paths:
            for x, y in zip(points, points[1:]):
                if np.allclose(x, y):
                    continue
                lo, hi = np.minimum(x, y) - r, np.maximum(x, y) + r
                self.add(
                    bus,
                    "Wires",
                    "Route",
                    a.box(*np.stack((lo, hi), axis=1).flatten()),
                    a.KEYWIRE if bus == "Keys" else a.WIRE,
                )
        assert len(set(q.tag for q in self.ps)) == len(self.ps)
        self.live = [q for q in self.ps if q.role not in REF]

    def registration(self):
        # 立板只在相接的横板留坐标，避免端口斜视露标。翻面用整件 u 镜向。
        for b in self.boards.values():
            if b.plane != "XY" and b.id not in COVER:
                b.marks = []
            if b.id in ("JLM", "JRM"):
                b.flip = "u"
            if b.id in ("MR",):
                b.flip = "u"
                b.marks = [(72, 60), (76, 60), (97, 105), (141, 105)]
            if b.id[:2] in ("CA", "CB", "CC", "CD"):
                _, sx, sy = next(row for row in CORNERS if row[0] == b.id[1])
                b.marks = [mirror(15.6, 4.8, sx, sy), mirror(6.9, 8.5, sx, sy)]
            if b.id[0] == "J" and b.id[2] == "R":
                side = b.id[1]
                v = b.v + 2.6
                b.marks = [(pos["J-" + side].x + dx, v) for dx in (-9, 9)]
            if b.id in ("JLB1", "JLB2", "JRB1", "JRB2"):
                b.marks = [(b.u + 9.5, b.v + 1)]
            if b.id[:2] in ("CA", "CB", "CC", "CD") and int(b.id[2:]) <= 13:
                b.flip = "u"
            if b.id in ("K1P6", "K2P6"):
                b.flip = "u"
            if b.id in ("K1R", "K2R"):
                x, y = p.centers[int(b.id[1]) - 1]
                b.marks = [(x - 3.35, y - 0.9), (x + 3.35, y + 0.9)]
            if b.id in ("JLB1", "JLB2", "JRB1", "JRB2"):
                b.flip = "u"
            # 这些层的背向标记在无胶光路试探里沿层缝对着端口，改放前向。
            if b.id in ("CA11", "CB07", "CB08", "CC08", "CD08"):
                b.flip = ""
            for pt in b.marks:
                assert b.region.contains(Point(pt).buffer(0.56)), (b.id, pt)

    def add(self, id, group, role, solid, color=a.STEEL):
        k = 1 + sum(q.owner == id and q.role == role for q in self.ps)
        self.groups[id] = group
        assert len(solid.Solids()) == 1 and solid.isValid(), (id, role)
        self.ps.append(a.Part(id, role, k, solid.Solids()[0], color))

    def ply(self, *args, **kw):
        b = Plate(*args, **kw)
        assert b.id not in self.groups
        self.boards[b.id] = b
        self.groups[b.id] = b.group
        self.ps.append(b.part)
        return b

    def pad(self, id, group, shape, z, Z, target):
        self.add(id, group, "Pad", prism(shape, Z - z).translate((0, 0, z)), "#928b79")
        self.contacts.append(
            dict(id=id, group=group, z=[z, Z], area=shape.area, target=target)
        )

    def fasten(self, id, group, x, y, z, length, nut_z, nut_group, head_d=4):
        # 光杆与螺纹小径不作螺纹强度依据。头/杆，一体。螺母为独立几何。
        s = a.disk(x, y, F["shaft_d"] / 2, z - length, z).fuse(
            a.disk(x, y, head_d / 2, z, z + F["head_h"])
        )
        self.add(id, group, "Screw", s)
        nut = prism(
            hexagon(x, y, F["nut_af"]), F["nut_h"], [(x, y, F["shaft_d"] / 2)]
        ).translate((0, 0, nut_z))
        self.add(id + "N", nut_group, "Nut", nut, a.BRASS)
        self.hardware.append(
            dict(
                id=id,
                group=group,
                nut=id + "N",
                nut_group=nut_group,
                xy=[x, y],
                seat=z,
                length=length,
                head_d=head_d,
                nut_z=nut_z,
                tip=z - length,
                engagement=min(F["nut_h"], nut_z + F["nut_h"] - z + length),
            )
        )

    def shell(self):
        holes = [(x, y, I["button_radius"]) for x, y in p.targets().values()]
        holes += [(x, y, 4.45) for x, y in a.led_xy(p)] + [
            (x, y, 0.82) for x, y in a.sound_xy(p)
        ]
        holes += [(pos[k].x, pos[k].y, p.hole) for k in ("J-L", "J-R")]
        aa = rect(
            W / 2, H / 2, *(np.asarray(c.d.AA) + 2 * I["screen_window_allowance"])
        )
        pts = [mirror(20, 1.15, sx, sy) for _, sx, sy in CORNERS]
        face = self.ply(
            "F01",
            "Base",
            "正面板",
            skin().difference(aa),
            0,
            circles=holes,
            marks=pts.copy(),
            color=a.WOOD,
        )
        rear = []
        for side, sx, sy in CORNERS:
            x, y = mirror(C["x"], C["y"], sx, sy)
            rear.append((x, y, F["clear_d"] / 2))
            for i in range(1, n + 1):
                big = i >= C["change_layer"]
                part = corner(
                    C["rear_sum"] if big else C["front_sum"],
                    relief=C["rear_relief"] if big else 0,
                )
                poly = reflect(part, sx, sy)
                bore = []
                kind = "围板"
                z = front + pitch * (i - 1)
                if i == C["nut_layer"]:
                    kind = "锁母"
                    poly = poly.difference(hexagon(x, y, F["trap_af"]))
                    self.fasten(
                        "HB" + side,
                        "Back",
                        x,
                        y,
                        height,
                        F["rear_length"],
                        z + t - F["nut_h"],
                        "Base",
                        F["back_head_d"],
                    )
                elif z + t > height - F["rear_length"] - 0.35:
                    kind = "通孔"
                    bore = [rear[-1]]
                elif big:
                    kind = "加宽"
                self.ply(
                    f"C{side}{i:02}",
                    "Base",
                    "角片·" + kind,
                    poly,
                    z,
                    circles=bore,
                    color=("#dca76d" if i % 2 else "#e9b97d"),
                    marks=[mirror(20, 1.15, sx, sy), mirror(1.15, 20, sx, sy)],
                )
        self.ply(
            "F02",
            "Back",
            "可拆背板",
            skin(),
            back,
            circles=rear,
            flip="u",
            marks=pts.copy(),
            color=a.WOOD,
        )
        self.ports = []
        for q in self.ps:
            if q.owner == "M" and q.role == "Normal" and q.index <= 3:
                gap = I["port_allowance"] + I["plug_extra"]
                self.ports.append(
                    box(q.lo[0] - gap, q.lo[2] - gap, q.hi[0] + gap, q.hi[2] + gap)
                )
        for i, (plane, name, z, flip) in enumerate(
            [
                ("XZ", "顶边", 0, "v"),
                ("XZ", "底边", H - t, ""),
                ("YZ", "左边", 0, ""),
                ("YZ", "右边", W - t, "u"),
            ],
            1,
        ):
            length = W if plane == "XZ" else H
            start = R + S["lap_gap"]
            shape = box(start, front, length - start, back)
            if i == 2:
                shape = shape.difference(union(self.ports))
            self.ply(
                "S0" + str(i),
                "Base",
                name,
                shape,
                z,
                plane,
                flip=flip,
                marks=[
                    (u, front + 4 * pitch + t / 2) for u in (R + 2.5, length - R - 2.5)
                ],
            )
        # 四边与面板基准共用真实贴合区。内侧标记与外饰二次分面导出。
        face.marks.extend([(110, 1), (110, H - 1), (1, 59), (W - 1, 59)])

    def keys(self):
        for side, (x, y) in enumerate(p.centers, 1):
            group = "K" + str(side)
            foot = aff.rotate(rect(x, y, 8.4, 8.4), 15.07)
            for i in range(1, 7):
                poly = foot
                holes = []
                z = front + (i - 1) * pitch
                if i == 5:
                    poly = poly.difference(hexagon(x, y, F["trap_af"]))
                    nut_z = z + t - F["nut_h"]
                elif i >= 4:
                    holes = [(x, y, F["clear_d"] / 2)]
                self.ply(
                    group + f"P{i}",
                    "Base",
                    "键托柱",
                    poly,
                    z,
                    circles=holes,
                    marks=[(x - 3.35, y - 0.9)],
                )
            zdeck = z + t
            self.fasten(
                "HK" + str(side), group, x, y, zdeck + t, F["key_length"], nut_z, "Base"
            )
            arms = [foot]
            marks = []
            for i, key in enumerate(c.KEYS[side - 1], 1):
                k = pos[key]
                pad = aff.rotate(rect(k.x, k.y, 4, 8), k.angle)
                self.ply(
                    group + "T" + str(i),
                    group,
                    key + " 键垫",
                    pad,
                    zdeck - g - t,
                    marks=[(k.x, k.y)],
                )
                self.pad(group + "G" + str(i), group, pad, k.z, zdeck - g - t, key)
                marks.append((k.x, k.y))
                arms += [
                    pad.buffer(0.5, join_style=2),
                    LineString([(x, y), (k.x, k.y)]).buffer(3, cap_style=2),
                ]
            self.ply(
                group + "R",
                group,
                "四臂键托",
                union(arms).simplify(1e-6),
                zdeck,
                circles=[(x, y, F["clear_d"] / 2)],
                marks=marks,
            )
            self.boards["F01"].marks.append((x, y))

    def upright(self, id, group, name, plane, x, y, width, z, Z):
        if plane == "YZ":
            shape = rect(y, (z + Z) / 2, width, Z - z)
            base = x
        else:
            shape = rect(x, (z + Z) / 2, width, Z - z)
            base = y
        self.ply(
            id,
            group,
            name,
            shape,
            base - t / 2,
            plane,
            marks=[(shape.centroid.x, z + 1)],
        )
        return rect(x, y, t, width) if plane == "YZ" else rect(x, y, width, t)

    def sticks(self):
        for side in "LR":
            group = "J-" + side
            j = pos[group]
            x, y = j.x, j.y
            tag = "J" + side
            # 回中插拔。外圈固定在面板，背侧暗片跟随轴组。
            ring = Point(x, y).buffer(16.6, quad_segs=48)
            self.ply(
                tag + "C",
                "Base",
                "暗圈",
                ring,
                front,
                circles=[(x, y, I["stick_lip"])],
                color="#392822",
                marks=[(x, y - 15.2)],
            )
            d = 1 if side == "L" else -1
            # 两条背垫跨过螺母高度，让暗片保持完整边框。
            floor = j.z - 0.9 - I["mask_pad"]
            for i, off in enumerate((-1, 1), 1):
                strip = rect(x, y + off * 12.45, 19, 2)
                self.ply(
                    tag + "B" + str(i),
                    group,
                    "暗片垫条",
                    strip,
                    floor - t,
                    marks=[(x + 8.5, y + off * 12.45)],
                )
                self.pad(tag + "BG" + str(i), group, strip, floor, j.z - 0.9, group)
            mask = (
                rect(x, y, 28, 28)
                .difference(rect(x, y, I["mask_width"], I["mask_width"]))
                .difference(Point(x, y).buffer(I["mask_relief"], quad_segs=24))
                .difference(rect(x + d * 14.7, y, 2, 14))
            )
            holes = jholes(j)
            self.ply(
                tag + "M",
                group,
                "背暗片",
                mask,
                floor - 2 * t - g,
                color="#332f2c",
                marks=[(x + 8.5, y - 12.5)],
            )
            for i, off in enumerate((-1, 1), 1):
                v = y + off * I["stick_holes_xy"][1]
                # 插头一端内缘外退 1.6，与针面错开。
                rail = rect(x, v, 43, 5.2).difference(
                    rect(x + d * 20, v - off * 2.5, 6, 3)
                )
                self.ply(
                    tag + "R" + str(i),
                    group,
                    "轴组横梁",
                    rail,
                    j.z,
                    circles=[(u, w, F["clear_d"] / 2) for u, w in holes if w == v],
                    marks=[(x - 19.7, v), (x + 19.7, v)],
                )
                for h, sign in enumerate((-1, 1)):
                    u = x + sign * 19.7
                    id = tag + "F" + str(i * 2 + h - 1)
                    lateral = v + off * 0.8 if sign == d else v
                    seat = self.upright(
                        id,
                        group,
                        "轴组立脚",
                        "YZ",
                        u,
                        lateral,
                        3.6 if sign == d else 5.2,
                        t + F["foot_pad"],
                        j.z - g,
                    )
                    self.pad(id + "G", group, seat, t, t + F["foot_pad"], "F01")
                    self.boards["F01"].marks.append((u, lateral))
            for i, (u, v) in enumerate(holes, 1):
                self.fasten(
                    "H" + tag + str(i),
                    group,
                    u,
                    v,
                    j.z + t,
                    5,
                    j.z - 0.9 - F["nut_h"],
                    group,
                )

    def instruments(self):
        # 可释放的界面垫只贴 PCB 非显示带；灯板夹在相邻灯座之间。
        dx, dy = I["aa_offset"]
        for i, x in enumerate((61.5 + dx, 158.5 + dx), 1):
            self.instrument(
                f"DR{i}", "D01", "屏边承轨", "YZ", x, 59 - dy, 50, p.dz - 1.6
            )
        for i, x in enumerate((64.283333, 76.116667, 101), 1):
            self.instrument(f"LR{i}", "L01", "灯板承轨", "YZ", x, 15, 8, 13.9)
        for i, x in enumerate((144.5, 160.5), 1):
            # 蜂鸣器左侧中央排针占用，改为两个横向短承边。
            for k, y in enumerate((8.4, 21.6), 1):
                self.instrument(
                    f"AR{i}{k}",
                    "A01",
                    "声板承边",
                    "XZ",
                    x + (-1 if i == 2 else 1),
                    y,
                    4,
                    11.6,
                )

    def instrument(self, id, group, name, plane, x, y, w, z):
        shape = self.upright(id, "Base", name, plane, x, y, w, front, z - F["seat_pad"])
        self.pad(id + "G", group, shape, z - F["seat_pad"], z, group)
        self.boards["F01"].marks.append((x, y))

    def bridge(self):
        m, e = pos["M"], pos["E01"]
        z = m.z - F["seat_pad"] - t
        xs = [m.x - 22, m.x + 22]
        rails = [box(x - 2.8, m.y - 31, x + 2.8, m.y + 31) for x in xs]
        arms = []
        for i, y in enumerate((e.y - 14, e.y + 14), 1):
            rails.append(box(e.x - 4, y - 3, xs[0], y + 3))
            # 竖向撑片控制 3.15 mm 高差
            seat = self.upright(
                "ER" + str(i),
                "ME",
                "扩展板架脚",
                "XZ",
                e.x + 1,
                y,
                9,
                m.z - F["seat_pad"] + g,
                e.z - F["seat_pad"],
            )
            self.pad("EG" + str(i), "ME", seat, e.z - F["seat_pad"], e.z, "E01")
            arms.append((e.x + 1, y))
        rails.append(box(xs[0], m.y - 31, xs[1], m.y - 26))
        rails.append(box(xs[0], m.y + 25, xs[1], m.y + 30))
        for i, x in enumerate(xs, 1):
            seat = self.upright(
                "MF" + str(i),
                "Base",
                "共架足",
                "YZ",
                x,
                103,
                16,
                front,
                z - F["foot_pad"],
            )
            self.pad("MG" + str(i), "ME", seat, z - F["foot_pad"], z, "MF" + str(i))
            self.boards["F01"].marks.append((x, 103))
            for k, y in enumerate([55, 82, 105], 1):
                self.pad(
                    f"MP{i}{k}", "ME", rect(x, y, 4, 8), m.z - F["seat_pad"], m.z, "M"
                )
                arms.append((x, y))
        # 屏幕上缘双落脚，脱离屏背；左悬臂向外绕开 D01 针座。
        for i, (x, y) in enumerate(((85, 25), (136, 25)), 3):
            rails.append(box(x - 2.5, y - 1.8, x + 2.5, 53))
            rails.append(box(x - 5, y - 1.8, x + 5, y + 1.8))
            rails.append(box(x, 50, max(x + 2, xs[0]), 55))
            seat = self.upright(
                "MF" + str(i),
                "Base",
                "共架上足",
                "XZ",
                x,
                y,
                10,
                front,
                z - F["foot_pad"],
            )
            self.pad("MG" + str(i), "ME", seat, z - F["foot_pad"], z, "MF" + str(i))
            self.boards["F01"].marks.append((x, y))
        self.ply(
            "MR",
            "ME",
            "M01/M02 与 E01 共架",
            union(rails).simplify(0.00001),
            z,
            marks=arms,
        )


if __name__ == "__main__":
    design = Project()
    print(len(design.boards), len(design.live))
    audit.run(design.ps, True)
