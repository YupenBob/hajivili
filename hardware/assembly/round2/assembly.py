"""可逆装配。只变换 Sol STEP，不生成电子元件。mm · NOT FOR FABRICATION。"""

import math
from dataclasses import dataclass
from functools import lru_cache

import cadquery as cq
import numpy as np

from design import AA, BOXES, CAPS, ITEM, KEYS, MARK, OUT, WALL, group, r1

WOOD = "#efc48d"
END = "#bd854e"
BIRCH = "#dca969"
STEEL = "#78828b"
INK = "#1c2732"
BRASS = "#ce9950"
LED = ["#41d475", "#ffc332", "#fc3827"]
WIRE = "#408e9c"
KEYWIRE = "#e09c40"


def box(a, b, c, d, e, f):
    assert min(b - a, d - c, f - e) > 0
    return cq.Solid.makeBox(b - a, d - c, f - e, (a, c, e))


def block(x, y, w, h, z, Z):
    return box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, z, Z)


def disk(x, y, r, z, Z):
    return cq.Solid.makeCylinder(r, Z - z, (x, y, z))


def unite(*shapes):
    return shapes[0].fuse(*shapes[1:]).clean()


def contour(p, offset, z, Z):
    # 直段接局部超椭圆，每角拟合参数点，两端约束切线。
    r = p.corner - offset
    w, h = p.w, p.h
    edges = []
    for x, y, i in (
        (w - p.corner, p.corner, 0),
        (w - p.corner, h - p.corner, 1),
        (p.corner, h - p.corner, 2),
        (p.corner, p.corner, 3),
    ):

        def xy(t, x=x, y=y):
            a, b = math.sin(t), -math.cos(t)
            q = r / (abs(a) ** p.n + abs(b) ** p.n) ** (1 / p.n)
            return cq.Vector(x + a * q, y + b * q, z)

        start = i * math.pi / 2
        pts = [xy(start + math.pi * j / 48) for j in range(25)]
        if edges:
            edges.append(cq.Edge.makeLine(edges[-1].endPoint(), pts[0]))
        edges.append(
            cq.Edge.makeSpline(
                pts,
                tangents=tuple(
                    cq.Vector(math.cos(t), math.sin(t), 0)
                    for t in (start, start + math.pi / 2)
                ),
            )
        )
    edges.append(cq.Edge.makeLine(edges[-1].endPoint(), edges[0].startPoint()))
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges), [], (0, 0, Z - z))


@lru_cache(None)
def source(model):
    BOXES()  # R1 校验来源指纹和 STEP 统计
    roles = ITEM[model]["envelopes"].copy()
    service = roles.pop("Service")
    roles.update(Normal=service["normal"], Service=service["maintenance"])
    return {
        role: cq.importers.importStep(str(r1.MODELS / info["path"])).solids().vals()
        for role, info in roles.items()
        if "path" in info
    }


def coating(name, role, i):
    if role == "Cable":
        return KEYWIRE if name in CAPS else WIRE
    if role == "Connector":
        return BRASS
    if role != "Body":
        return "#818ca0"
    if name == "P01":
        return "#424857"
    if i == 0 or (name == "M" and i == 4):
        return "#b43737" if name in ("E01", "D01") else "#275266"
    if name in CAPS:
        return CAPS[name] if i == 3 else (STEEL if i >= 4 else INK)
    if name == "L01":
        return LED[(i - 1) // 3]
    if name == "D01":
        return "#23425a"
    return (
        STEEL if (name.startswith("J") and i == 1) or (name == "M" and i == 5) else INK
    )


@dataclass
class Part:
    owner: str
    role: str
    index: int
    solid: cq.Shape
    color: str

    def __post_init__(self):
        b = self.solid.BoundingBox()
        self.lo = np.array([b.xmin, b.ymin, b.zmin])
        self.hi = np.array([b.xmax, b.ymax, b.zmax])

    @property
    def tag(self):
        return f"{self.owner}/{self.role}.{self.index}"


def led_xy(p):
    l = p.poses()["L01"]
    return sorted(
        (l.x - s.Center().x, l.y + s.Center().y) for s in source("L01")["Body"][1::3]
    )


def sound_xy(p):
    a = p.poses()["A01"]
    return [
        (a.x + 2.6 * i, a.y + 2.6 * j)
        for i in range(-2, 3)
        for j in range(-1, 2)
        if abs(i) + abs(j) <= 2
    ]


def transform(pose, s):
    if pose.front:
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    if pose.angle:
        s = s.rotate((0, 0, 0), (0, 0, 1), pose.angle)
    return s.translate((pose.x, pose.y, pose.z))


def components(p):
    parts = []
    ref = group(p)
    for name, pose in p.poses().items():
        for role, shapes in source(pose.model).items():
            for i, s in enumerate(shapes):
                item = Part(
                    name, role, i + 1, transform(pose, s), coating(name, role, i)
                )
                assert np.allclose([item.lo, item.hi], ref[name][role][i], atol=1e-4)
                parts.append(item)
    return parts


def shell(p, add):
    w, h, t, m = p.w, p.h, p.t, p.mid
    f = WALL
    poses = p.poses()
    holes = [block(m, h / 2, AA[0] + 1.2, AA[1] + 1.2, -1, f + 1)]
    holes.extend(disk(x, y, 6.55, -1, f + 1) for x, y in p.targets().values())
    for name in ["J-L", "J-R"]:
        j = poses[name]
        holes.append(disk(j.x, j.y, 18, -1, f + 1))
    holes.extend(disk(x, y, 4.45, -1, f + 1) for x, y in led_xy(p))
    holes.extend(disk(x, y, 0.82, -1, f + 1) for x, y in sound_xy(p))
    add("Face", "Shell", contour(p, 0, 0, f).cut(*holes), WOOD)
    back = contour(p, 0, t - f, t)
    rim = contour(p, 0, f, t - f).cut(contour(p, f, f - 1, t - f + 1))
    # 三处端口使用独立 Service 窗。USB-C 朝底边，实际可插深度待测。
    windows = []
    for lo, hi in group(p)["M"]["Normal"][:3]:
        windows.append(
            box(lo[0] - 1, hi[0] + 1, h - f - 1, h + 1, lo[2] - 1, hi[2] + 1)
        )
    if p.battery:
        windows.append(box(57, 77, h - f - 1, h + 1, 28, 42))
        add("Switch", "Reserve", box(59, 75, h - 12, h, 30, 40), INK)
        holder = poses["P01"]
        cx, cy = holder.x, holder.y
        back = back.cut(block(cx, cy, 49, 81, t - f - 1, t + 1))
        add("Hatch", "Shell", block(cx, cy, 48, 80, t - f, t), BIRCH)
        for x in (cx - 24.5, cx + 24.5):
            for y in (cy - 29, cy + 29):
                add("Back", "Tab", block(x, y, 4, 6, t - f - 1.5, t - f), END)
    add("Frame", "Shell", rim.cut(*windows), BIRCH)
    bores = []
    for x in (8, w - 8):
        for y in (8, h - 8):
            bores.append(disk(x, y, 1.5, t - f - 1, t + 1))
            add(
                "Frame",
                "Boss",
                block(x, y, 6, 6, f, t - f).cut(disk(x, y, 1.5, t - 10, t)),
                END,
            )
            add("Back", "Fastener", disk(x, y, 1.35, t - 9, t), STEEL)
    add("Back", "Shell", back.cut(*bores), WOOD)


def carriers(p, add):
    poses = p.poses()
    # 键由垫条和可整体取出的薄托承载。胶区始终在本件 Mount.2 内。
    for i, (x, y) in enumerate(p.centers):
        base = "Pad-L" if not i else "Pad-R"
        z = p.kz + 2
        arm = []
        for key in KEYS[i]:
            k = poses[key]
            pad = block(0, 0, 4, 8, -2, 0)
            add(key, "Seat", transform(k, pad), BIRCH)
            dx, dy = k.x - x, k.y - y
            arm.append(
                block(x + dx / 2, y + dy / 2, abs(dx) + 5, abs(dy) + 5, z, z + 2)
            )
        if p.rot == (180, 90, 270, 90):
            # 内折支路占中心，桥板从两侧绕过。
            cut = block(x, y, 9, 18, z - 1, z + 3)
            arm.extend(block(x + s * 7, y, 5, 27, z, z + 2) for s in (-1, 1))
            arm.extend(block(x, y + s * 12, 17, 5, z, z + 2) for s in (-1, 1))
            plate = unite(*arm).cut(cut)
            anchors = [(x + s * 7, y) for s in (-1, 1)]
        else:
            plate = unite(*arm)
            anchors = [(x, y)]
        add(base, "Rail", plate, END)
        for cx, cy in anchors:
            add(base, "Foot", block(cx, cy, 4, 5, WALL, z), BIRCH)
            add(base, "Head", disk(cx, cy, 1.9, z + 2, z + 3.5), STEEL)
    for name in ("J-L", "J-R"):
        j = poses[name]
        for sy in (-1, 1):
            y = j.y + sy * 11
            add(name, "Rail", block(j.x, y, 42, 4, j.z, j.z + 2), END)
            for sx in (-1, 1):
                add(name, "Foot", block(j.x + sx * 19.5, y, 3, 4, WALL, j.z), BIRCH)
                add(
                    name, "Head", disk(j.x + sx * 14, y, 1.8, j.z + 2, j.z + 3.5), STEEL
                )
    d = poses["D01"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = d.x + sx * 47.5, d.y + sy * 21
            add("D01", "Foot", block(x, y, 5, 6, WALL, d.z - 1.6), BIRCH)
            add("D01", "Seat", block(x, y, 5, 6, d.z, d.z + 2), END)
    for name, offsets in [("L01", [(20, 8), (20, -8)]), ("A01", [(7, 6), (-7, -6)])]:
        pc = poses[name]
        for dx, dy in offsets:
            add(
                name, "Foot", block(pc.x + dx, pc.y + dy, 2, 2, WALL, pc.z - 1.4), BIRCH
            )
    l = poses["L01"]
    for sign in (-1, 1):
        add(
            "L01",
            "Foot",
            unite(
                block(l.x - 10, l.y + sign * 8, 2, 2, WALL, l.z - 1.4),
                block(l.x - 10, l.y + sign * 6.5, 2, 4, l.z - 3.4, l.z - 1.4),
            ),
            BIRCH,
        )
    # 纵轨跨屏后，根部成对落在下巴。M/E 在同一可卸支架上。
    a, b = poses["M"], poses["E01"]
    for sx in (-1, 1):
        x = a.x + sx * 22
        start = min(a.y - 31, b.y - 16) if sx * (b.x - a.x) > 0 else a.y - 31
        add("M", "Rail", box(x - 2, x + 2, start, a.y + 31, a.z - 2, a.z), END)
        for y in (p.h - 27, p.h - 23) if p.battery else (p.h - 19, p.h - 10):
            add("M", "Foot", block(x, y, 4, 4, WALL, a.z - 2), BIRCH)
    for y in (b.y - 14, b.y + 14):
        sign = 1 if b.x > a.x else -1
        tip = a.x + sign * 24
        add(
            "M",
            "Crossrail",
            box(min(tip, b.x), max(tip, b.x), y - 2, y + 2, a.z - 2, a.z),
            END,
        )
        if b.z > a.z:
            add("E01", "Seat", block(b.x - sign * 2, y, 4, 4, a.z, b.z), BIRCH)
    if p.battery:
        b = poses["P01"]
        for y in (b.y - 35, b.y + 9):
            add(
                "P01",
                "Rail",
                box(
                    14 if y < b.y else 6,
                    b.x + 24 if y < b.y else 56,
                    y - 2,
                    y + 2,
                    b.z - 2,
                    b.z,
                ),
                END,
            )
            for x in (16, 49) if y < b.y else (8, 54):
                add("P01", "Foot", block(x, y, 3, 4, WALL, b.z - 2), BIRCH)


def assembly(p, wire=True):
    parts = components(p)

    def add(owner, role, shape, color):
        idx = 1 + sum(i.owner == owner and i.role == role for i in parts)
        for j, s in enumerate(shape.Solids()):
            parts.append(Part(owner, role, idx + j, s, color))

    shell(p, add)
    carriers(p, add)
    if wire:
        from routing import harness

        harness(p, add)
    return parts


def export_step(p, parts):
    assy = cq.Assembly(name=p.code + " - " + MARK)
    for name in dict.fromkeys(k.owner for k in parts):
        sub = cq.Assembly(name=name)
        for k in parts:
            if k.owner != name or k.role in ("Service", "Normal", "Motion", "Mount"):
                continue
            rgb = bytes.fromhex(k.color[1:])
            sub.add(
                k.solid,
                name=k.tag.replace("/", "_"),
                color=cq.Color(*(u / 255 for u in rgb)),
            )
        assy.add(sub)
    path = OUT / (p.code + ".step")
    assy.export(str(path), write_pcurves=False)
    data = path.read_bytes().replace(
        b"HEADER;", b"HEADER;\n/* provisional - NOT FOR FABRICATION - mm */", 1
    )
    # OCCT 输出行尾填充空格，归档前统一换行，再回读全部实体。
    path.write_bytes(b"\n".join(line.rstrip() for line in data.splitlines()) + b"\n")
    got = cq.importers.importStep(str(path)).solids().vals()
    expected = [
        k.solid for k in parts if k.role not in ("Service", "Normal", "Motion", "Mount")
    ]
    assert len(got) == len(expected)
    assert all(
        s.isValid() and s.Volume() > 0 and all(h.Closed() for h in s.Shells())
        for s in got
    )

    def stats(shapes):
        return sorted(
            (round(s.Volume(), 4), *(round(a, 4) for a in s.Center().toTuple()))
            for s in shapes
        )

    assert np.allclose(stats(got), stats(expected), atol=0.001, rtol=1e-6)
    return len(got)
