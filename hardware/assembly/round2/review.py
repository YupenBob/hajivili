"""汇总精确复算指标和离线评审图册。NOT FOR FABRICATION。"""

import json
from pathlib import Path

OUT = Path(__file__).with_name("results")
MARK = "NOT FOR FABRICATION"
CODES = "UVWP"


def summary():
    metrics = {}
    for c in CODES:
        report = json.loads((OUT / f"{c}-audit.json").read_text())
        p = report["assembly"]["plan"]
        g = report["minimum_mm"]
        s = report["stats"]
        external = min(g[k][0] for k in ("module", "routes", "mounts", "skin"))
        steps = report["maintenance"]
        metrics[c] = {
            "size": [p[k] for k in ["w", "h", "t"]],
            "volume": s["volume_cm3"],
            "aa": s["active_pct"],
            "radius": p["radius"],
            "pitch": s["projected_pitch"],
            "reach": round(s["reach"], 2),
            "mass": s["mass_cases"][1]["g"],
            "wood": s["wood_area_eq_mm2"],
            "min_external": external,
            "modules": g["module"][0],
            "antenna": g["antenna"][0],
            "in_place_hits": sum(
                len(t["hits"]) for r in steps for t in r.get("in_place", {}).values()
            ),
            "booleans": report["counts"]["common"],
            "clashes": report["counts"].get("clash", 0),
            "rear_lifts": sum("withdrawal" in r for r in steps),
            "feasible": not report["external_below_2"]
            and not report["counts"].get("clash", 0)
            and all(not r.get("opening", r.get("withdrawal"))["hits"] for r in steps),
        }
    for c, r in metrics.items():
        r["dominated_by"] = [
            b
            for b, t in metrics.items()
            if b != c
            and t["feasible"]
            and t["volume"] <= r["volume"]
            and t["min_external"] >= r["min_external"]
            and (t["volume"] < r["volume"] or t["min_external"] > r["min_external"])
        ]
    return metrics


def create():
    stats = summary()
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    (OUT / "comparison.json").write_text(
        json.dumps(
            {
                "disclaimer": MARK,
                "units": "mm, cm³, g",
                "axes": ["min volume", "max min_external"],
                "metrics": stats,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    page = Path(__file__).with_name("review.template.html").read_text()
    (OUT / "index.html").write_text(
        page.replace("/*DATA*/{}", json.dumps(stats, ensure_ascii=False))
    )


if __name__ == "__main__":
    create()
