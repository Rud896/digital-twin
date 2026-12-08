"""
deck_figures.py -- charts for the final minor-project deck.

Every figure is drawn in the deck's own palette and serif face so it sits on a slide
without looking pasted in. Output goes to artifacts/deck/.

Run:  .venv/bin/python scripts/deck_figures.py
"""
from __future__ import annotations

import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts" / "deck"
OUT.mkdir(parents=True, exist_ok=True)

HEAD = "#335B74"
ACCENT = "#1581AF"
DARK = "#1F3B4D"
MUTED = "#5A6B75"
LIGHT = "#F2F6F8"
GRID = "#D5DEE4"
AMBER = "#9A6A12"
SERIF = "DejaVu Serif"

plt.rcParams.update({
    "font.family": SERIF,
    "font.size": 10,
    "figure.dpi": 200,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "axes.titlecolor": HEAD,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "legend.frameon": False,
})


def load(name):
    return json.loads((ROOT / "artifacts/analysis" / name).read_text())


def model_compare() -> None:
    m = json.loads((ROOT / "models/metrics.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.2))
    for ax, key, unit, title in ((axes[0], "current_model", "A", "Motor current"),
                                 (axes[1], "oil_model", "°C", "Oil temperature")):
        k = m[key]
        vals = [k["physics_only"]["mae"], k["ml_only"]["mae"], k["hybrid"]["mae"]]
        labels = ["Physics\nonly", "ML\nonly", "Physics\n+ ML"]
        bars = ax.bar(labels, vals, color=[MUTED, "#8FA9B8", ACCENT], width=0.58)
        for b, v in zip(bars, vals):
            ax.annotate(f"{v:.2f}" if v < 10 else f"{v:.0f}",
                        (b.get_x() + b.get_width() / 2, v), textcoords="offset points",
                        xytext=(0, 4), ha="center", fontsize=9.5, color=DARK,
                        fontweight="bold")
        ax.set_title(title)
        ax.set_ylabel(f"MAE ({unit})")
        ax.margins(y=0.18)
    fig.tight_layout()
    fig.savefig(OUT / "model_compare.png")
    plt.close(fig)


def factors() -> None:
    m = json.loads((ROOT / "models/metrics.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.4))
    for ax, key, unit, title, colour in (
            (axes[0], "current_model", "A", "Motor current", ACCENT),
            (axes[1], "oil_model", "°C", "Oil temperature", AMBER)):
        f = sorted(m[key]["factors"], key=lambda d: d["perm_mae_delta"])[-6:]
        names = [d["label"] for d in f]
        vals = [d["perm_mae_delta"] for d in f]
        ax.barh(names, vals, color=colour, height=0.62)
        for i, v in enumerate(vals):
            ax.annotate(f"+{v:.3f}", (v, i), textcoords="offset points", xytext=(4, -3),
                        fontsize=8.5, color=DARK)
        ax.set_title(title)
        ax.set_xlabel(f"MAE increase when shuffled ({unit})")
        ax.margins(x=0.22)
    fig.tight_layout()
    fig.savefig(OUT / "factors.png")
    plt.close(fig)


def transfer_curve() -> None:
    t = json.loads((ROOT / "models/transfer.json").read_text())
    pts = t["curve"] if "curve" in t else t.get("data_curve", [])
    days = [p["days"] for p in pts]
    n_runs = pts[0].get("n_runs", 1)
    fig, axes = plt.subplots(1, 2, figsize=(7.8, 3.3), sharex=True)
    for ax, sfx, title in ((axes[0], "", "All windows"),
                           (axes[1], "_running", "Running windows only")):
        sk = "scratch_mae" if not sfx else "scratch_running"
        tk = "transfer_finetune_mae" if not sfx else "transfer_finetune_running"
        scr = [p[sk] for p in pts]
        trn = [p[tk] for p in pts]
        scr_sd = [p.get(f"{sk}_sd", 0.0) for p in pts]
        trn_sd = [p.get(f"{tk}_sd", 0.0) for p in pts]
        ax.fill_between(days, np.subtract(scr, scr_sd), np.add(scr, scr_sd),
                        color=MUTED, alpha=0.16, linewidth=0)
        ax.fill_between(days, np.subtract(trn, trn_sd), np.add(trn, trn_sd),
                        color=ACCENT, alpha=0.16, linewidth=0)
        ax.plot(days, scr, marker="o", color=MUTED, linewidth=1.8,
                label=f"from scratch (mean ± 1 s.d., n = {n_runs})")
        ax.plot(days, trn, marker="s", color=ACCENT, linewidth=2.0,
                label="twin + fine-tune")
        ax.axhline(t["physics_only" + sfx], color="#B03A2E", linestyle=":", linewidth=1.4,
                   label="physics only")
        zs = t["zero_shot_mae"] if not sfx else t["zero_shot_running"]
        ax.axhline(zs, color="#7F8C8D", linestyle="--", linewidth=1.4,
                   label="twin, zero-shot")
        ax.set_xscale("log")
        ax.set_xticks(days)
        ax.set_xticklabels([f"{d:g} d" for d in days], fontsize=8.5)
        ax.set_title(title)
        ax.set_xlabel("target data used for adaptation")
        ax.set_ylabel("MAE (A)")
        ax.margins(y=0.16)
    axes[0].legend(fontsize=8, loc="center right")
    fig.tight_layout()
    fig.savefig(OUT / "transfer_curve.png")
    plt.close(fig)


def tuning_grid() -> None:
    res = load("sweep_results.json")
    fig, axes = plt.subplots(2, 2, figsize=(7.8, 4.4))

    ax = axes[0, 0]
    v = res["max_iter"]
    ax.plot(v["values"], v["oil_mae"], marker="o", color=AMBER, linewidth=1.8)
    ax.axvline(50, color=ACCENT, linestyle=":", linewidth=1.3)
    ax.annotate("shipped: 50", (50, max(v["oil_mae"])), textcoords="offset points",
                xytext=(6, -6), fontsize=8.5, color=ACCENT)
    ax.set_xscale("log")
    ax.set_xticks(v["values"])
    ax.set_xticklabels([str(x) for x in v["values"]], fontsize=7.5)
    ax.set_title("Oil error vs boosting iterations")
    ax.set_ylabel("MAE (°C)")

    ax = axes[0, 1]
    v = res["max_depth"]
    ax.plot(v["values"], v["current_mae"], marker="o", color=ACCENT, linewidth=1.8)
    ax.set_xticks(v["values"])
    ax.set_title("Current error vs tree depth")
    ax.set_ylabel("MAE (A)")

    ax = axes[1, 0]
    v = res["train_fraction"]
    ax.plot([x * 100 for x in v["values"]], v["current_mae"], marker="o", color=ACCENT,
            linewidth=1.8)
    ax.set_title("Current error vs training-set size")
    ax.set_xlabel("% of the training month used")
    ax.set_ylabel("MAE (A)")

    ax = axes[1, 1]
    v = res["split_date"]
    x = np.arange(len(v["dates"]))
    ax.plot(x, v["oil_mae"], marker="o", color=AMBER, linewidth=1.8)
    ax.set_xticks(x)
    ax.set_xticklabels([d[5:] for d in v["dates"]], rotation=40, fontsize=7.5)
    ax.set_title("Oil error vs train/test split")
    ax.set_ylabel("MAE (°C)")

    fig.tight_layout()
    fig.savefig(OUT / "tuning_grid.png")
    plt.close(fig)


def data_volume() -> None:
    """What a fresh twin needs: error against hours of commissioning data."""
    t = json.loads((ROOT / "models/transfer.json").read_text())
    pts = t["curve"]
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    days = [p["days"] for p in pts]
    scr = np.array([p["scratch_running"] for p in pts])
    trn = np.array([p["transfer_finetune_running"] for p in pts])
    scr_sd = np.array([p.get("scratch_running_sd", 0.0) for p in pts])
    trn_sd = np.array([p.get("transfer_finetune_running_sd", 0.0) for p in pts])
    ax.plot(days, scr, marker="o", color=MUTED, linewidth=1.8, label="from scratch")
    ax.plot(days, trn, marker="s", color=ACCENT, linewidth=2.0, label="transfer + fine-tune")
    ax.fill_between(days, scr - scr_sd, scr + scr_sd, color=MUTED, alpha=0.16, linewidth=0)
    ax.fill_between(days, trn - trn_sd, trn + trn_sd, color=ACCENT, alpha=0.16, linewidth=0)
    ax.set_xscale("log")
    ax.set_xticks(days)
    ax.set_xticklabels([f"{d:g} d" for d in days])
    ax.set_xlabel("commissioning data on the new machine")
    ax.set_ylabel("MAE, running windows (A)")
    ax.set_title("How much data a twin needs")
    ax.legend(fontsize=8.5, loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT / "data_volume.png")
    plt.close(fig)


if __name__ == "__main__":
    model_compare()
    factors()
    transfer_curve()
    tuning_grid()
    data_volume()
    for p in sorted(OUT.glob("*.png")):
        print("wrote", p.relative_to(ROOT))
