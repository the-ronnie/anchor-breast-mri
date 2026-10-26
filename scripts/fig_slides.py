"""Slide-sized figures for the weekly Beamer decks (large fonts, 16:9 friendly), computed from the frozen predictions.
Output: slides/update3/fig/subgroup.png  (ANCHOR miss rate by subtype on the I-SPY 2 test split and on I-SPY 1)
Run: python scripts/fig_slides.py
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import beta

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LAM = 0.4764258751172245  # frozen CRC threshold (alpha = 0.10, I-SPY 2 cal)
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
LAB = {"All": "All patients", "HR+/HER2-": "HR+/HER2−", "HR+/HER2+": "HR+/HER2+", "HR-/HER2+": "HR−/HER2+", "TN": "Triple-negative"}
BLUE, TEAL, RED, MUTED = "#1F4E79", "#2A9D8F", "#C0392B", "#5b6673"


def cp(k, n):
    return (0.0 if k == 0 else beta.ppf(0.025, k, n - k + 1), 1.0 if k == n else beta.ppf(0.975, k + 1, n - k))


def rows(d):
    out = []
    for g in ["All"] + SUBS:
        x = d if g == "All" else d[d.subtype == g]
        pos, neg = x[x.y == 1], x[x.y == 0]
        k = int((pos.score < LAM).sum()); n = len(pos)
        lo, hi = cp(k, n)
        out.append((g, k, n, k / n if n else np.nan, lo, hi, (neg.score < LAM).mean() if len(neg) else np.nan))
    return out


def subgroup():
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv")
    t2 = fz[fz.split == "test"][["y", "subtype", "score"]]
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv").rename(columns={"ANCHOR_fused": "score"})[["y", "subtype", "score"]]
    plt.rcParams.update({"font.size": 18, "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(13, 5.6))
    ax = fig.add_axes([0.19, 0.15, 0.46, 0.79]); tx = fig.add_axes([0.67, 0.15, 0.33, 0.79]); tx.axis("off")
    series = (("I-SPY 2 held-out test", rows(t2), BLUE, +0.17), ("I-SPY 1 external test", rows(e1), TEAL, -0.17))
    n = len(series[0][1]); y = np.arange(n)[::-1]
    ax.axvline(0.10, color=RED, ls="--", lw=1.5); ax.text(0.11, n - 0.45, "target 10%", color=RED, fontsize=16)
    for name, R, c, off in series:
        for yi, (g, k, m, f, lo, hi, yl) in zip(y, R):
            ax.plot([lo, hi], [yi + off, yi + off], color=c, lw=2.6, solid_capstyle="round")
            ax.plot([f], [yi + off], "o", ms=9, color=c, mec="white", mew=1.2, zorder=3)
            tx.text(0.02, (yi + off + 0.5) / n, f"{k}/{m} missed · {100 * yl:.0f}% cleared", transform=tx.transAxes, va="center",
                    fontsize=16.5, color=c)
        ax.plot([], [], "o-", color=c, lw=2.6, ms=9, label=name)
    ax.set_ylim(-0.5, n - 0.5); tx.set_ylim(0, 1)
    ax.set_yticks(y); ax.set_yticklabels([LAB[r[0]] for r in series[0][1]], fontsize=18)
    [t.set_fontweight("bold") for t in ax.get_yticklabels() if t.get_text() == "All patients"]
    ax.axhline(n - 1.5, color="#dfe3e7", lw=1)
    ax.set_xlim(0, 1); ax.set_xticks([0, 0.1, 0.5, 1]); ax.set_xticklabels(["0", "10%", "50%", "100%"])
    ax.set_xlabel("Residual cancers missed (95% CI)"); ax.tick_params(axis="y", length=0)
    ax.legend(loc="lower right", frameon=False, fontsize=16)
    out = ROOT / "slides/update3/fig"; out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "subgroup.png", dpi=220, bbox_inches="tight"); plt.close(fig)
    R = series[1][1]
    return R


if __name__ == "__main__":
    print(subgroup())
