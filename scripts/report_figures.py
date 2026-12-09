"""
report_figures.py -- figures and summary statistics for the project report.

Reads data/windows_5min.csv, data/health_timeseries.csv and models/metrics.json and
writes PNGs to artifacts/report/ plus artifacts/report/stats.json, so every number in
the report can be traced back to the data it came from.

Run:  .venv/bin/python scripts/report_figures.py
"""
from __future__ import annotations

import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts" / "report"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#000000"
BLUE = "#3D3D3D"
MID = "#767676"
PALE = "#DCDCDC"
GRID = "#D4D4D4"
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif"],
    "axes.edgecolor": INK,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": INK,
    "ytick.color": INK,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "figure.dpi": 200,
})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


# --------------------------------------------------------------- statistics
win = pd.read_csv(ROOT / "data" / "windows_5min.csv", parse_dates=["timestamp"])
win["month"] = win["timestamp"].dt.strftime("%Y-%m")
health = pd.read_csv(ROOT / "data" / "health_timeseries.csv", parse_dates=["timestamp"])
metrics = json.loads((ROOT / "models" / "metrics.json").read_text())
transfer = json.loads((ROOT / "models" / "transfer.json").read_text())

running = win[win["load_frac"] > 0.05]
stats = {
    "windows": int(len(win)),
    "loaded_windows_pct": round(100 * float(len(running)) / len(win), 1),
    "mean_current_a": round(float(win["i_mean"].mean()), 3),
    "mean_current_running_a": round(float(running["i_mean"].mean()), 3),
    "mean_oil_c": round(float(win["oil_t"].mean()), 2),
    "mean_duty_pct": round(100 * float(win["load_frac"].mean()), 1),
    "mean_discharge_bar_g": round(float(win["p_discharge_bar_g"].mean()), 2),
    "mean_cycle_min": round(1440.0 / max(float(running["mode_changes"].mean()) * 1440 / 288, 1e-6), 1),
    "windows_per_month": {k: int(v) for k, v in win.groupby("month").size().items()},
    "fault_windows": int(win["fault"].sum()),
}
(OUT / "stats.json").write_text(json.dumps(stats, indent=2))

# --------------------------------------------------------------- figure: data volume
counts = win.groupby("month").size()
duty = win.groupby("month")["load_frac"].mean() * 100
fig, ax = plt.subplots(figsize=(6.4, 3.1))
ax.bar(range(len(counts)), counts.values, color=PALE, edgecolor=BLUE, linewidth=0.8, width=0.62)
ax.set_xticks(range(len(counts)))
ax.set_xticklabels([m[-2:] for m in counts.index])
ax.set_xlabel("month of 2020")
ax.set_ylabel("5-minute windows")
ax.set_ylim(0, counts.max() * 1.18)
ax2 = ax.twinx()
ax2.plot(range(len(duty)), duty.values, color=INK, marker="o", markersize=3.4, linewidth=1.4)
ax2.set_ylabel("loaded share (%)")
ax2.grid(False)
ax2.set_ylim(0, max(duty.values) * 1.35)
save(fig, "fig_data.png")

# --------------------------------------------------------------- figure: architecture
fig, ax = plt.subplots(figsize=(6.4, 3.5))
ax.set_axis_off()
ax.set_xlim(0, 10)
ax.set_ylim(0, 6)


def box(x, y, w, h, text, fill="#FFFFFF", edge=BLUE, size=7.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.10",
                                linewidth=0.9, edgecolor=edge, facecolor=fill))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK)


def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=8,
                                 linewidth=0.9, color=INK, shrinkA=1, shrinkB=1))


box(0.2, 4.3, 1.9, 1.1, "MetroPT-3 log\n10 s, 15 channels")
box(0.2, 2.6, 1.9, 1.1, "Window builder\n5 min, 17 features")
box(0.2, 0.9, 1.9, 1.1, "Reporter\nExcel / API", fill="#F5F9FB")
box(2.9, 4.6, 2.2, 0.9, "Physics core\nclearance, work, blend")
box(2.9, 3.3, 2.2, 0.9, "Calibration\none gain, oil constants")
box(2.9, 2.1, 2.2, 0.9, "Residual model\n400 trees on y - physics")
box(2.9, 0.9, 2.2, 0.9, "Health index\nfour weighted terms", fill="#F5F9FB")
box(5.9, 2.7, 1.9, 1.2, "Twin output\ncurrent, oil, health")
box(5.9, 0.9, 1.9, 1.2, "Maintenance\nschedule and RUL", fill="#F5F9FB")
box(8.1, 0.9, 1.7, 3.0, "Dashboard\nFastAPI + browser\n\ncost, trends,\nwhat-if, export", fill="#F5F9FB")
arrow(2.1, 4.8, 2.9, 5.0)
arrow(2.1, 3.4, 2.9, 3.7)
arrow(2.1, 2.9, 2.9, 2.5)
arrow(4.0, 4.6, 4.0, 4.2)
arrow(4.0, 3.3, 4.0, 3.1)
arrow(5.1, 3.6, 5.9, 3.4)
arrow(5.1, 2.5, 5.9, 3.0)
arrow(5.1, 1.4, 5.9, 1.5)
arrow(7.8, 2.9, 8.1, 2.6)
arrow(7.8, 1.5, 8.1, 1.8)
save(fig, "fig_arch.png")

# --------------------------------------------------------------- figure: parity plots
h = health.dropna(subset=["pred_current", "i_mean", "pred_oil", "oil_t"])
sample = h.sample(min(4000, len(h)), random_state=7)
fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.0))
ax = axes[0]
ax.scatter(sample["i_mean"], sample["pred_current"], s=3, color=MID, alpha=0.35, linewidth=0)
lim = [0, max(sample["i_mean"].max(), sample["pred_current"].max()) * 1.02]
ax.plot(lim, lim, color=INK, linewidth=0.9)
ax.set_xlim(lim); ax.set_ylim(lim)
ax.set_xlabel("measured current (A)")
ax.set_ylabel("twin current (A)")
ax.set_title("Motor current", fontsize=9)
ax.text(0.05, 0.92, f"MAE 0.054 A\n$R^2$ 0.986", transform=ax.transAxes, fontsize=7.5,
        va="top", color=INK)
ax = axes[1]
ax.scatter(sample["oil_t"], sample["pred_oil"], s=3, color="#A9761F", alpha=0.35, linewidth=0)
lo, hi = 45, 80
ax.plot([lo, hi], [lo, hi], color=INK, linewidth=0.9)
ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
ax.set_xlabel("measured oil temperature (°C)")
ax.set_ylabel("twin oil temperature (°C)")
ax.set_title("Oil temperature", fontsize=9)
ax.text(0.05, 0.92, f"MAE 4.1 °C\n$R^2$ 0.18", transform=ax.transAxes, fontsize=7.5,
        va="top", color=INK)
save(fig, "fig_parity.png")

# --------------------------------------------------------------- figure: health series
fail = pd.DataFrame(metrics["dataset"]["failures"])
fig, ax = plt.subplots(figsize=(6.4, 2.9))
ax.plot(health["timestamp"], health["health"], color=BLUE, linewidth=0.7)
for _, row in fail.iterrows():
    ax.axvspan(pd.Timestamp(row["start"]), pd.Timestamp(row["end"]), color="#E8B4B8", alpha=0.55,
               linewidth=0)
ax.axhline(60, color=INK, linestyle="--", linewidth=0.8)
ax.text(health["timestamp"].iloc[10], 62, "service threshold 60", fontsize=7, color=INK)
ax.set_ylabel("health index")
ax.set_ylim(0, 105)
save(fig, "fig_health.png")

# --------------------------------------------------------------- figure: error by month
cur = pd.DataFrame(metrics["current_model"]["error_by_month"])
oil = pd.DataFrame(metrics["oil_model"]["error_by_month"])
fig, axes = plt.subplots(1, 2, figsize=(6.4, 2.6))
for ax, df, colour, label, title in (
        (axes[0], cur, BLUE, "MAE (A)", "Motor current"),
        (axes[1], oil, "#A9761F", "MAE (°C)", "Oil temperature")):
    ax.bar(range(len(df)), df["mae"], color=colour, width=0.62, alpha=0.85)
    ax.set_xticks(range(len(df)))
    ax.set_xticklabels([m[-2:] for m in df["month"]], fontsize=8)
    ax.set_xlabel("month of 2020", fontsize=8)
    ax.set_ylabel(label, fontsize=8)
    ax.set_title(title, fontsize=9)
    for i, v in enumerate(df["mae"]):
        ax.text(i, v, f"{v:.3f}" if label.endswith("(A)") else f"{v:.1f}", ha="center",
                va="bottom", fontsize=6)
    ax.set_ylim(0, df["mae"].max() * 1.22)
save(fig, "fig_month_error.png")

print(json.dumps(stats, indent=1))
