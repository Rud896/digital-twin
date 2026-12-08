"""
plot_sweeps.py -- render the tuning figures from artifacts/analysis/sweep_results.json.

Kept separate from sweep.py so the plots can be restyled without re-running ~90 model
fits. Current is on the left axis (amperes) and oil temperature on the right (kelvin
scale), because plotting 0.05 A and 5 °C on one axis hides the current curve entirely.
"""
from __future__ import annotations

import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts" / "analysis"

INK = "#1d2b34"
MUTED = "#6b7a85"
GRID = "#e6eaee"
BLUE = "#2b6b8a"
AMBER = "#9a6a12"

plt.rcParams.update({
    "figure.dpi": 160,
    "font.size": 8.5,
    "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED,
    "axes.titlecolor": INK,
    "axes.titlesize": 9.5,
    "axes.titleweight": "bold",
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
})

SPECS = [
    ("split_date", "Train/test split date vs held-out error",
     "split date (everything after it is test)", True,
     "The current loop is flat across the whole range (0.042-0.061 A): the choice of split\n"
     "barely matters. The oil loop swings 2-8 C because its error is set by which season\n"
     "the test window lands in, not by how much data the model saw."),
    ("max_depth", "Tree depth vs held-out error", "max_depth", False,
     "Depth 5 is the shipped setting: deeper buys nothing on the current loop and only\n"
     "wobbles the oil loop, which is the signature of memorisation."),
    ("learning_rate", "Learning rate vs held-out error", "learning_rate", False,
     "Error is flat across a factor of ten, so the choice barely matters — a sign the\n"
     "residual signal is limited, not the optimiser."),
    ("max_iter", "Boosting iterations vs held-out error", "max_iter", False,
     "Current settles after ~500 trees. The oil loop is best with few trees: 50 iterations\n"
     "now ships. Time-based validation (scripts/validate_oil_iters.py) agreed with this curve,\n"
     "not with the earlier one-week check that had chosen 900."),
    ("l2", "L2 regularisation vs held-out error", "l2_regularization", False,
     "Regularisation trades a little accuracy for stability and nothing more."),
    ("train_fraction", "Training-set size vs held-out error", "% of the February month used", False,
     "The current loop is already at its floor with a third of the month. The oil loop is\n"
     "noisy here because its error is dominated by the seasonal offset, not by sample count."),
]


def main() -> None:
    res = json.loads((OUT / "sweep_results.json").read_text())
    for key, title, xlabel, is_date, note in SPECS:
        d = res[key]
        x = d["dates"] if is_date else d["values"]
        pos = list(range(len(x))) if is_date else x

        f, ax = plt.subplots(figsize=(5.8, 3.2))
        ax.plot(pos, d["current_mae"], marker="o", markersize=3.4, linewidth=1.5,
                color=BLUE, label="motor current (A)")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("current MAE (A)", color=BLUE, fontsize=8)
        ax.tick_params(axis="y", colors=BLUE)

        ax2 = ax.twinx()
        ax2.plot(pos, d["oil_mae"], marker="o", markersize=3.4, linewidth=1.4,
                 color=AMBER, linestyle="--", label="oil temperature (°C)")
        ax2.set_ylabel("oil MAE (°C)", color=AMBER, fontsize=8)
        ax2.tick_params(axis="y", colors=AMBER)
        ax2.grid(False)
        ax2.spines["top"].set_visible(False)

        if is_date:
            ax.set_xticks(pos)
            ax.set_xticklabels([s[5:] for s in x], rotation=30, ha="right", fontsize=7.5)

        lines = ax.get_lines() + ax2.get_lines()
        ax.legend(lines, [ln.get_label() for ln in lines], frameon=False, fontsize=7.5,
                  loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.28))
        ax.set_title(title, loc="left")
        f.text(0.01, -0.02, note, fontsize=6.8, color=MUTED, ha="left", va="top")
        f.tight_layout()
        f.savefig(OUT / f"{key}.png", bbox_inches="tight")
        plt.close(f)
        print("wrote", OUT / f"{key}.png")

    # the split figure for oil used to be separate; one dual-axis plot now covers both
    stale = OUT / "split_date_oil.png"
    if stale.exists():
        stale.unlink()
        print("removed", stale)


if __name__ == "__main__":
    main()
