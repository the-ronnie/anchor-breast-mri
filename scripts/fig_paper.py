"""Page-width versions of the report figures (6.5 in wide, 8-9 pt text, 300 dpi), redrawn from saved outputs.
The original figures in reports/ (made for slides and the per-experiment reports) are left unchanged.
Outputs: report/figures/paper/{consort,segshift,recertify,trajectories,occlusion}.png
Run: python scripts/fig_paper.py   (needs data/ for the trajectory and segmentation-shift panels)
"""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report/figures/paper"
INK, MUTED, TEAL, ORANGE, GREY = "#1f2a37", "#5b6673", "#00897b", "#d35400", "#7f8c8d"
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
SUBL = {"HR+/HER2-": "HR+/HER2−", "HR+/HER2+": "HR+/HER2+", "HR-/HER2+": "HR−/HER2+", "TN": "TN"}
W = 6.5
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                     "legend.fontsize": 7, "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 300,
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.03})


def consort():
    fig, ax = plt.subplots(figsize=(W, 3.6)); ax.set_xlim(0, 31); ax.set_ylim(0, 15.6); ax.axis("off")

    def box(x, y, t, w=9.6, h=1.5, fc="#f4f6f8"):
        ax.add_patch(plt.Rectangle((x - w / 2, y - h / 2), w, h, fc=fc, ec="#33415c", lw=0.7))
        ax.text(x, y, t, ha="center", va="center", fontsize=6.3, color=INK, linespacing=1.25)

    def arrow(x, y0, y1, x1=None):
        ax.annotate("", (x if x1 is None else x1, y1), (x, y0), arrowprops=dict(arrowstyle="-|>", lw=0.6, color="#33415c", mutation_scale=7))

    def side(x, y, t):
        ax.text(x, y, t, ha="left", va="center", fontsize=6, color=MUTED)

    cols = [(5.0, "I-SPY 2 (development)"), (15.5, "Four-visit extension"), (26.0, "I-SPY 1 (external test)")]
    for x, t in cols:
        ax.text(x, 15.1, t, ha="center", fontsize=7.4, weight="bold", color=INK)
    ys = [13.4, 11.2, 9.0, 6.8, 4.6]
    dev = ["Imaging Cohort 1 clinical sheet\nn = 985", "Found in IDC (719 + 266)\nn = 985",
           "With a pre-surgery (T3) MRI\nn = 870", "T0 / T3 masks, outcome known\nn = 865 (34% pCR)",
           "Processed by the pipeline\nn = 865"]
    for y, t in zip(ys, dev):
        box(5.0, y, t)
    for a, b in zip(ys[:-1], ys[1:]):
        arrow(5.0, a - 0.75, b + 0.75)
    side(5.3, 10.1, "115 without a T3 study"); side(5.3, 7.9, "5 without T0/T3 masks")
    for i, (t, n) in enumerate((("train", "517"), ("cal", "173"), ("test", "175"))):
        x = 5.0 + (i - 1) * 3.1
        box(x, 1.9, f"{t}\n{n}", w=2.7, h=1.3, fc="#e6f2ef"); arrow(5.0, 3.87, 2.55, x)
    ax.text(5.0, 0.5, "frozen split, stratified by subtype × pCR", ha="center", fontsize=6, color=MUTED)
    for y, t in zip((11.2, 9.0, 6.8), ("Development patients with\nDCE and masks at each visit", "T1 (≈ 3 weeks): 850\nT2 (≈ 12 weeks): 826",
                                         "All four visits T0–T3\nn = 815")):
        box(15.5, y, t, fc="#fdf3e7")
    arrow(15.5, 11.2 - 0.75, 9.0 + 0.75); arrow(15.5, 9.0 - 0.75, 6.8 + 0.75)
    ext = ["IDC ispy1 collection\nn = 222", "T0 and T3 DCE with FTV masks\nn = 121", "≥ 3 DCE phases at both visits\nn = 117",
           "Outcome and receptor status\nn = 112 (82 residual, 30 pCR)"]
    for y, t in zip(ys, ext):
        box(26.0, y, t)
    for a, b in zip(ys[:3], ys[1:4]):
        arrow(26.0, a - 0.75, b + 0.75)
    side(26.3, 12.3, "101 missing a visit or series"); side(26.3, 10.1, "4 with 1–2 phases"); side(26.3, 7.9, "5 without labels")
    fig.savefig(OUT / "consort.png"); plt.close(fig)


def recertify():
    s = pd.read_csv(ROOT / "reports/a1_recertify.csv")
    names = {"ANCHOR_fused": "ANCHOR (fused)", "ANCHOR_tab_bed": "ANCHOR-tab (with BPE)", "B2_multifeature_subtype": "B2 (with BPE)"}
    lines = {"local": ("local CRC", "#1f77b4", "o-"), "pooled": ("pooled with I-SPY 2", "#2ca02c", "s-"),
             "mondrian": ("per-subtype local", "#ff7f0e", "^-"), "np_local": ("local, high-probability", "#d62728", "v-")}
    flat = {"ispy2": ("I-SPY 2 threshold", "#7f7f7f"), "weighted": ("label-free weighted", "#9467bd")}
    fig, ax = plt.subplots(2, 3, figsize=(W, 3.9), sharex=True, sharey="row")
    for j, (mod, title) in enumerate(names.items()):
        d = s[(s.model == mod) & (s.alpha == 0.10)]
        for k, (lab, c) in flat.items():
            r = d[(d.strategy == k) & (d.m == 0)]
            if len(r):
                ax[0, j].axhline(r.mean_fnr.iloc[0], color=c, ls="--", lw=0.9, label=lab)
                ax[1, j].axhline(100 * r.mean_yield_pcr.iloc[0], color=c, ls="--", lw=0.9)
        for k, (lab, c, st) in lines.items():
            r = d[d.strategy == k].sort_values("m")
            ax[0, j].plot(r.m, r.mean_fnr, st, color=c, ms=3, lw=1, label=lab)
            ax[1, j].plot(r.m, 100 * r.mean_yield_pcr, st, color=c, ms=3, lw=1)
        ax[0, j].axhline(0.10, color=INK, lw=0.7); ax[0, j].set_title(title)
        ax[1, j].set_xlabel("labelled local patients (m)")
    ax[0, 0].set_ylabel("mean miss rate (FNR)"); ax[1, 0].set_ylabel("pCR cleared (%)")
    h, lab = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(OUT / "recertify.png"); plt.close(fig)


def longitudinal():
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
    import b_longitudinal as B  # noqa: E402
    d = B.load()
    curve = B.b3(d, [])
    if "pcr" not in d:
        d["pcr"] = 1 - d.y
    tps = list(curve)
    fig, ax = plt.subplots(figsize=(4.4, 2.8))
    ax.plot(tps, [100 * curve[t]["all"][0] for t in tps], "o-", lw=1.8, color=INK, label="pCR, all")
    for s, c in zip(SUBS, ("#4c72b0", "#55a868", "#8172b2", "#c44e52")):
        ax.plot(tps, [100 * curve[t][s][0] for t in tps], ".--", lw=0.9, color=c, label=f"pCR, {SUBL[s]}")
    ax.plot(tps, [100 * curve[t]["all"][1] for t in tps], "s-", lw=1.2, color=ORANGE, label="residual, all")
    ax.set_ylabel("patients with segmented\n“tumour” > 0.1 mL (%)"); ax.set_ylim(0, 105)
    ax.legend(loc="lower left", ncol=2, frameon=False)
    fig.savefig(OUT / "segshift.png"); plt.close(fig)
    fig, ax = plt.subplots(2, 2, figsize=(W, 4.2), sharex=True, sharey=True)
    for a, s in zip(ax.ravel(), SUBS):
        for g, c, lab in ((1, TEAL, "pCR"), (0, ORANGE, "residual")):
            x = d[(d.subtype == s) & (d.pcr == g)]
            med = [x[f"{tp}_ftv_ml"].median() for tp in B.V]
            q1 = [x[f"{tp}_ftv_ml"].quantile(0.25) for tp in B.V]; q3 = [x[f"{tp}_ftv_ml"].quantile(0.75) for tp in B.V]
            a.plot(B.V, med, "o-", color=c, ms=3.5, lw=1.3, label=f"{lab} (n = {len(x)})"); a.fill_between(B.V, q1, q3, color=c, alpha=0.15, lw=0)
        a.set_yscale("symlog", linthresh=0.1); a.set_title(SUBL[s]); a.legend(frameon=False, loc="lower left")
        a.grid(axis="y", color="#eef0f2")
    for a in ax[:, 0]:
        a.set_ylabel("FTV (mL), median and IQR")
    fig.tight_layout(); fig.savefig(OUT / "trajectories.png"); plt.close(fig)


def occlusion():
    z = np.load(ROOT / "app/demo_cases/ISPY2-157270.anchor.npz")
    o = np.load(ROOT / "preds/x5b_occlusion_157270.npz"); k = int(o["k"])
    img = z["crop_t3"].astype(float); img = np.clip((img - np.percentile(img, 1)) / (np.percentile(img, 99.5) - np.percentile(img, 1)), 0, 1)
    panels = [(None, "(a) Pre-surgery MRI: tumour bed (yellow),\nenhancing tissue (cyan)"),
              (o["occlusion"][k], "(b) Occlusion: drop in P(residual)\nwhen a region is blanked"),
              (o["cam4"][k], "(c) Grad-CAM, last layer\n(16 mm cells)")]
    fig, ax = plt.subplots(1, 3, figsize=(W, 2.5))
    for a, (mp, t) in zip(ax, panels):
        a.imshow(img, cmap="gray"); a.axis("off"); a.set_title(t, fontsize=7.8, linespacing=1.2)
        if mp is not None:
            v = np.clip(np.nan_to_num(mp.astype(float)), 0, None)
            a.imshow(np.ma.masked_less(v / (v.max() + 1e-9), 0.2), cmap="jet", alpha=0.45, vmin=0, vmax=1)
        a.contour(z["crop_bed"], [0.5], colors="#ffd400", linewidths=0.9); a.contour(z["crop_ftv3"], [0.5], colors="#00e5ff", linewidths=0.7)
    fig.tight_layout(); fig.savefig(OUT / "occlusion.png"); plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (consort, recertify, occlusion, longitudinal):
        f(); print("done", f.__name__, flush=True)


if __name__ == "__main__":
    main()
