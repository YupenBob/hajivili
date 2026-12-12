"""T61 • 在已经核过碰撞的线道盒内试探光滑中心线与半径。非线长采购表。"""

import math
from pathlib import Path
import json, os, csv
import numpy as np

root = Path(os.getenv("H1_OUT", Path(__file__).resolve().parent / "results"))
mark = "NOT FOR FABRICATION"
data = json.loads((root / "assembly.json").read_text())
labels = [
    "Up",
    "Right",
    "Down",
    "Left",
    "K1 汇流",
    "K1 后引",
    "X",
    "A",
    "B",
    "Y",
    "K2 汇流",
    "K2 后引",
    "下侧主干",
    "E01 键端",
    "J-L",
    "J-R",
    "E01 信号端",
    "L01",
    "A01",
    "D01",
    "右侧信号汇流",
]


def smooth(start, stop, axis, delta_axis):
    # 三次过渡，端点斜率为零。曲率上界 6*d/L²。
    run = abs(stop[axis] - start[axis])
    shift = abs(stop[delta_axis] - start[delta_axis])
    assert run > 0 and shift > 0
    u = np.linspace(0, 1, 2001)
    curve = start[None, :] + u[:, None] * (stop - start)
    curve[:, delta_axis] = start[delta_axis] + u * u * (3 - 2 * u) * (
        stop[delta_axis] - start[delta_axis]
    )
    return (
        run**2 / (6 * shift),
        np.linalg.norm(np.diff(curve, axis=0), axis=1).sum(),
        curve,
    )


def probe(index, pts, half, r):
    length = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    if index in (13, 16):
        tests = []
        m = length.sum()
        centerline = []
        if index == 13:
            for i in (1, 3):
                x = pts[i].copy()
                y = pts[i + 1].copy()
                x[0] -= 8
                y[0] += 8
                bound, l, curve = smooth(x, y, 0, 1)
                m += l - 16 - length[i]
                tests.append(bound)
                centerline.extend(curve)
        else:
            # 短 0.5 横移并入水平段。朝 -X 先圆转，再吸收横移。
            assert length[0] > r and length[-1] > r
            corner = pts[1].copy()
            end = corner.copy()
            end[0] -= r
            bound, l, curve = smooth(end, pts[-1], 0, 1)
            m = length[0] - r + math.pi * r / 2 + l
            tests.append(bound)
            centerline.extend(curve)
            for theta in np.linspace(0, math.pi / 2, 1001):
                centerline.append(
                    corner
                    + np.array(
                        [r * (math.cos(theta) - 1), 0, r * (math.sin(theta) - 1)]
                    )
                )
        # 曲线每一点到至少一条已核矩形线道各侧的最小距离，下扣最大弦步。
        chain = np.asarray(centerline)
        margins = []
        for x, y in zip(pts, pts[1:]):
            margins.append(
                np.min(
                    np.minimum(chain - np.minimum(x, y), np.maximum(x, y) - chain)
                    + half,
                    axis=1,
                )
            )
        reserve = float(np.min(np.max(margins, axis=0))) - 0.012
        return dict(
            radius_min=min(tests) if index == 13 else min(tests + [r]),
            tube=reserve,
            rounded_length=m,
            smooth_limits=tests,
        )
    corners = len(pts) - 2
    if not corners:
        return dict(radius_min=None, tube=min(half), rounded_length=float(length.sum()))
    room = length.copy()
    room[1:-1] /= 2
    bound = float(min(room))
    assert all(
        abs(np.dot(x, y)) < 1e-7
        for x, y in zip(np.diff(pts, axis=0), np.diff(pts, axis=0)[1:])
    )
    if bound < r:
        return dict(radius_min=bound, tube=None, rounded_length=None)
    return dict(
        radius_min=r,
        tube=min(half) - r * (1 - 1 / math.sqrt(2)),
        rounded_length=float(length.sum() - corners * (2 - math.pi / 2) * r),
    )


def main():
    cases = []
    assert len(labels) == len(data["paths"])
    for i, ((bus, points, width), label) in enumerate(zip(data["paths"], labels), 1):
        pts = np.array(points, dtype=float)
        half = np.array(width, dtype=float)
        result = probe(i, pts, half, 3)
        assert result["tube"] > 0
        cases.append(
            dict(id=i, label=label, bus=bus, points=points, half=width, **result)
        )
    with (root / "harness.csv").open("w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(
            [
                "索引",
                "通道",
                "支路",
                "中心折点 XYZ mm",
                "半宽 XYZ",
                "局部圆顺长 mm",
                "单束保守半径 mm",
                "实际线径",
                "状态",
            ]
        )
        for q in cases:
            wr.writerow(
                [
                    q["id"],
                    q["bus"],
                    q["label"],
                    q["points"],
                    q["half"],
                    round(q["rounded_length"], 4),
                    round(q["tube"], 4),
                    "null",
                    mark,
                ]
            )
    print(
        "route probe",
        min(q["tube"] for q in cases),
        cases[12]["tube"],
        cases[15]["tube"],
    )
    (root / "harness.json").write_text(
        json.dumps(
            dict(
                status=mark,
                unit="mm",
                assumed_R=3,
                measured_R=None,
                measured_bundle=None,
                segments=cases,
            ),
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
