"""
sweep.py -- how tuning choices move the twin's held-out error.

Each sweep retrains the residual model with one setting changed and scores the same
held-out months, so the curves are directly comparable. Numbers land in
artifacts/analysis/sweep_results.json; the figures are rendered from that file by
scripts/plot_sweeps.py, so they can be restyled without refitting ~90 models.

Run:  .venv/bin/python scripts/sweep.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import warnings

import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts" / "analysis"
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "backend"))
warnings.filterwarnings("ignore")

from train import (CURRENT_PARAMS, FEATURES, OIL_FEATURES, OIL_PARAMS,  # noqa: E402
                  TRAIN_END, add_physics, calibrate_gain, load_windows)
from physics import DEFAULT_SPEC  # noqa: E402

SPLITS = ["2020-02-10", "2020-02-17", "2020-02-24", "2020-03-01", "2020-03-15",
          "2020-04-01", "2020-05-01", "2020-06-01"]


def prepare() -> pd.DataFrame:
    w = load_windows()
    gain = calibrate_gain(w, DEFAULT_SPEC)
    w = add_physics(w, DEFAULT_SPEC, gain)
    # the oil baseline comes from the saved twin so the sweep does not re-identify it
    h = pd.read_csv(ROOT / "data/health_timeseries.csv", parse_dates=["timestamp"])
    return w.merge(h[["timestamp", "phys_oil_c"]], on="timestamp", how="left")


def score(w, target, phys, feats, params, split=TRAIN_END, train_frac=1.0) -> float:
    mask = w[target].notna() & w[phys].notna()
    tr = w[mask & (w["timestamp"] < split)]
    te = w[mask & (w["timestamp"] >= split)]
    if train_frac < 1.0:
        tr = tr.iloc[: max(int(len(tr) * train_frac), 50)]
    m = HistGradientBoostingRegressor(random_state=17, **params)
    m.fit(tr[feats].astype(float).assign(phys=tr[phys]), tr[target] - tr[phys])
    pred = te[phys].to_numpy() + m.predict(te[feats].astype(float).assign(phys=te[phys]))
    return float(mean_absolute_error(te[target], pred))


def main() -> None:
    w = prepare()
    res: dict = {}

    cur = dict(target="i_mean", phys="phys_current", feats=FEATURES, params=CURRENT_PARAMS)
    oil = dict(target="oil_t", phys="phys_oil_c", feats=OIL_FEATURES, params=OIL_PARAMS)

    def run(name: str, values: list, build_cur, build_oil, key: str = "values") -> None:
        print(f"sweeping {name} ...")
        cs, os_ = [], []
        for v in values:
            cs.append(score(w, **{**cur, "params": build_cur(v)}))
            os_.append(score(w, **{**oil, "params": build_oil(v)}))
        res[name] = {key: values, "current_mae": [round(x, 4) for x in cs],
                     "oil_mae": [round(x, 3) for x in os_]}

    # split_date varies the split itself, not the params, so it does not use run()
    cs, os_ = [], []
    print("sweeping split_date ...")
    for s in SPLITS:
        cs.append(score(w, **cur, split=s))
        os_.append(score(w, **oil, split=s))
    res["split_date"] = {"dates": SPLITS, "current_mae": [round(x, 4) for x in cs],
                         "oil_mae": [round(x, 3) for x in os_]}

    run("max_depth", [2, 3, 4, 5, 6, 7, 8, 10],
        lambda v: {**CURRENT_PARAMS, "max_depth": v},
        lambda v: {**OIL_PARAMS, "max_depth": v})
    run("learning_rate", [0.02, 0.03, 0.045, 0.06, 0.08, 0.12, 0.2],
        lambda v: {**CURRENT_PARAMS, "learning_rate": v},
        lambda v: {**OIL_PARAMS, "learning_rate": v})
    run("max_iter", [50, 100, 200, 300, 500, 700, 900, 1200],
        lambda v: {**CURRENT_PARAMS, "max_iter": v},
        lambda v: {**OIL_PARAMS, "max_iter": v})
    run("l2", [0.0, 0.1, 0.3, 0.8, 1.5, 3.0],
        lambda v: {**CURRENT_PARAMS, "l2_regularization": v},
        lambda v: {**OIL_PARAMS, "l2_regularization": v})

    print("sweeping train_fraction ...")
    fracs = [0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 0.85, 1.0]
    cf = [score(w, **cur, train_frac=f) for f in fracs]
    of = [score(w, **oil, train_frac=f) for f in fracs]
    res["train_fraction"] = {"values": fracs, "current_mae": [round(x, 4) for x in cf],
                             "oil_mae": [round(x, 3) for x in of]}

    (OUT / "sweep_results.json").write_text(json.dumps(res, indent=2))
    print("\nbest by held-out MAE")
    for k in ("max_depth", "learning_rate", "max_iter", "l2", "train_fraction"):
        b = res[k]
        bc = b["values"][b["current_mae"].index(min(b["current_mae"]))]
        bo = b["values"][b["oil_mae"].index(min(b["oil_mae"]))]
        print(f"  {k:<15} current {min(b['current_mae']):.4f} at {bc}"
              f"   oil {min(b['oil_mae']):.3f} at {bo}")
    print("these are fixed-split scores; see scripts/validate_oil_iters.py before acting on them")

    try:
        from plot_sweeps import main as render_figures
        render_figures()
    except Exception as e:      # plotting is optional; the JSON above is the result
        print("figure rendering skipped:", e)


if __name__ == "__main__":
    main()
