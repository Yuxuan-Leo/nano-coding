"""Paired ridge baseline. No Fast-RUA/GPU dependency. Labels are B minus A."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np

FEATURES = ("holding", "unknown", "gap_mm", "has_note", "last_err_mm",
            "last_blocked", "vertical_lift", "relative_z_mm",
            "steps_left", "turns_left")


def features(grip, move, args, kwargs, turns_left):
    # Only signals returned by tools plus the pending command and remaining budget.
    by = kwargs.get("by")
    relative = (not args or args[0] is None) and by is not None
    try:
        dx, dy, dz = map(float, by) if relative else (0., 0., 0.)
    except (ValueError, TypeError):
        dx, dy, dz = 0., 0., 0.
    hold = grip.holding
    return [int(bool(hold)), int(hold is None), round(1000*grip.width_m, 4),
            int(bool(grip.notes)), float(getattr(move, "err_mm", 0.)),
            int(bool(getattr(move, "blocked", False))),
            int(dz > 0 and abs(dx)+abs(dy) < 0.001), round(1000*dz, 4),
            grip.steps_left if grip.steps_left is not None else -1, turns_left]


def deltas(a, b):
    return [int(b["success"])-int(a["success"]),
            b["turns"]-a["turns"], b["step"]-a["step"]]


def fit(rows, alpha=5.0):
    if alpha <= 0 or len(rows) < 2:
        raise ValueError("Need positive alpha and at least two paired observations")
    x = np.asarray([r["x"] for r in rows], float)
    y = np.asarray([r["delta"] for r in rows], float)
    if x.shape != (len(rows), len(FEATURES)) or y.shape != (len(rows), 3):
        raise ValueError("Unexpected features or labels")
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Non-finite training values")
    mu, sd = x.mean(0), x.std(0)
    sd[sd < 1e-8] = 1
    z = (x-mu)/sd
    w = np.linalg.solve(z.T @ z + alpha*np.eye(z.shape[1]), z.T @ (y-y.mean(0)))
    return dict(features=list(FEATURES), mu=mu.tolist(), sd=sd.tolist(),
                w=w.tolist(), intercept=y.mean(0).tolist(), alpha=alpha, n=len(x))


def predict(model, x, call_cost=0.02, step_cost=0.0):
    if model["features"] != list(FEATURES) or min(call_cost, step_cost) < 0:
        raise ValueError("Bad feature order or costs")
    z = (np.asarray(x, float)-model["mu"])/model["sd"]
    d = z @ np.asarray(model["w"]) + model["intercept"]
    if not np.isfinite(d).all():
        raise ValueError("Non-finite prediction")
    # Ridge scores are estimates, not calibrated probabilities.
    return float(d[0]-call_cost*d[1]-step_cost*d[2]), d.tolist()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def paired(a_dir, b_dir):
    a_dir, b_dir = Path(a_dir), Path(b_dir)
    a, b = [read(p/"decision.json") for p in (a_dir, b_dir)]
    if a["mode"] != "record" or b["mode"] != "branch" or a["pause"] or not b["pause"]:
        raise ValueError("Require record A and replayed branch B")
    if a["point"] != b["point"] or a["prefix_id"] != b["prefix_id"]:
        raise ValueError("Mismatched history or observable state")
    results = [read(p/"result.json") for p in (a_dir, b_dir)]
    for result in results:
        if result.get("errors") or result.get("end") in {
                "error", "time_limit", "gateway_error", "sim_error"} or result.get("step") is None:
            raise ValueError("Infrastructure error or timing-censored replay")
        if not isinstance(result["success"], bool):
            raise ValueError("Missing binary verdict")
    p = a["point"]
    return dict(task=p["task"], seed=p["seed"], x=p["x"], delta=deltas(*results))


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("manifest", help='JSON list of [record_dir, branch_dir] pairs')
    cli.add_argument("output")
    cli.add_argument("--alpha", type=float, default=5.)
    opt = cli.parse_args()
    rows = [paired(a,b) for a,b in read(opt.manifest)]
    if any(not 0 <= int(r["seed"]) <= 9 for r in rows):
        cli.error("Fit only with seeds 0..9")
    if len(set((r["task"], r["seed"]) for r in rows)) != len(rows):
        cli.error("One pair per task and seed in this teaching version")
    model = fit(rows, opt.alpha)
    Path(opt.output).write_text(json.dumps(model, indent=2))
    print("pairs", len(rows), "rescued", sum(r["delta"][0] > 0 for r in rows),
          "harmed", sum(r["delta"][0] < 0 for r in rows))
