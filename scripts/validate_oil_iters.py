"""
validate_oil_iters.py -- does the oil loop really prefer ~50 trees over the shipped 900?

The parameter sweep scored every variant on the same fixed split (train February, test
March-September). That split measures how well a setting extrapolates across seasons, which
is not the question a tuner asks, and it disagrees with the small validation week used when
the model was shipped. This script settles it with time-based validation only:

  A. expanding-origin folds inside the training month -- each fold trains on everything
     before an origin and validates on the following three days. Nothing outside February
     is touched, so there is no selection on the test period.
  B. a deployment-like check: train on February, validate on 1-7 March (the first unseen
     week), then score the survivors on 8 March - 1 September.

Selection uses the mean fold error, not the test period. The test column is reported so the
cost of the choice is visible, but it never picks the winner.

Run:  .venv/bin/python scripts/validate_oil_iters.py
"""
from __future__ import annotations

import json
import pathlib
import sys
import time
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts" / "analysis"
sys.path.insert(0, str(ROOT / "backend"))
warnings.filterwarnings("ignore")

from train import OIL_FEATURES, OIL_PARAMS, TRAIN_END, add_physics, calibrate_gain, load_windows  # noqa: E402
from physics import DEFAULT_SPEC  # noqa: E402

CANDIDATES = [50, 100, 200, 300, 500, 700, 900, 1200]
SHIPPED = 900
FOLD_DAYS = 3
MIN_TRAIN = 400          # windows (~1.4 days) before a fold is considered usable
VAL_END = "2020-03-08"   # after this the period is the untouched test set

INK = "#1d2b34"
MUTED = "#6b7a85"
GRID = "#e6eaee"
BLUE = "#2b6b8a"
AMBER = "#9a6a12"


def prepare() -> pd.DataFrame:
    w = load_windows()
    gain = calibrate_gain(w, DEFAULT_SPEC)
    w = add_physics(w, DEFAULT_SPEC, gain)
    h = pd.read_csv(ROOT / "data/health_timeseries.csv", parse_dates=["timestamp"])
    return w.merge(h[["timestamp", "phys_oil_c"]], on="timestamp", how="left")


def oil_rows(w: pd.DataFrame) -> pd.DataFrame:
    return w[w["oil_t"].notna() & w["phys_oil_c"].notna()].reset_index(drop=True)


def fit_predict(tr: pd.DataFrame, ev: pd.DataFrame, iters: int) -> np.ndarray:
    params = {**OIL_PARAMS, "max_iter": iters}
    m = HistGradientBoostingRegressor(random_state=17, **params)
    m.fit(tr[OIL_FEATURES].astype(float).assign(phys=tr["phys_oil_c"]),
          tr["oil_t"].to_numpy() - tr["phys_oil_c"].to_numpy())
    return ev["phys_oil_c"].to_numpy() + m.predict(
        ev[OIL_FEATURES].astype(float).assign(phys=ev["phys_oil_c"]))


def main() -> None:
    t0 = time.time()
    w = oil_rows(prepare())
    train_end = pd.Timestamp(TRAIN_END)

    folds = []
    origin = pd.Timestamp("2020-02-01") + pd.Timedelta(days=8)
    while origin + pd.Timedelta(days=FOLD_DAYS) <= train_end:
        tr = w[w["timestamp"] < origin]
        ev = w[(w["timestamp"] >= origin) & (w["timestamp"] < origin + pd.Timedelta(days=FOLD_DAYS))]
        if len(tr) >= MIN_TRAIN and len(ev) >= 100:
            folds.append((origin, len(tr), len(ev)))
        origin += pd.Timedelta(days=FOLD_DAYS)
    print(f"expanding-origin folds: {len(folds)}")
    for o, ntr, nev in folds:
        print(f"  {o.date()}  train {ntr:5d}  validate {nev:4d}")

    per_fold: dict[int, list[float]] = {c: [] for c in CANDIDATES}
    for o, _, _ in folds:
        tr = w[w["timestamp"] < o]
        ev = w[(w["timestamp"] >= o) & (w["timestamp"] < o + pd.Timedelta(days=FOLD_DAYS))]
        for c in CANDIDATES:
            per_fold[c].append(float(mean_absolute_error(ev["oil_t"], fit_predict(tr, ev, c))))
    mean_fold = {c: float(np.mean(v)) for c, v in per_fold.items()}

    # deployment-like check: February train, first unseen week of March as validation
    tr = w[w["timestamp"] < train_end]
    val = w[(w["timestamp"] >= train_end) & (w["timestamp"] < pd.Timestamp(VAL_END))]
    week = {c: float(mean_absolute_error(val["oil_t"], fit_predict(tr, val, c)))
            for c in CANDIDATES}

    # final scored run on the untouched remainder, reported but never used to select
    test = w[w["timestamp"] >= pd.Timestamp(VAL_END)]
    final = {}
    for c in CANDIDATES:
        pred = fit_predict(tr, test, c)
        final[c] = {"mae": round(float(mean_absolute_error(test["oil_t"], pred)), 3),
                    "r2": round(float(r2_score(test["oil_t"], pred)), 3)}

    res = {
        "folds": [{"origin": str(o.date()), "n_train": ntr, "n_val": nev} for o, ntr, nev in folds],
        "candidates": CANDIDATES,
        "mean_fold_mae": {str(k): round(v, 3) for k, v in mean_fold.items()},
        "per_fold_mae": {str(k): [round(x, 3) for x in v] for k, v in per_fold.items()},
        "march_week_mae": {str(k): round(v, 3) for k, v in week.items()},
        "test_mae_after_selection_window": {str(k): v for k, v in final.items()},
        "val_train_size": int(len(tr)),
        "val_test_size": int(len(test)),
    }
    (OUT / "oil_iters_validation.json").write_text(json.dumps(res, indent=2))

    best_fold = min(mean_fold, key=mean_fold.get)
    best_week = min(week, key=week.get)
    print("\n  iters   fold MAE   march week   test MAE   test R2")
    for c in CANDIDATES:
        mark = "  <- shipped" if c == SHIPPED else ""
        print(f"  {c:5d}   {mean_fold[c]:7.2f}   {week[c]:9.2f}   {final[c]['mae']:8.3f}"
              f"   {final[c]['r2']:6.3f}{mark}")
    print(f"\nbest by fold mean: {best_fold}   best on March week: {best_week}   "
          f"shipped: {SHIPPED}")

    # figure: one thin line per fold, mean in bold
    plt.rcParams.update({"figure.dpi": 160, "font.size": 8.5, "axes.edgecolor": GRID,
                         "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7})
    f, ax = plt.subplots(figsize=(5.8, 3.2))
    for i, (_, _, _) in enumerate(folds):
        ax.plot(CANDIDATES, [per_fold[c][i] for c in CANDIDATES], color="#c9d4db",
                linewidth=1.0, marker="o", markersize=2.5)
    ax.plot(CANDIDATES, [mean_fold[c] for c in CANDIDATES], color=AMBER, linewidth=2.0,
            marker="o", markersize=4, label="mean over folds")
    ax.axvline(SHIPPED, color=BLUE, linestyle=":", linewidth=1.2, label=f"shipped ({SHIPPED})")
    ax.set_xscale("log")
    ax.set_xticks(CANDIDATES)
    ax.set_xticklabels([str(c) for c in CANDIDATES])
    ax.set_xlabel("boosting iterations")
    ax.set_ylabel("oil MAE (°C)")
    ax.set_title("Oil loop: iterations vs time-based validation error", loc="left",
                 fontsize=9.5, fontweight="bold", color=INK)
    ax.legend(frameon=False, fontsize=7.5)
    f.tight_layout()
    f.savefig(OUT / "oil_iters_validation.png", bbox_inches="tight")
    print("wrote", OUT / "oil_iters_validation.png", f"({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
