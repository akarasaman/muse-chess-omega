"""Aggregate D-10E arm results: coverage / revisit / starvation metrics."""
import json, collections
import numpy as np

ARMS = ["A", "B", "C", "D"]
data = {a: json.load(open(f"/home/hatch/workspace/muse-chess-omega/experiments/d10e_{a}.json"))
        for a in ARMS}


def agg(rows, label):
    checks = [c for r in rows for c in r["children"] if c["check"]]
    low = [c for r in rows for c in r["children"] if c["prior"] < 0.02]
    legal = [c for r in rows for c in r["children"]]
    major = [c for r in rows for c in r["children"] if c["piece"] in "QR"]
    def dist(cs):
        n = len(cs)
        return {
            "n": n,
            "v0": sum(1 for c in cs if c["visits"] == 0),
            "v1": sum(1 for c in cs if c["visits"] == 1),
            "v2plus": sum(1 for c in cs if c["visits"] >= 2),
            "revisit_rate": round(sum(1 for c in cs if c["visits"] >= 2) / n, 3) if n else None,
            "mean_visits": round(float(np.mean([c["visits"] for c in cs])), 2) if n else None,
        }
    return {
        "label": label, "positions": len(rows),
        "checks": dist(checks), "low_prior_lt0.02": dist(low),
        "legal_coverage": round(
            sum(1 for c in legal if c["visits"] > 0) / len(legal), 3),
        "major_visit_share": round(
            sum(c["visits"] for c in major) / sum(c["visits"] for c in legal), 3),
        "check_visit_share": round(
            sum(c["visits"] for c in checks) / sum(c["visits"] for c in legal), 3),
        "top_is_king": sum(1 for r in rows
                           if max(r["children"], key=lambda c: c["visits"])["piece"] == "K"),
        "top_is_check": sum(1 for r in rows
                            if max(r["children"], key=lambda c: c["visits"])["check"]),
        "check_q_median_visited": round(float(np.median(
            [c["q_root"] for c in checks if c["visits"]])), 3) if any(c["visits"] for c in checks) else None,
        "root_raw_median": round(float(np.median(
            [r["root_raw_value_adv_perspective"] for r in rows])), 3),
    }


summary = {}
for sims in (32, 128):
    for arm in ARMS:
        rows = [r for r in data[arm] if r["sims"] == sims]
        summary[f"{arm}_{sims}"] = agg(rows, f"{arm} sims={sims}")
        rows_ex = [r for r in rows if not (r["group"] == "QR_black" and r["seed"] == 1)]
        summary[f"{arm}_{sims}_exQRb1"] = agg(rows_ex, f"{arm} sims={sims} excl QR_black seed1")

# Paired per-check-candidate visit changes vs A at sims=32
paired = {}
base = {(r["pos_idx"], c["san"]): c["visits"]
        for r in data["A"] if r["sims"] == 32 for c in r["children"] if c["check"]}
for arm in ("B", "C", "D"):
    diffs = []
    for r in data[arm]:
        if r["sims"] != 32:
            continue
        for c in r["children"]:
            if c["check"]:
                diffs.append(c["visits"] - base[(r["pos_idx"], c["san"])])
    paired[arm] = {
        "check_candidates": len(diffs),
        "visits_up": sum(1 for d in diffs if d > 0),
        "visits_same": sum(1 for d in diffs if d == 0),
        "visits_down": sum(1 for d in diffs if d < 0),
        "mean_diff": round(float(np.mean(diffs)), 2),
    }
summary["paired_vs_A_sims32"] = paired

print(json.dumps(summary, indent=2, ensure_ascii=False))
with open("/home/hatch/workspace/muse-chess-omega/experiments/d10e_summary.json", "w") as f:
    json.dump(summary, f, indent=2, ensure_ascii=False)
