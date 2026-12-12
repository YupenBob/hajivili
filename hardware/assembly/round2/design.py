"""T37 参数、前脸约束和 R1 STEP 分实体筛选。mm，NOT FOR FABRICATION。"""

import itertools
import json
import math
import sys
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "round1"))
import check as r1
import compare  # noqa: F401 - 复用 R1 质量情景并供 build/solve 导入
from layout import (
    Pose,
    concept,  # noqa: F401 - 供 solve 重算 R1
)

OUT = HERE / "results"
MARK = "NOT FOR FABRICATION"
DATA = json.loads((r1.MODELS / "manifest.json").read_text())
ITEM = {c["id"]: c for c in DATA["components"]}
ASSUME = {
    a["id"]: a["value"]
    for a in json.loads((r1.MODELS / "assumptions.json").read_text())["assumptions"]
}
DIMS = {
    c["id"]: {k: d["value"] for k, d in c["dims"].items()}
    for c in json.loads((r1.MODELS.parent / "components.json").read_text())[
        "components"
    ]
}
AA = DIMS["D01"]["active_width"], DIMS["D01"]["active_height"]
AREA = math.prod(AA)
WALL = json.loads((r1.MODELS.parent / "constraints.json").read_text())["hard"][
    "wood_nominal_thickness"
]
DIR = ((1, 0), (0, 1), (-1, 0), (0, -1))
CROSS = ((0, -1), (1, 0), (0, 1), (-1, 0))
KEYS = (["Up", "Right", "Down", "Left"], list("XABY"))
CAPS = dict(
    zip(
        KEYS[0] + KEYS[1],
        ["#252839"] * 4 + ["#ffbe19", "#ea4335", "#2473df", "#22ac68"],
    )
)
BOXES = lru_cache(None)(r1.load_sol)


@dataclass(frozen=True)
class Plan:
    code: str
    w: float
    h: float
    t: float
    axis: float  # 最近侧边到操控轴
    inset: float  # 键组距短向外边
    joy: float
    radius: float
    rot: tuple  # 左组上右下左；右组整体转 180°
    mx: float  # 相对中线
    tail: float  # M 底板中心距下缘
    mz: float
    ex: float  # E 相对中线
    ey: float
    ez: float
    battery: bool = False
    corner: float = 16
    n: float = 3.5
    dz: float = 7
    kz: float = 11.5
    jz: float = 18
    strip: float = 15
    band_shift: float = 0

    @property
    def mid(self):
        return self.w / 2

    @property
    def centers(self):
        return ((self.axis, self.h - self.inset), (self.w - self.axis, self.inset))

    def targets(self):
        return {
            name: (x + self.radius * dx, y + self.radius * dy)
            for (x, y), group in zip(self.centers, KEYS)
            for name, (dx, dy) in zip(group, CROSS)
        }

    def poses(self):
        m, h = self.mid, self.h
        p = {
            "D01": Pose("D01", m, h / 2, self.dz, 180),
            "L01": Pose("L01", m - 31.2 + self.band_shift, self.strip, 15.3, 180),
            "A01": Pose("A01", m + 41 + self.band_shift, self.strip, 13, 180),
            "J-L": Pose("J", self.axis, self.joy, self.jz),
            "J-R": Pose("J", self.w - self.axis, h - self.joy, self.jz, 180),
            "M": Pose("M01_M02", m + self.mx, h - self.tail, self.mz, 90, False),
            "E01": Pose(
                "E01", m + self.ex, self.ey, self.ez, 90 if self.ex < 0 else 270, False
            ),
        }
        if self.battery:
            p["P01"] = Pose("P01", self.axis + 6, 46, 27, 90, False)
        off = ASSUME["A-K-04"]
        assert off["y"] == 0
        for side, group in enumerate(KEYS):
            for name, angle in zip(group, self.rot[2 * side :] + self.rot[: 2 * side]):
                x, y = self.targets()[name]
                a = (angle + 180 * side) % 360
                c, s = DIR[a // 90]
                p[name] = Pose("K", x - c * off["x"], y - s * off["x"], self.kz, a)
        return p

    def export(self):
        return {
            "plan": asdict(self),
            "poses": {k: asdict(p) for k, p in self.poses().items()},
            "targets": self.targets(),
            "colors": CAPS,
        }


# 每组上、右、下、左的针向角，朝下为 90°。仅为候选，无冻结值。
TURN = (0, 90, 180, 270)
FOLD = (180, 90, 270, 90)
PLANS = {
    p.code: p
    for p in [
        Plan(
            "U",
            220,
            118,
            40,
            29.5,
            38.6,
            35.5,
            17.5,
            FOLD,
            9,
            37,
            11,
            -37,
            74,
            14,
            dz=6.9,
            band_shift=1.4,
        ),
        Plan(
            "V",
            224,
            120,
            42,
            30,
            39,
            35.5,
            18,
            (180, 270, 0, 90),
            9,
            37,
            12.5,
            -38,
            78,
            15,
        ),
        Plan(
            "W",
            230,
            124,
            44,
            31,
            39.5,
            36,
            18.5,
            (180, 270, 0, 90),
            -9,
            38.5,
            14,
            37,
            65,
            14,
        ),
        Plan(
            "P", 232, 126, 52, 32, 40, 37, 18.5, TURN, -9, 52, 20.5, 37, 65, 20.5, True
        ),
    ]
}


def group(p):
    return {
        name: {role: r1.placed(pose, arr) for role, arr in BOXES()[pose.model].items()}
        for name, pose in p.poses().items()
    }


def bounds(p):
    placed = group(p)
    normal = {n: r1.pack(a, r1.NORMAL) for n, a in placed.items()}
    rows = []
    for a, b in itertools.combinations(normal, 2):
        g, *tags = r1.closest(normal[a], normal[b])
        rows.append((g, a, b, *tags[:2]))
    for name, (boxes, tags) in normal.items():
        for i, (lo, hi) in enumerate(boxes):
            if name == "M" and tags[i] in ("Normal.1", "Normal.2", "Normal.3"):
                continue  # 端口面穿壁单独查
            gap = min(*lo[:2], p.w - hi[0], p.h - hi[1], p.t - hi[2]) - WALL
            rows.append((round(float(gap), 4), name, "wall", tags[i]))
    return sorted(rows)


if __name__ == "__main__":
    for p in PLANS.values():
        print(p.code, *[r for r in bounds(p) if r[0] < 2.01], sep="\n")
