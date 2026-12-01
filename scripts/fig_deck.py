"""Figures for the final presentation (slides/final/fig/).

Uses only committed files: preds/ANCHOR_fused.csv, reports/a1_recertify.csv and poster/fig/sol_flow.png.
Usage: python3 scripts/fig_deck.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "slides" / "final" / "fig"
OUT.mkdir(parents=True, exist_ok=True)

INK, TEAL, RED, MUTED, GRID = "#1F2A37", "#157A6E", "#B03A2E", "#6B7480", "#E3E7EB"
plt.rcParams.update({
    "font.family": "Liberation Sans", "font.size": 15, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 220, "savefig.bbox": "tight", "savefig.pad_inches": 0.05,
})


def crc_figure():
    """Calibration scores with the CRC threshold: the lowest-scoring residual cancers set it."""
    d = pd.read_csv(ROOT / "preds" / "ANCHOR_fused.csv")
    cal = d[d.split == "cal"]
    pos = np.sort(cal[cal.y == 1].score.to_numpy())
    neg = np.sort(cal[cal.y == 0].score.to_numpy())
    alpha, n1 = 0.10, len(pos)
    k = int(np.floor(alpha * (n1 + 1)))
    lam = pos[k - 1]
    rng = np.random.default_rng(3)

    fig, ax = plt.subplots(figsize=(11, 3.6))
    for row, s, below_col, label in [(1, pos, RED, f"Residual cancer (n = {n1})"), (0, neg, TEAL, f"No cancer left (n = {len(neg)})")]:
        jit = rng.uniform(-0.22, 0.22, len(s))
        below = s < lam
        ax.scatter(s[~below], row + jit[~below], s=46, color="#B8C0C8", edgecolor="white", linewidth=0.6, zorder=2)
        ax.scatter(s[below], row + jit[below], s=58, color=below_col, edgecolor="white", linewidth=0.6, zorder=3)
        ax.text(-0.015, row, label, ha="right", va="center", fontsize=15, color=INK)
    ax.axvline(lam, color=INK, lw=2, ls=(0, (5, 3)), zorder=4)
    ax.text(lam + 0.01, 1.52, f"threshold {lam:.3f}", fontsize=15, color=INK, fontweight="bold", va="center")
    nb_pos, nb_neg = int((pos < lam).sum()), int((neg < lam).sum())
    ax.text(lam - 0.01, 1.52, f"{nb_pos} of {n1} would be missed", fontsize=14, color=RED, ha="right", va="center")
    ax.text(lam - 0.01, -0.55, f"{nb_neg} of {len(neg)} cleared", fontsize=14, color=TEAL, ha="right", va="center")
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.75, 1.75)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("ANCHOR score (higher = more likely residual cancer)")
    ax.xaxis.grid(True, color=GRID, zorder=0)
    fig.savefig(OUT / "crc_threshold.png", transparent=False, facecolor="white")
    plt.close(fig)
    print(f"crc: n1={n1}, k={k}, lambda={lam:.4f}, missed={nb_pos}, cleared={nb_neg}/{len(neg)}")


def recert_figure():
    """A threshold that broke on I-SPY 1 is repaired by recomputing it on m local patients."""
    r = pd.read_csv(ROOT / "reports" / "a1_recertify.csv")
    r = r[(r.model == "ANCHOR_tab_bed") & (r.alpha == 0.1)]
    loc = r[r.strategy == "local"].sort_values("m")
    old = r[(r.strategy == "ispy2") & (r.m > 0)].sort_values("m")
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ax.axhline(0.10, color=INK, lw=1.6, ls=(0, (5, 3)))
    ax.text(76, 0.108, "10% target", fontsize=13, color=INK, ha="right", va="bottom")
    ax.plot(old.m, old.mean_fnr, color=RED, lw=3, marker="o", ms=8)
    ax.text(76, old.mean_fnr.iloc[-1] + 0.012, "threshold from I-SPY 2", color=RED, fontsize=14, ha="right")
    ax.plot(loc.m, loc.mean_fnr, color=TEAL, lw=3, marker="o", ms=8)
    ax.text(76, loc.mean_fnr.iloc[-1] - 0.03, "re-set on local patients", color=TEAL, fontsize=14, ha="right")
    ax.set_xlabel("labelled local patients")
    ax.set_ylabel("residual cancers missed")
    ax.set_ylim(0, 0.27)
    ax.set_xlim(5, 78)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax.yaxis.grid(True, color=GRID)
    fig.savefig(OUT / "recertify_simple.png", facecolor="white")
    plt.close(fig)


def mri_panels():
    """Three MRI panels of the residual-cancer patient (before chemo, before surgery, tumour bed)."""
    im = Image.open(ROOT / "poster" / "fig" / "sol_flow.png").convert("RGB")
    s = im.width / 2576  # sol_flow coordinates were read at 2576 px width
    panels = [(14, 123, 456, 557), (547, 120, 989, 561), (1081, 120, 1523, 561)]
    crops = [im.crop(tuple(int(v * s) for v in p)).resize((600, 600)) for p in panels]
    for i, c in enumerate(crops):
        c.save(OUT / f"mri_{i}.png")


def flatten_copies():
    """Copy the report figures used in the deck as opaque RGB PNGs (some viewers grey out transparent ones)."""
    src = {"segshift": "paper/figures/print/segshift.png", "evidence": "paper/miccai/fig/evidence.png",
           "occlusion": "paper/figures/print/occlusion.png", "two_patients": "poster/fig/sol_flow.png",
           "demo": "paper/figures/fig_demo.png", "trajectories": "paper/figures/print/trajectories.png",
           "consort": "paper/figures/print/consort.png"}
    for name, rel in src.items():
        im = Image.open(ROOT / rel).convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3])
        bg.save(OUT / f"{name}.png")
    for name in ("crc_threshold", "recertify_simple"):
        p = OUT / f"{name}.png"
        Image.open(p).convert("RGB").save(p)


if __name__ == "__main__":
    crc_figure()
    recert_figure()
    mri_panels()
    flatten_copies()
    print("written to", OUT)
