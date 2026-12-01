"""Figures for the MICCAI-format paper (paper/miccai/fig/), sized for the LNCS text width (122 mm = 4.8 in).

Fig. 3: miss rate across all evaluations (same numbers as scripts/fig_evidence.py, smaller layout).
Fig. 4: what the Siamese CNN uses (same data as the occlusion panel in scripts/fig_paper.py, shorter titles).
Run: python3 scripts/fig_miccai.py
"""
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

OUT = ROOT / "paper" / "miccai" / "fig"
TEAL, ORANGE, INK, MUTED = "#00897b", "#c2410c", "#1f2a37", "#5b6673"
W = 4.8
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 7, "axes.spines.top": False,
                     "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight", "savefig.pad_inches": 0.02})


def cp(k, n):
    lo, hi = clopper_pearson(k, n)
    return k / n, lo, hi


def evidence():
    e9 = pd.read_csv(ROOT / "preds/e9_resplits.csv")
    h3 = pd.read_csv(ROOT / "preds/h23_resplits.csv")
    rows = [  # label, fnr, lo, hi, kind, colour, note
        ("I-SPY 2 test (n = 175)", *cp(6, 115), "ci", TEAL, "32% of pCR cleared"),
        ("I-SPY 1, pre-registered (n = 112)", *cp(8, 82), "ci", TEAL, "60% cleared"),
        ("NACT-Pilot, pre-registered (n = 46)", *cp(0, 41), "ci", TEAL, "1 of 5 cleared"),
        ("200 I-SPY 2 re-splits (tab-core)", e9.tab_fnr.mean(), *np.percentile(e9.tab_fnr, [2.5, 97.5]), "spread", TEAL,
         f"{100 * e9.tab_yield.mean():.0f}% cleared"),
        ("200 re-splits, staged 12-week rule", h3.staged_fnr.mean(), *np.percentile(h3.staged_fnr, [2.5, 97.5]), "spread",
         TEAL, f"{100 * h3.staged_yield.mean():.0f}% cleared"),
        ("Youden cut-off, I-SPY 2 cal", *cp(35, 114), "ci", ORANGE, "75% cleared"),
        ("I-SPY 1, model with site-specific BPE", *cp(18, 82), "ci", ORANGE, "above target"),
    ]
    fig, ax = plt.subplots(figsize=(W, 2.15))
    y = np.arange(len(rows))[::-1]
    for yi, (lab, f, lo, hi, kind, col, note) in zip(y, rows):
        ax.plot([lo, hi], [yi, yi], color=col, lw=1.5, solid_capstyle="round")
        ax.plot([f], [yi], marker="o" if kind == "ci" else "D", ms=4.5, color=col, mec="white", mew=0.8, zorder=3)
        ax.text(max(hi, f, 0.10) + 0.012, yi, f"{f:.3f}  {note}", va="center", fontsize=6.5, color=INK)
    ax.axvline(0.10, color=INK, lw=0.8, ls="--")
    ax.text(0.103, len(rows) - 0.25, "target α = 0.10", fontsize=6.5, color=INK)
    ax.axhline(1.5, color="#dfe3e7", lw=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=6.8)
    ax.set_xlim(0, 0.6)
    ax.set_ylim(-0.6, len(rows) + 0.05)
    ax.set_xlabel("miss rate (FNR): share of residual cancers cleared", color=MUTED, fontsize=6.8)
    ax.tick_params(axis="x", labelsize=6.5)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color="#eef0f2", lw=0.6)
    ax.set_axisbelow(True)
    fig.savefig(OUT / "evidence.png", facecolor="white")
    plt.close(fig)


def occlusion():
    z = np.load(ROOT / "app/demo_cases/ISPY2-157270.anchor.npz")
    o = np.load(ROOT / "preds/x5b_occlusion_157270.npz")
    k = int(o["k"])
    img = z["crop_t3"].astype(float)
    img = np.clip((img - np.percentile(img, 1)) / (np.percentile(img, 99.5) - np.percentile(img, 1)), 0, 1)
    panels = [(None, "(a) pre-surgery crop"), (o["occlusion"][k], "(b) occlusion"), (o["cam4"][k], "(c) Grad-CAM, last layer")]
    fig, ax = plt.subplots(1, 3, figsize=(W, 1.75))
    for a, (mp, t) in zip(ax, panels):
        a.imshow(img, cmap="gray")
        a.axis("off")
        a.set_title(t, fontsize=7, pad=3)
        if mp is not None:
            v = np.clip(np.nan_to_num(mp.astype(float)), 0, None)
            a.imshow(np.ma.masked_less(v / (v.max() + 1e-9), 0.2), cmap="jet", alpha=0.45, vmin=0, vmax=1)
        a.contour(z["crop_bed"], [0.5], colors="#ffd400", linewidths=0.8)
        a.contour(z["crop_ftv3"], [0.5], colors="#00e5ff", linewidths=0.6)
    fig.subplots_adjust(wspace=0.04, left=0, right=1, top=0.88, bottom=0)
    fig.savefig(OUT / "occlusion.png", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    evidence()
    occlusion()
    print("written to", OUT)
