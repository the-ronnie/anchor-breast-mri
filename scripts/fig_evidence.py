"""Report figure: the observed miss rate across all evidence (single cohorts with Clopper-Pearson 95% CIs; re-splits
with 2.5-97.5 percentiles), against alpha = 0.10, with the comparators that do not control the miss rate or exceeded the target.
Numbers are read from committed outputs where possible. Output: paper/figures/fig_evidence.png"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.eval.metrics import clopper_pearson  # noqa: E402

TEAL, ORANGE, INK, MUTED = "#00897b", "#c2410c", "#1f2a37", "#5b6673"


def cp(k, n):
    lo, hi = clopper_pearson(k, n)
    return k / n, lo, hi


def main():
    e9 = pd.read_csv(ROOT / "preds/e9_resplits.csv"); h3 = pd.read_csv(ROOT / "preds/h23_resplits.csv")
    rows = [  # label, fnr, lo, hi, kind (ci / spread), colour, note
        ("I-SPY 2 test split (n = 175)", *cp(6, 115), "ci", TEAL, "32% of pCR cleared"),
        ("I-SPY 1 external, pre-registered (n = 112)", *cp(8, 82), "ci", TEAL, "60% cleared"),
        ("NACT-Pilot external, pre-registered (n = 46)", *cp(0, 41), "ci", TEAL, "1 of 5 pCR cleared"),
        ("200 re-splits of I-SPY 2 (tab-core)", e9.tab_fnr.mean(), *np.percentile(e9.tab_fnr, [2.5, 97.5]), "spread", TEAL, f"{100 * e9.tab_yield.mean():.0f}% cleared"),
        ("200 re-splits, staged 12-week rule", h3.staged_fnr.mean(), *np.percentile(h3.staged_fnr, [2.5, 97.5]), "spread", TEAL,
         f"{100 * h3.staged_yield.mean():.0f}% cleared, {100 * h3.staged_yield_t2.mean():.0f}% at 12 weeks"),
        ("Standard Youden cut-off, I-SPY 2 cal", *cp(35, 114), "ci", ORANGE, "75% cleared (no miss-rate control)"),
        ("I-SPY 1, model with site-specific BPE", *cp(18, 82), "ci", ORANGE, "above target"),
    ]
    draw(rows, ROOT / "paper/figures/fig_evidence.png", (11, 5.8), 10.5, 170)
    (ROOT / "paper/figures/print").mkdir(parents=True, exist_ok=True)
    draw(rows, ROOT / "paper/figures/print/evidence.png", (6.5, 3.5), 7.2, 300)  # page-width version for the report


def draw(rows, path, figsize, fs, dpi):
    fig, ax = plt.subplots(figsize=figsize, facecolor="white")
    y = np.arange(len(rows))[::-1]
    ms = 9 * fs / 10.5
    for yi, (lab, f, lo, hi, kind, col, note) in zip(y, rows):
        ax.plot([lo, hi], [yi, yi], color=col, lw=2.2 * fs / 10.5, solid_capstyle="round")
        ax.plot([f], [yi], marker="o" if kind == "ci" else "D", ms=ms, color=col, mec="white", mew=1.2, zorder=3)
        ax.text(max(hi, f, 0.10) + 0.012, yi, f"{f:.3f}   {note}", va="center", fontsize=fs, color=INK)
    ax.axvline(0.10, color=INK, lw=1.0, ls="--"); ax.text(0.102, len(rows) - 0.45, "α = 0.10 (target)", fontsize=fs * 0.95, color=INK)
    ax.axhline(1.5, color="#dfe3e7", lw=1)
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], fontsize=fs)
    ax.set_xlim(0, 0.72); ax.set_xlabel("Share of residual cancers cleared (miss rate, FNR)", color=MUTED, fontsize=fs)
    ax.tick_params(axis="x", labelsize=fs * 0.9)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0); ax.grid(axis="x", color="#eef0f2"); ax.set_axisbelow(True)
    ax.plot([], [], "o", color=MUTED, label="single cohort: 95% CI"); ax.plot([], [], "D", color=MUTED, label="re-splits: 2.5–97.5 percentile")
    ax.plot([], [], "s", color=TEAL, label="ANCHOR, threshold by CRC"); ax.plot([], [], "s", color=ORANGE, label="no control / above target")
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.15), ncol=2, frameon=False, fontsize=fs * 0.9)
    fig.tight_layout(); fig.savefig(path, dpi=dpi, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    main()
