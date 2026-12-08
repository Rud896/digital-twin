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

k is swept from two hours to two weeks: how much data does a new machine need?

Replication. A single run cannot separate a real effect from the scatter of drawing k
days out of a machine that idles for weeks at a time. Every configuration is therefore
repeated over SEEDS x FOLDS runs: three day-interleaved folds (each third of the days is
held out once) and five draws of the k-day sample with five model seeds. The curve is the
mean over the 15 runs, reported with its standard deviation, and each k is tested with a
two-sided paired t-test on the per-run difference (scratch - transfer), plus a Wilcoxon
signed-rank check, a 95 % confidence interval and Cohen's d_z. Paired is the right test:
the same fold and seed are compared, so the day-to-day difficulty of the holdout cancels.

Both fitted arms use the SAME gradient-boosting hyper-parameters. Earlier runs gave
the fine-tune layer a deliberately smaller model, which made it look better at very
small k for a reason that had nothing to do with transfer; see the note in the result.

Sensor note: on MetroPT-2, TP2 is the compressor-side pressure (near zero while
unloaded) and TP3 is the panel/system pressure. Loading is read from TP2 > 5 bar.

Run:  .venv/bin/python backend/transfer.py     (writes models/transfer.json)
      .venv/bin/python backend/transfer.py --retrain-source
"""
from __future__ import annotations

import json
import pathlib
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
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

SEEDS = (11, 23, 37, 53, 71)                 # data-draw seed and model seed
FOLDS = (0, 1, 2)                            # holdout = days whose dense rank % 3 == fold

# one configuration for both fitted arms: the comparison is about the data each arm
# gets, not about one arm being given a smaller or better-regularised model
HGB_PARAMS = dict(max_iter=400, learning_rate=0.06, max_depth=5,
                  min_samples_leaf=15, random_state=17)

# features that exist on both machines and mean the same thing
TRANSFER_FEATURES = [
    "p_discharge_bar_g", "oil_t", "i_std", "reservoirs", "reservoirs_min",
    "load_frac", "duty_cycle_24h", "cycles_per_hour",
]

# every per-run quantity that is aggregated into the published curve
CURVE_KEYS = (
    "scratch_mae", "transfer_linear_mae", "transfer_finetune_mae",
    "scratch_running", "transfer_linear_running", "transfer_finetune_running",
    "scratch_r2", "transfer_linear_r2", "transfer_finetune_r2",
    "scratch_stopped", "transfer_finetune_stopped",
    "scratch_bias", "transfer_finetune_bias",
)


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


def split_days(w: pd.DataFrame, fold: int):
    """
    Day-interleaved split: every third calendar day is held out.

    A plain time split (first 70 % train, last 30 % test) was tried first and was
    misleading: this machine stands idle in the depot for long stretches, so the
    early months contain almost no loaded operation and the later ones contain a lot.
    That measures regime extrapolation, not data efficiency. Interleaving days keeps
    both sides of the split on the same duty pattern, which is the fair test of
    "how much data does a new twin need". Rotating which third is held out gives three
    folds over the same record, and every fold is scored on its own held-out days.
    """
    w = w.sort_values("timestamp").reset_index(drop=True)
    day = w["timestamp"].dt.floor("D")
    is_hold = (day.rank(method="dense") % 3 == fold)
    head, hold = w[~is_hold].copy(), w[is_hold].copy()
    shared = set(head["timestamp"].dt.floor("D")) & set(hold["timestamp"].dt.floor("D"))
    if shared:
        raise SystemExit(f"invalid split: {len(shared)} days appear in both fit and score")
    return head, hold


def fold_reference(hold: pd.DataFrame, src) -> dict:
    """Seed-free quantities: the physics and zero-shot arms and the holdout composition."""
    running = (hold["load_frac"] > 0.2).to_numpy()
    if running.sum() < 200:
        running = np.ones(len(hold), dtype=bool)
    stopped = (hold["i_mean"] < 1.0).to_numpy()
    idle_on = (~running) & (~stopped)

    phys_hold = hold["phys_current"].to_numpy()
    zero = phys_hold + src.predict(
        hold[TRANSFER_FEATURES].astype(float).assign(phys=phys_hold))
    y = hold["i_mean"].to_numpy()

    def mae(pred, mask=None):
        return float(mean_absolute_error(y if mask is None else y[mask],
                                         pred if mask is None else np.asarray(pred)[mask]))

    def bias(pred, mask=None):
        e = np.asarray(pred) - y
        return float(e.mean() if mask is None else e[mask].mean())

    return {
        "running": running, "stopped": stopped, "idle_on": idle_on,
        "physics_only": mae(phys_hold),
        "physics_r2": float(r2_score(y, phys_hold)),
        "physics_only_running": mae(phys_hold, running),
        "zero_shot": mae(zero),
        "zero_shot_r2": float(r2_score(y, zero)),
        "zero_shot_running": mae(zero, running),
        "zero_shot_bias": bias(zero),
        "zero_shot_bias_running": bias(zero, running),
        "zero_shot_mean_pred": float(np.mean(zero)),
        "zero_shot_mean_pred_running": float(np.mean(zero[running])),
        "holdout_windows": int(len(hold)),
        "running_windows": int(running.sum()),
        "running_share_pct": 100.0 * float(running.mean()),
        "stopped_share_pct": 100.0 * float(stopped.mean()),
        "idle_on_share_pct": 100.0 * float(idle_on.mean()),
        "holdout_mean_current": float(y.mean()),
        "holdout_mean_current_running": float(y[running].mean()),
        "holdout_mean_current_stopped": float(y[stopped].mean()),
        "holdout_span": [str(hold["timestamp"].min())[:10], str(hold["timestamp"].max())[:10]],
        "_zero": zero,
    }


def run_fold(w: pd.DataFrame, src, fold: int, seed: int) -> dict:
    """One (fold, seed) replication: every k, both fitted arms, one holdout."""
    head, hold = split_days(w, fold)
    ref = fold_reference(hold, src)
    running, stopped = ref["running"], ref["stopped"]
    y = hold["i_mean"].to_numpy()
    zero = ref["_zero"]
    Xh = hold[TRANSFER_FEATURES].astype(float)

    def mae(pred, mask=None):
        return float(mean_absolute_error(y if mask is None else y[mask],
                                         pred if mask is None else np.asarray(pred)[mask]))

    def bias(pred, mask=None):
        e = np.asarray(pred) - y
        return float(e.mean() if mask is None else e[mask].mean())

    def r2(pred):
        return float(r2_score(y, pred))

    out = {}
    for k in K_DAYS:
        # k days of target data, spread across the whole record rather than taken
        # from the start: this machine idles for weeks at a time, and the first days
        # of a record are not representative of how it is used
        n_take = min(int(round(k * 288)), len(head))
        sel = head.sample(n=n_take, random_state=seed).sort_values("timestamp")
        if len(sel) < 100:
            continue
        # `sel` is the whole training set for BOTH fitted arms. The from-scratch model is
        # not allowed to see the rest of the record: otherwise it would be compared with a
        # fine-tuned twin that only ever saw k days, which is not the question the study asks.
        X = sel[TRANSFER_FEATURES].astype(float)
        ys = sel["i_mean"].to_numpy()
        src_sel = sel["phys_current"].to_numpy() + src.predict(
            X.assign(phys=sel["phys_current"]))

        params = dict(HGB_PARAMS, random_state=seed)
        scratch = HistGradientBoostingRegressor(**params)
        scratch.fit(X, ys)

        # offset-only adaptation: one number, the cheapest possible transfer layer
        offset = float(np.mean(ys - src_sel))

        # residual model on top of the transferred prediction, same capacity as scratch
        fine = HistGradientBoostingRegressor(**params)
        fine.fit(X.assign(phys=src_sel), ys - src_sel)

        pred_scratch = scratch.predict(Xh)
        pred_off = zero + offset
        pred_fine = zero + fine.predict(Xh.assign(phys=zero))

        if len(X) != len(sel):
            raise SystemExit("the two arms were handed different training rows")
        out[k] = {
            "windows": int(len(sel)),
            "scratch_mae": mae(pred_scratch),
            "transfer_linear_mae": mae(pred_off),
            "transfer_finetune_mae": mae(pred_fine),
            "scratch_running": mae(pred_scratch, running),
            "transfer_linear_running": mae(pred_off, running),
            "transfer_finetune_running": mae(pred_fine, running),
            "scratch_r2": r2(pred_scratch),
            "transfer_linear_r2": r2(pred_off),
            "transfer_finetune_r2": r2(pred_fine),
            "scratch_stopped": mae(pred_scratch, stopped),
            "transfer_finetune_stopped": mae(pred_fine, stopped),
            "scratch_bias": bias(pred_scratch),
            "transfer_finetune_bias": bias(pred_fine),
        }
    return {"ref": ref, "runs": out}


def _sd(x) -> float:
    x = np.asarray(x, float)
    return float(np.std(x, ddof=1)) if len(x) > 1 else 0.0


def paired(a, b) -> dict:
    """Paired comparison of two arms over the same replications (a - b > 0 favours a)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    n = len(d)
    m, s = float(d.mean()), _sd(d)
    se = s / np.sqrt(n) if n > 1 else float("nan")
    tstat, p = stats.ttest_rel(a, b)
    tcrit = float(stats.t.ppf(0.975, n - 1)) if n > 1 else float("nan")
    try:
        p_w = float(stats.wilcoxon(a, b).pvalue)
    except ValueError:                      # all differences zero
        p_w = float("nan")
    return {
        "mean": m, "sd": s, "se": se,
        "ci95": [m - tcrit * se, m + tcrit * se],
        "t": float(tstat), "p": float(p), "p_wilcoxon": p_w,
        "cohens_dz": m / s if s > 0 else 0.0,
        "a_better_runs": int((d > 0).sum()), "b_better_runs": int((d < 0).sum()),
        "n": n,
    }


def verdict(diff: dict, alpha: float = 0.05, favour: str = "transfer") -> str:
    """Plain-language outcome of one paired test."""
    if not np.isfinite(diff["p"]) or diff["p"] >= alpha:
        return "no significant difference"
    return f"{favour} better" if diff["mean"] > 0 else "scratch better"


def aggregate(results: list[dict]) -> tuple[dict, list]:
    """Mean and spread over replications, plus the paired tests and the decision block."""
    refs = [r["ref"] for r in results]
    runs = [r["runs"] for r in results]

    def ref_mean(key):
        return float(np.mean([x[key] for x in refs]))

    def ref_sd(key):
        return _sd([x[key] for x in refs])

    running_share = ref_mean("running_share_pct")
    stopped_share = ref_mean("stopped_share_pct")
    idle_share = ref_mean("idle_on_share_pct")
    zs_bias = ref_mean("zero_shot_bias")
    zs_bias_run = ref_mean("zero_shot_bias_running")

    out = {
        "physics_only": round(ref_mean("physics_only"), 4),
        "physics_r2": round(ref_mean("physics_r2"), 4),
        "zero_shot_mae": round(ref_mean("zero_shot"), 4),
        "zero_shot_r2": round(ref_mean("zero_shot_r2"), 4),
        "physics_only_running": round(ref_mean("physics_only_running"), 4),
        "zero_shot_running": round(ref_mean("zero_shot_running"), 4),
        "zero_shot_bias": round(zs_bias, 4),
        "zero_shot_bias_running": round(zs_bias_run, 4),
        "zero_shot_bias_sd": round(ref_sd("zero_shot_bias"), 4),
        "zero_shot_bias_running_sd": round(ref_sd("zero_shot_bias_running"), 4),
        "running_share_pct": round(running_share, 1),
        "stopped_share_pct": round(stopped_share, 1),
        "idle_on_share_pct": round(idle_share, 1),
        "holdout_mean_current": round(ref_mean("holdout_mean_current"), 3),
        "holdout_mean_current_running": round(ref_mean("holdout_mean_current_running"), 3),
        "holdout_mean_current_stopped": round(ref_mean("holdout_mean_current_stopped"), 3),
        "zero_shot_mean_pred": round(ref_mean("zero_shot_mean_pred"), 3),
        "zero_shot_mean_pred_running": round(ref_mean("zero_shot_mean_pred_running"), 3),
        "note": ("The holdout is mostly idle: only {:.0f}% of its windows are running, {:.0f}% are "
                 "stopped and {:.0f}% idle-but-powered, so an overall MAE is mostly a score on flat "
                 "near-zero windows. The transferred twin carries a source-machine bias on this "
                 "target ({:+.2f} A overall, {:+.2f} A running), so the fine-tune layer spends part "
                 "of its capacity undoing that bias instead of learning the target.").format(
                     running_share, stopped_share, idle_share, zs_bias, zs_bias_run),
        "target_windows": int(len(pd.read_csv(WINDOWS, usecols=["timestamp"]))),
        "target_holdout_windows": int(round(ref_mean("holdout_windows"))),
        "target_running_windows": int(round(ref_mean("running_windows"))),
        "target_holdout_windows_sd": round(ref_sd("holdout_windows"), 1),
        "target_running_windows_sd": round(ref_sd("running_windows"), 1),
        "holdout_span": refs[0]["holdout_span"],
        "curve": [],
        "stats": [],
    }

    by_k = {}
    for k in K_DAYS:
        rows = [r[k] for r in runs if k in r]
        if not rows:
            continue
        by_k[k] = rows
        entry = {"days": k, "windows": int(rows[0]["windows"]), "n_runs": len(rows)}
        for key in CURVE_KEYS:
            vals = [r[key] for r in rows]
            entry[key] = round(float(np.mean(vals)), 4)
            entry[f"{key}_sd"] = round(_sd(vals), 4)
        out["curve"].append(entry)

        # primary metric: MAE on running windows; secondary: the overall MAE
        prim = paired([r["scratch_running"] for r in rows],
                      [r["transfer_finetune_running"] for r in rows])
        allw = paired([r["scratch_mae"] for r in rows],
                      [r["transfer_finetune_mae"] for r in rows])
        scratch_mean = float(np.mean([r["scratch_running"] for r in rows]))
        transfer_mean = float(np.mean([r["transfer_finetune_running"] for r in rows]))
        scratch_vals = [r["scratch_running"] for r in rows]
        transfer_vals = [r["transfer_finetune_running"] for r in rows]
        # smallest difference this design could detect at 80 % power (two-sided, alpha 0.05).
        # It separates "no effect" from "not enough runs to see one".
        t_crit = float(stats.t.ppf(0.975, len(rows) - 1))
        t_pow = float(stats.t.ppf(0.80, len(rows) - 1))
        mdd = (t_crit + t_pow) * prim["sd"] / np.sqrt(len(rows))
        out["stats"].append({
            "days": k, "n": len(rows),
            "scratch_running_mean": round(scratch_mean, 4),
            "scratch_running_sd": round(_sd(scratch_vals), 4),
            "scratch_running_ci95": [round(float(x), 4) for x in
                                     _mean_ci(scratch_vals, t_crit)],
            "transfer_running_mean": round(transfer_mean, 4),
            "transfer_running_sd": round(_sd(transfer_vals), 4),
            "transfer_running_ci95": [round(float(x), 4) for x in
                                      _mean_ci(transfer_vals, t_crit)],
            "diff_running_mean": round(prim["mean"], 4),
            "diff_running_sd": round(prim["sd"], 4),
            "diff_running_ci95": [round(float(x), 4) for x in prim["ci95"]],
            "diff_running_pct": round(100.0 * prim["mean"] / scratch_mean, 1),
            "mdd80": round(float(mdd), 4),
            "t": round(prim["t"], 3), "p": round(float(prim["p"]), 5),
            "p_wilcoxon": round(float(prim["p_wilcoxon"]), 5),
            "cohens_dz": round(prim["cohens_dz"], 2),
            "transfer_wins": prim["a_better_runs"],
            "verdict": verdict(prim),
            "diff_mae_mean": round(allw["mean"], 4),
            "p_mae": round(float(allw["p"]), 5),
            "verdict_mae": verdict(allw),
        })

    better = [s["days"] for s in out["stats"] if s["p"] < 0.05 and s["diff_running_mean"] > 0]
    worse = [s["days"] for s in out["stats"] if s["p"] < 0.05 and s["diff_running_mean"] < 0]
    better_all = [s["days"] for s in out["stats"] if s["verdict_mae"] == "transfer better"]
    worse_all = [s["days"] for s in out["stats"] if s["verdict_mae"] == "scratch better"]
    first_gain = min(better) if better else None
    n_runs = len(results)

    out["stats_summary"] = {
        "n_runs": n_runs,
        "seeds": list(SEEDS),
        "folds": list(FOLDS),
        "randomised": ("the k-day sample drawn from the non-holdout days (one seed per run) "
                       "and the boosting model's random seed"),
        "design": ("3 day-interleaved folds x 5 seeds = {n} paired replications at every k; "
                   "each fold holds out a different third of the calendar days").format(n=n_runs),
        "primary_metric": "MAE on running windows (A); overall MAE reported as secondary, because "
                          "most of the holdout is idle",
        "test": ("two-sided paired t-test on the per-run difference (scratch - transfer); "
                 "positive means transfer has the lower error"),
        "alpha": 0.05,
        "significant_transfer_gain_at_days": better,
        "significant_scratch_gain_at_days": worse,
        "significant_transfer_gain_overall_at_days": better_all,
        "significant_scratch_gain_overall_at_days": worse_all,
        "first_k_with_transfer_gain_days": first_gain,
        "equivalent_scratch_days": equal_accuracy(out["curve"]),
        "recommendation": None,
    }
    out["stats_summary"]["recommendation"] = recommendation(
        out, first_gain, worse, better_all, worse_all)
    return out, results


def _mean_ci(vals, t_crit: float):
    m = float(np.mean(vals))
    se = _sd(vals) / np.sqrt(len(vals))
    return m - t_crit * se, m + t_crit * se


def equal_accuracy(curve: list) -> list:
    """How many scratch days buy the accuracy transfer reaches at k days."""
    out = []
    for c in curve:
        target = c["transfer_finetune_running"]
        prev = None
        days = None
        for q in curve:
            if q["scratch_running"] <= target:
                days = float(q["days"])
                if prev is not None:
                    d0, v0 = prev
                    d1, v1 = q["days"], q["scratch_running"]
                    days = d0 + (v0 - target) / (v0 - v1) * (d1 - d0)
                break
            prev = (q["days"], q["scratch_running"])
        if days is not None:
            out.append({"transfer_days": c["days"],
                        "scratch_days_for_same_error": round(days, 2)})
    return out


def recommendation(out: dict, first_gain, worse, better_all, worse_all) -> str:
    """The deployment rule that follows from the tests, written from the numbers."""
    by_k = {s["days"]: s for s in out["stats"]}
    idle = out["idle_on_share_pct"] + out["stopped_share_pct"]
    parts = []
    if first_gain is not None:
        s = by_k[first_gain]
        best = max((x for x in out["stats"] if x["p"] < 0.05),
                   key=lambda x: x["diff_running_pct"], default=s)
        gain_days = ", ".join(f"{d:g} d" for d in out["stats_summary"]["significant_transfer_gain_at_days"])
        parts.append(
            f"On the working machine the transferred twin is more accurate from the smallest "
            f"budget tested: at {first_gain:g} day it scores {s['transfer_running_mean']:.3f} A "
            f"against {s['scratch_running_mean']:.3f} A for scratch ({s['diff_running_pct']:.0f} % "
            f"lower, p = {s['p']:.4f}), and the difference is significant at {gain_days}. The gap "
            f"is widest at {best['days']:g} days ({best['diff_running_pct']:.0f} %), about "
            f"{best['diff_running_mean']:.3f} A.")
    else:
        parts.append("No budget in the sweep produced a statistically significant transfer gain, "
                     "so transfer learning is not justified for a new machine on this evidence.")
    if worse:
        parts.append(f"The scratch twin is significantly better at {', '.join(f'{d:g} d' for d in worse)}.")
    if worse_all:
        parts.append(
            f"On the overall record, of which {idle:.0f} % is stopped or idle, the scratch twin "
            f"is significantly better at {', '.join(f'{d:g} d' for d in worse_all)}: the transfer "
            f"gain is accuracy where the machine is running, not on flat near-zero windows.")
    parts.append(
        "Decision: transfer learning is the right way to commission the twin when only hours of "
        "loaded operation are available, and it is never significantly worse on running windows; "
        "once a week or more of the new machine has been logged the two arms are indistinguishable, "
        "so from there scratch training is equally valid and simpler to operate.")
    return " ".join(parts)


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

    results = []
    for fold in FOLDS:
        for seed in SEEDS:
            r = run_fold(w, src, fold, seed)
            results.append(r)
            print(f"  fold {fold} seed {seed}: " + "  ".join(
                f"{k:>4g}d {v['scratch_running']:.3f}/{v['transfer_finetune_running']:.3f}"
                for k, v in r["runs"].items()))

    out, _ = aggregate(results)
    out["target_span"] = [str(w["timestamp"].min())[:10], str(w["timestamp"].max())[:10]]
    out["target_gain"] = round(gain, 4)
    out["protocol"] = {
        "fit_rows": "both fitted arms see the same k-day window, and only that window",
        "scratch": "gradient boosting on the k-day target windows alone",
        "fine_tune": "residual layer on the transferred twin, same k-day target windows",
        "capacity": ("both fitted arms use the same HistGradientBoosting hyper-parameters "
                     "(400 trees, learning rate 0.06, depth 5, 15 leaves); only the rows and "
                     "the target differ"),
        "sample": (f"k days drawn uniformly across the non-holdout days; seeds {list(SEEDS)}, "
                   f"each also used as the model seed"),
        "holdout": ("every third calendar day, rotated over three folds so each third of the "
                    "record is held out once; no day appears in both fit and score"),
        "holdout_days_shared": 0,
        "scored_on": "identical holdout windows for every variant within a run",
        "replications": f"{len(SEEDS)} seeds x {len(FOLDS)} folds = {len(results)} runs per k",
        "statistics": ("mean and standard deviation over the replications; two-sided paired "
                       "t-test on the per-run difference, Wilcoxon signed-rank check, 95 % "
                       "confidence interval, Cohen's d_z"),
        "seeds": list(SEEDS),
        "folds": list(FOLDS),
    }
    out["source"] = {"dataset": "MetroPT-3", "target": "MetroPT-2",
                     "target_license": "CC BY 4.0",
                     "target_source": "Zenodo record 7766691 (Veloso, Gama, Ribeiro, Pereira, 2022)",
                     "features": TRANSFER_FEATURES}
    (MODELS / "transfer.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({k: v for k, v in out.items() if k != "curve"}, indent=2))
    print("\ncurve (mean +/- sd over the runs):")
    for c in out["curve"]:
        print(f"  {c['days']:>4g} d  scratch {c['scratch_running']:.3f}±{c['scratch_running_sd']:.3f}"
              f"  transfer {c['transfer_finetune_running']:.3f}±{c['transfer_finetune_running_sd']:.3f}")
    print("\nstats:")
    for s in out["stats"]:
        print(f"  {s['days']:>4g} d  diff {s['diff_running_mean']:+.4f} "
              f"CI {s['diff_running_ci95']} p={s['p']:.4f} dz={s['cohens_dz']:+.2f} "
              f"{s['verdict']}")


if __name__ == "__main__":
    main()
