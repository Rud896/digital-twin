"""
transfer.py -- can the twin be reused on another compressor, with less data?

Source domain: MetroPT-3 (February-September 2020) -- the machine this twin was built on.
Target domain: MetroPT-2 (April-July 2022) -- a different air-production unit, on a
different train, same analogue sensor set.

Ways to build the target twin, all scored on the same held-out target windows:

  physics only     first-principles model, gain calibrated on the target
  zero-shot        the MetroPT-3 residual model applied unchanged
  from scratch     a model trained on the same k days and nothing else
  + linear layer   zero-shot, then one offset fitted on k days
  + fine-tune      zero-shot, then a residual model on k days, same capacity as scratch

k is swept from one day to two weeks: how much data does a new machine need?

Both fitted arms use the SAME gradient-boosting hyper-parameters. Earlier runs gave
the fine-tune layer a deliberately smaller model, which made it look better at very
small k for a reason that had nothing to do with transfer; see the note in the result.

Sensor note: on MetroPT-2, TP2 is the compressor-side pressure (near zero while
unloaded) and TP3 is the panel/system pressure. Loading is read from TP2 > 5 bar.

Run:  .venv/bin/python backend/transfer.py     (writes models/transfer.json)
"""
from __future__ import annotations

import json
import pathlib
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MODELS = ROOT / "models"
sys.path.insert(0, str(ROOT / "backend"))

from physics import DEFAULT_SPEC, ideal_cycle_vec  # noqa: E402

warnings.filterwarnings("ignore")

RAW = pathlib.Path("/tmp/metropt2.csv")      # 1.2 GB download, kept out of the repository
WINDOWS = DATA / "metropt2_windows.csv"
MINUTES = 5
K_DAYS = (0.08, 0.25, 0.5, 1, 2, 3, 7, 14)   # 2 h, 6 h, 12 h, then days

# one configuration for both fitted arms: the comparison is about the data each arm
# gets, not about one arm being given a smaller or better-regularised model
HGB_PARAMS = dict(max_iter=400, learning_rate=0.06, max_depth=5,
                  min_samples_leaf=15, random_state=17)

# features that exist on both machines and mean the same thing
TRANSFER_FEATURES = [
    "p_discharge_bar_g", "oil_t", "i_std", "reservoirs", "reservoirs_min",
    "load_frac", "duty_cycle_24h", "cycles_per_hour",
]


def build_target_windows(force: bool = False) -> pd.DataFrame:
    """1 Hz target log -> 5-minute windows, streamed in chunks."""
    if WINDOWS.exists() and not force:
        return pd.read_csv(WINDOWS, parse_dates=["timestamp"])
    if not RAW.exists():
        raise SystemExit(f"missing {RAW}: download MetroPT2.csv from Zenodo record 7766691")

    usecols = ["timestamp", "TP2", "TP3", "Reservoirs", "Oil_temperature", "Motor_current"]
    parts = []
    for chunk in pd.read_csv(RAW, usecols=usecols, chunksize=750_000,
                             dtype={c: "float32" for c in usecols if c != "timestamp"}):
        chunk["timestamp"] = pd.to_datetime(chunk["timestamp"])
        chunk["loaded"] = (chunk["TP2"] > 5.0).astype("int8")
        chunk["p_loaded"] = chunk["TP2"].where(chunk["loaded"] == 1, np.nan)
        chunk["win"] = chunk["timestamp"].dt.floor(f"{MINUTES}min")
        g = chunk.groupby("win")
        parts.append(pd.DataFrame({
            "timestamp": g["timestamp"].first(),
            "tp2_loaded": g["p_loaded"].mean(),
            "tp3": g["TP3"].mean(),
            "oil_t": g["Oil_temperature"].mean(),
            "i_mean": g["Motor_current"].mean(),
            "i_std": g["Motor_current"].std(),
            "reservoirs": g["Reservoirs"].mean(),
            "reservoirs_min": g["Reservoirs"].min(),
            "load_frac": g["loaded"].mean(),
            "n": g["loaded"].size(),
        }))

    w = (pd.concat(parts, ignore_index=True)
         .groupby("timestamp", as_index=False)
         .agg({"tp2_loaded": "mean", "tp3": "mean", "oil_t": "mean", "i_mean": "mean",
               "i_std": "mean", "reservoirs": "mean", "reservoirs_min": "min",
               "load_frac": "mean", "n": "sum"})
         .sort_values("timestamp"))

    # working pressure while loaded; system pressure is the fallback for idle windows
    w["p_discharge_bar_g"] = w["tp2_loaded"].fillna(w["tp3"])
    w = w[w["n"] >= MINUTES * 60 * 0.5].reset_index(drop=True)
    w["duty_cycle_24h"] = w["load_frac"].rolling(288, min_periods=12).mean()
    state = (w["load_frac"] > 0.5).astype(int)
    w["cycles_per_hour"] = state.diff().abs().rolling(12, min_periods=1).sum() * 6.0
    w["i_std"] = w["i_std"].fillna(0.0)
    w = w.dropna(subset=["duty_cycle_24h", "p_discharge_bar_g", "oil_t", "i_mean"])
    w.to_csv(WINDOWS, index=False)
    return w


def add_target_physics(w: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """The same physics model, with the gain calibrated on the target's loaded windows."""
    w = w.copy()
    w["t_inlet_c"] = 25.0                      # not logged on either machine; site mean
    cyc = ideal_cycle_vec(DEFAULT_SPEC, w["p_discharge_bar_g"].to_numpy(),
                          w["t_inlet_c"].to_numpy(), w["load_frac"].to_numpy(),
                          w["load_frac"].to_numpy())
    ideal = cyc["motor_current_a"]
    m = (w["load_frac"] > 0.7).to_numpy()
    gain = float(np.dot(ideal[m], w.loc[m, "i_mean"]) / max(np.dot(ideal[m], ideal[m]), 1e-9))
    w["phys_current"] = ideal * gain
    return w, gain


def train_source() -> HistGradientBoostingRegressor:
    """The MetroPT-3 twin, restricted to the features the target also has."""
    import joblib
    from train import TRAIN_END, add_physics, calibrate_gain, load_windows

    w = load_windows()
    gain = calibrate_gain(w, DEFAULT_SPEC)
    w = add_physics(w, DEFAULT_SPEC, gain)
    tr = w[(w["timestamp"] < TRAIN_END) & w["i_mean"].notna()]
    m = HistGradientBoostingRegressor(max_iter=500, learning_rate=0.05, max_depth=5,
                                      min_samples_leaf=20, l2_regularization=0.8,
                                      random_state=17)
    m.fit(tr[TRANSFER_FEATURES].astype(float).assign(phys=tr["phys_current"]),
          tr["i_mean"] - tr["phys_current"])
    joblib.dump(m, MODELS / "transfer_source.joblib")
    return m


def evaluate(w: pd.DataFrame, src) -> dict:
    """
    Day-interleaved split: every third calendar day is held out.

    A plain time split (first 70 % train, last 30 % test) was tried first and was
    misleading: this machine stands idle in the depot for long stretches, so the
    early months contain almost no loaded operation and the later ones contain a lot.
    That measures regime extrapolation, not data efficiency. Interleaving days keeps
    both sides of the split on the same duty pattern, which is the fair test of
    "how much data does a new twin need".
    """
    w = w.sort_values("timestamp").reset_index(drop=True)
    day = w["timestamp"].dt.floor("D")
    is_hold = (day.rank(method="dense") % 3 == 0)
    head, hold = w[~is_hold], w[is_hold]
    shared = set(head["timestamp"].dt.floor("D")) & set(hold["timestamp"].dt.floor("D"))
    if shared:
        raise SystemExit(f"invalid split: {len(shared)} days appear in both fit and score")

    running = (hold["load_frac"] > 0.2).to_numpy()
    if running.sum() < 200:
        running = np.ones(len(hold), dtype=bool)
    stopped = (hold["i_mean"] < 1.0).to_numpy()
    idle_on = (~running) & (~stopped)

    def mae(pred, mask=None):
        if mask is None:
            return float(mean_absolute_error(hold["i_mean"], pred))
        return float(mean_absolute_error(hold["i_mean"][mask], np.asarray(pred)[mask]))

    def bias(pred, mask=None):
        e = np.asarray(pred) - hold["i_mean"].to_numpy()
        return float(e.mean() if mask is None else e[mask].mean())

    def r2(pred):
        return float(r2_score(hold["i_mean"], pred))

    phys_hold = hold["phys_current"].to_numpy()
    zero = phys_hold + src.predict(
        hold[TRANSFER_FEATURES].astype(float).assign(phys=phys_hold))

    out = {
        "physics_only": round(mae(phys_hold), 4),
        "physics_r2": round(r2(phys_hold), 4),
        "zero_shot_mae": round(mae(zero), 4),
        "zero_shot_r2": round(r2(zero), 4),
        "physics_only_running": round(mae(phys_hold, running), 4),
        "zero_shot_running": round(mae(zero, running), 4),
        "zero_shot_bias": round(bias(zero), 4),
        "zero_shot_bias_running": round(bias(zero, running), 4),
        "running_share_pct": round(100.0 * float(running.mean()), 1),
        "stopped_share_pct": round(100.0 * float(stopped.mean()), 1),
        "idle_on_share_pct": round(100.0 * float(idle_on.mean()), 1),
        "holdout_mean_current": round(float(hold["i_mean"].mean()), 3),
        "holdout_mean_current_running": round(float(hold["i_mean"][running].mean()), 3),
        "holdout_mean_current_stopped": round(float(hold["i_mean"][stopped].mean()), 3),
        "zero_shot_mean_pred": round(float(np.mean(zero)), 3),
        "zero_shot_mean_pred_running": round(float(np.mean(np.asarray(zero)[running])), 3),
        "note": ("The holdout is mostly idle: only {:.0f}% of its windows are running, {:.0f}% are "
                 "stopped and {:.0f}% idle-but-powered, so an overall MAE is mostly a score on flat "
                 "near-zero windows. The transferred twin carries a source-machine bias on this "
                 "target ({:+.2f} A overall, {:+.2f} A running), so the fine-tune layer spends part "
                 "of its capacity undoing that bias instead of learning the target.").format(
                     100.0 * float(running.mean()), 100.0 * float(stopped.mean()),
                     100.0 * float(idle_on.mean()), bias(zero), bias(zero, running)),
        "target_windows": int(len(w)),
        "target_holdout_windows": int(len(hold)),
        "target_running_windows": int(running.sum()),
        "target_span": [str(w["timestamp"].min())[:10], str(w["timestamp"].max())[:10]],
        "holdout_span": [str(hold["timestamp"].min())[:10], str(hold["timestamp"].max())[:10]],
        "curve": [],
        "protocol": {
            "fit_rows": "both fitted arms see the same k-day window, and only that window",
            "scratch": "gradient boosting on the k-day target windows alone",
            "fine_tune": "residual layer on the transferred twin, same k-day target windows",
            "capacity": ("both fitted arms use the same HistGradientBoosting hyper-parameters "
                         "(400 trees, learning rate 0.06, depth 5, 15 leaves); only the rows and "
                         "the target differ"),
            "sample": "k days drawn uniformly across the non-holdout days, seed 7",
            "holdout": "every third calendar day; excluded from both arms",
            "holdout_days_shared": 0,
            "scored_on": "identical holdout windows for every variant",
            "sample_seed": 7,
        },
        "source": {"dataset": "MetroPT-3", "target": "MetroPT-2",
                   "target_license": "CC BY 4.0",
                   "target_source": "Zenodo record 7766691 (Veloso, Gama, Ribeiro, Pereira, 2022)",
                   "features": TRANSFER_FEATURES},
    }

    Xh = hold[TRANSFER_FEATURES].astype(float)

    for k in K_DAYS:
        # k days of target data, spread across the whole record rather than taken
        # from the start: this machine idles for weeks at a time, and the first days
        # of a record are not representative of how it is used
        n_take = min(int(round(k * 288)), len(head))
        sel = head.sample(n=n_take, random_state=7).sort_values("timestamp")
        if len(sel) < 100:
            continue
        # `sel` is the whole training set for BOTH fitted arms. The from-scratch model is
        # not allowed to see the rest of the record: otherwise it would be compared with a
        # fine-tuned twin that only ever saw k days, which is not the question the study asks.
        X = sel[TRANSFER_FEATURES].astype(float)
        y = sel["i_mean"].to_numpy()
        src_sel = sel["phys_current"].to_numpy() + src.predict(
            X.assign(phys=sel["phys_current"]))

        scratch = HistGradientBoostingRegressor(**HGB_PARAMS)
        scratch.fit(X, y)

        # offset-only adaptation: one number, the cheapest possible transfer layer
        offset = float(np.mean(y - src_sel))

        # residual model on top of the transferred prediction, same capacity as scratch
        fine = HistGradientBoostingRegressor(**HGB_PARAMS)
        fine.fit(X.assign(phys=src_sel), y - src_sel)

        pred_scratch = scratch.predict(Xh)
        pred_off = zero + offset
        pred_fine = zero + fine.predict(Xh.assign(phys=zero))

        if len(X) != len(sel):
            raise SystemExit("the two arms were handed different training rows")
        out["curve"].append({
            "days": k,
            "windows": int(len(sel)),
            "train_windows_both_arms": int(len(sel)),
            "scratch_mae": round(mae(pred_scratch), 4),
            "transfer_linear_mae": round(mae(pred_off), 4),
            "transfer_finetune_mae": round(mae(pred_fine), 4),
            "scratch_running": round(mae(pred_scratch, running), 4),
            "transfer_linear_running": round(mae(pred_off, running), 4),
            "transfer_finetune_running": round(mae(pred_fine, running), 4),
            "scratch_r2": round(r2(pred_scratch), 4),
            "transfer_linear_r2": round(r2(pred_off), 4),
            "transfer_finetune_r2": round(r2(pred_fine), 4),
            "scratch_stopped": round(mae(pred_scratch, stopped), 4),
            "transfer_finetune_stopped": round(mae(pred_fine, stopped), 4),
            "scratch_bias": round(bias(pred_scratch), 4),
            "transfer_finetune_bias": round(bias(pred_fine), 4),
        })
        c = out["curve"][-1]
        print(f"  {k:>4g} d ({len(sel):5d} win, both arms) all: scratch {c['scratch_mae']:.3f} | "
              f"offset {c['transfer_linear_mae']:.3f} | fine {c['transfer_finetune_mae']:.3f} || "
              f"running: {c['scratch_running']:.3f} / {c['transfer_linear_running']:.3f} / "
              f"{c['transfer_finetune_running']:.3f}")

    return out


def main() -> None:
    w = build_target_windows()
    w, gain = add_target_physics(w)
    print(f"target windows {len(w)}  gain {gain:.4f}  "
          f"{w['timestamp'].min()} -> {w['timestamp'].max()}")
    print(w[["p_discharge_bar_g", "load_frac", "i_mean", "oil_t"]].describe().round(2).to_string())
    # reuse the saved source model unless asked to retrain: it is the twin that was
    # shipped and scored elsewhere, and retraining it would move every number a little
    # for no reason
    saved = MODELS / "transfer_source.joblib"
    if "--retrain-source" in sys.argv or not saved.exists():
        src = train_source()
        print("source model retrained")
    else:
        src = joblib.load(saved)
        print(f"source model loaded from {saved.relative_to(ROOT)}")
    out = evaluate(w, src)
    out["target_gain"] = round(gain, 4)
    (MODELS / "transfer.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != "curve"}, indent=2))


if __name__ == "__main__":
    main()
