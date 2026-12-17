"""仅检查复核记录，不连接设备。NOT FOR FABRICATION。"""

import argparse
import json
import math

# 从 R3 master.json 局部框取得，出图时交叉核对。独立复核仅依赖标准库。
STATUS = "NOT FOR FABRICATION"
FRAME = W, H = 423, 422
# 正读局部框的四角和两条长边中点。非对称点码保留基准身份，反面严格反射。
FIDUCIALS = ((4, H - 4), (W - 4, H - 4), (W - 4, 4), (4, 4), (W / 2, H - 4), (W / 2, 4))


# R3 parameters.json 的 0.10 mm 配准情景。仅为离线筛查上限，不代替实测和审批。
CAP = 0.10


def blank():
    return {
        "status": STATUS,
        "unit": "mm",
        "screening_cap_mm": CAP,
        "approved_limit_mm": None,
        "measurement_uncertainty_mm": None,
        "stock_id": None,
        "reviewer": None,
        "controls": [
            {
                "id": i,
                "front_nominal": [u, v],
                "back_nominal": [W - u, v],
                "front_mm": None,
                "back_mm": None,
            }
            for i, (u, v) in enumerate(FIDUCIALS, 1)
        ],
    }


def check(data):
    def valid(v):
        return type(v) in (int, float) and -1e6 < v < 1e6 and math.isfinite(v)

    stop = {"status": STATUS, "decision": "STOP", "max_error_mm": None}
    if not isinstance(data, dict):
        return stop
    limit = data.get("approved_limit_mm")
    uncertainty = data.get("measurement_uncertainty_mm")
    if not (
        data.get("unit") == "mm"
        and data.get("status") == STATUS
        and data.get("screening_cap_mm") == CAP
        and all(isinstance(data.get(k), str) and data[k].strip() for k in ("stock_id", "reviewer"))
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
        if not isinstance(row, dict) or type(row.get("id")) is not int or row["id"] != i:
            return stop
        if row.get("front_nominal") != list(station) or row.get("back_nominal") != [
            W - station[0],
            station[1],
        ]:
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
    return {
        "status": STATUS,
        "max_error_mm": peak,
        "decision": "STOP" if peak > limit else "REVIEW_ONLY",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record")
    args = parser.parse_args()
    try:
        with open(args.record, encoding="utf8") as f:
            result = check(json.load(f))
    except (OSError, ValueError) as exc:
        result = dict(check(None), error=str(exc))
    print(json.dumps(result, ensure_ascii=False))
    raise SystemExit(2 if result["decision"] == "STOP" else 0)
