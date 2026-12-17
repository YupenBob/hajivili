"""仅检查复核记录，不连接设备。NOT FOR FABRICATION。"""

import argparse
import json
import math
from guides import STATUS, W
from markings import FIDUCIALS

# R3 parameters.json 的 0.10 mm 配准情景。仅为离线筛查上限，不代替实测和审批。
CAP = 0.10


def blank():
    return dict(
        status=STATUS,
        unit="mm",
        screening_cap_mm=CAP,
        approved_limit_mm=None,
        measurement_uncertainty_mm=None,
        stock_id=None,
        reviewer=None,
        controls=[
            dict(id=i, front_nominal=[u, v], back_nominal=[W - u, v], front_mm=None, back_mm=None)
            for i, (u, v) in enumerate(FIDUCIALS, 1)
        ],
    )


def check(data):
    def valid(v):
        return type(v) in (int, float) and math.isfinite(v)

    limit = data.get("approved_limit_mm")
    uncertainty = data.get("measurement_uncertainty_mm")
    stop = dict(status=STATUS, decision="STOP", max_error_mm=None)
    if not (
        data.get("unit") == "mm"
        and data.get("stock_id")
        and data.get("reviewer")
        and valid(limit)
        and 0 < limit <= CAP
        and valid(uncertainty)
        and uncertainty >= 0
    ):
        return stop
    controls = data.get("controls")
    if not isinstance(controls, list) or len(controls) != len(FIDUCIALS):
        return stop
    errors = []
    for i, (row, station) in enumerate(zip(controls, FIDUCIALS), 1):
        if not isinstance(row, dict) or row.get("id") != i:
            return stop
        front, back = row.get("front_mm"), row.get("back_mm")
        for v in (front, back):
            if not isinstance(v, list) or len(v) != 2 or not all(map(valid, v)):
                return stop
        mapped = W - back[0], back[1]
        errors.extend(
            (math.dist(front, mapped), math.dist(front, station), math.dist(mapped, station))
        )
    peak = max(errors) + uncertainty
    return dict(
        status=STATUS, max_error_mm=peak, decision="STOP" if peak > limit else "REVIEW_ONLY"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record")
    args = parser.parse_args()
    with open(args.record, encoding="utf8") as f:
        result = check(json.load(f))
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(2 if result["decision"] == "STOP" else 0)
