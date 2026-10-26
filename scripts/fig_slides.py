"""Slide-sized figures for the weekly Beamer decks (large fonts, 16:9 friendly), computed from the frozen predictions.
Outputs: slides/update3/fig/subgroup.png  (ANCHOR miss rate by subtype on the I-SPY 2 test split and on I-SPY 1)
         slides/update3/fig/failure_example.png  (one wrongly cleared residual cancer; needs its crop, see failure_example)
         slides/update3/fig/recap_pipeline.png  (pipeline on one patient, CNN panel = its input crop, no occlusion: that is later work)
Run: python scripts/fig_slides.py [path/to/ISPY1_1128.npz]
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


def failure_example(crop):
    """I-SPY 1 patient 1128 (HR+/HER2+): residual cancer at surgery, cleared by ANCHOR. Crop from data/derived_ispy1/crops
    (backup archive crops_ispy1.tar). Titles name only what is drawn: the crops hold no nnU-Net mask."""
    z = np.load(crop)
    bed, ftv3, ftv0 = z["bed"].astype(bool), z["ftv_t3"].astype(bool), z["ftv_t0w"].astype(bool)
    k = int(np.argmax(bed.sum((1, 2))))
    norm = lambda a: np.clip((a - np.percentile(a, 1)) / (np.percentile(a, 99.5) - np.percentile(a, 1) + 1e-9), 0, 1)  # noqa: E731
    sub = z["t3_early"][k].astype(float) - z["t3_pre"][k].astype(float)
    plt.rcParams.update({"font.size": 15})
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.9))
    ax[0].imshow(norm(z["t0_early"][k].astype(float)), cmap="gray"); ax[0].contour(ftv0[k], [0.5], colors="#39d353", linewidths=2)
    ax[0].set_title("Before chemotherapy (T0)\ntumour (green)")
    ax[1].imshow(norm(z["t3_early"][k].astype(float)), cmap="gray"); ax[1].contour(bed[k], [0.5], colors="#ffd400", linewidths=2)
    if ftv3[k].any():
        ax[1].contour(ftv3[k], [0.5], colors="#00e5ff", linewidths=1.5)
    ax[1].set_title("Before surgery (T3)\ntumour bed (yellow)")
    lo, hi = np.percentile(sub, 1), np.percentile(sub, 99.5)
    ax[2].imshow(np.clip((sub - lo) / (hi - lo + 1e-9), 0, 1), cmap="magma"); ax[2].contour(bed[k], [0.5], colors="#ffd400", linewidths=2)
    ax[2].set_title("T3 contrast enhancement\nnothing bright left in the bed")
    for a in ax:
        a.axis("off")
    fig.tight_layout()
    out = ROOT / "slides/update3/fig"; out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "failure_example.png", dpi=200, bbox_inches="tight"); plt.close(fig)
    return int(ftv3.sum()), int(ftv3[k].sum())


def recap_pipeline():
    import json
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import fig_pipeline as FP  # noqa: E402
    from matplotlib.patches import FancyBboxPatch
    z = np.load(ROOT / "app/demo_cases/ISPY2-157270.anchor.npz"); m = json.loads(str(z["meta"]))
    b0, b3 = FP.box(z["t0_prior"], z["spacing_t0"]), FP.box(z["bed"], z["spacing_t3"])
    s, f = m["scores"], m["features"]
    plt.rcParams.update({"font.size": 10})
    fig = plt.figure(figsize=(7.2, 5.3), facecolor="white")
    titles = ["(a) Before chemotherapy (T0)\nwith tumour outline", "(b) Before surgery (T3)", "(c) T0 registered to T3\n(magenta T0, green T3)",
              "(d) Tumour bed (yellow) and\nresidual enhancement (cyan)", "(e) Siamese CNN input:\nT3 crop with the bed"]
    W, H = 0.30, 0.34
    pos = [(0.02, 0.56), (0.35, 0.56), (0.68, 0.56), (0.02, 0.10), (0.35, 0.10)]
    for i, (x, y) in enumerate(pos):
        ax = fig.add_axes([x, y, W, H]); ax.axis("off"); ax.set_title(titles[i], fontsize=9.5, color=FP.INK, linespacing=1.15)
        if i < 4:
            FP.panel(ax, i, z, b0, b3)
        else:
            ax.imshow(FP.norm(z["crop_t3"].astype(float)), cmap="gray"); ax.contour(z["crop_bed"], [0.5], colors="#ffd400", linewidths=1.2)
    ax = fig.add_axes([0.68, 0.10, 0.30, H]); ax.axis("off")
    ax.set_title("(f) Features, fusion and the\ncalibrated decision", fontsize=9.5, color=FP.INK, linespacing=1.15)
    ax.add_patch(FancyBboxPatch((0.02, 0.02), 0.96, 0.96, boxstyle="round,pad=0.0,rounding_size=0.05", fc="#f4f6f7", ec="#cfd5db", lw=1.0,
                                transform=ax.transAxes))
    rows_ = [("Residual FTV in bed", f"{f['bed_resid_ftv_ml']:.2f} mL"), ("FTV T0 → T3", f"{f['T0_ftv_ml']:.0f} → {f['T3_ftv_ml']:.1f} mL"),
             ("Tabular score", f"{s['tab']:.2f}"), ("CNN score", f"{s['deep']:.2f}"), ("ANCHOR (fused)", f"{s['fused']:.2f}"),
             ("Threshold λ (α = 0.10)", "0.476"), ("Pathology at surgery", "residual")]
    for j, (k, v) in enumerate(rows_):
        yy = 0.89 - j * 0.1
        ax.text(0.08, yy, k, fontsize=8.5, color=FP.MUTED, transform=ax.transAxes, va="center")
        ax.text(0.92, yy, v, fontsize=8.5, color=FP.INK, transform=ax.transAxes, va="center", ha="right")
    ax.add_patch(FancyBboxPatch((0.08, 0.06), 0.84, 0.17, boxstyle="round,pad=0.0,rounding_size=0.04", fc="#fdecea", ec="#c0392b", lw=1.0,
                                transform=ax.transAxes))
    ax.text(0.5, 0.145, "Not cleared  →  surgery", fontsize=9, color="#922b21", transform=ax.transAxes, ha="center", va="center", weight="bold")
    out = ROOT / "slides/update3/fig"; out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "recap_pipeline.png", dpi=250); plt.close(fig)


if __name__ == "__main__":
    import sys
    recap_pipeline()
    print(subgroup())
    crop = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/derived_ispy1/crops/ISPY1_1128.npz"
    if crop.exists():
        print("failure example: T3 FTV voxels (crop, slice) =", failure_example(crop))
