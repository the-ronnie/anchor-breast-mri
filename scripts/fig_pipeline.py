"""Report figure: the ANCHOR pipeline on one real case (I-SPY 2 157270, demo case file built from the pipeline's
--demo-stages output). Outputs: report/figures/fig_pipeline.png (one wide row, slides / README) and
report/figures/fig_pipeline_paper.png (two rows sized for a page-width figure in the report)."""
import json
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INK, TEAL, MUTED = "#1f2a37", "#00897b", "#5b6673"


def norm(a):
    a = np.asarray(a, float); lo, hi = np.percentile(a, 1), np.percentile(a, 99.5)
    return np.clip((a - lo) / (hi - lo + 1e-9), 0, 1)


def box(m, sp, half=60):
    m = np.asarray(m, bool)
    (y0, x0), (y1, x1) = np.argwhere(m).min(0), np.argwhere(m).max(0)
    cy, cx = (y0 + y1) // 2, (x0 + x1) // 2; h = int(max(half / sp[0], (max(y1 - y0, x1 - x0) // 2) + 10))
    return slice(max(cy - h, 0), cy + h), slice(max(cx - h, 0), cx + h)


def main():
    z = np.load(ROOT / "app/demo_cases/ISPY2-157270.anchor.npz"); m = json.loads(str(z["meta"]))
    b0, b3 = box(z["t0_prior"], z["spacing_t0"]), box(z["bed"], z["spacing_t3"])
    fig = plt.figure(figsize=(16, 4.0), facecolor="white")
    W, top, h = 0.11, 0.17, 0.62
    xs = [0.008, 0.133, 0.258, 0.383, 0.508]
    titles = ["1  Before chemo (T0)\nexpert tumour outline", "2  Before surgery (T3)", "3  Register T0 → T3\n(overlay)",
              "4  Tumour bed\n+ residue", "5  Siamese 3D CNN\n(occlusion)"]
    for i, (x, t) in enumerate(zip(xs, titles)):
        ax = fig.add_axes([x, top, W, h]); ax.axis("off"); ax.set_title(t, fontsize=10.5, color=INK)
        if i == 0:
            ax.imshow(norm(z["t0_early"][b0]), cmap="gray"); ax.contour(z["t0_prior"][b0], [0.5], colors="#39d353", linewidths=1.6)
        elif i == 1:
            ax.imshow(norm(z["t3_early"][b3]), cmap="gray")
        elif i == 2:
            t3 = norm(z["t3_early"][b3]); t0 = norm(z["t0_on_t3_registered"][b3])
            ax.imshow(np.dstack([t0, t3, t0])); ax.contour(z["bed0"][b3], [0.5], colors="white", linewidths=1.2)
        elif i == 3:
            ax.imshow(norm(z["t3_early"][b3]), cmap="gray"); ax.contour(z["bed"][b3], [0.5], colors="#ffd400", linewidths=1.6)
            ax.contour(z["t3_ftv"][b3], [0.5], colors="#00e5ff", linewidths=1.0)
        else:  # occlusion map (X5b) on the crop's largest-bed slice; Grad-CAM proved unfaithful for this network
            o = np.load(ROOT / "preds/x5b_occlusion_157270.npz")
            v = np.clip(np.nan_to_num(o["occlusion"][int(o["k"])].astype(float)), 0, None)
            ax.imshow(norm(z["crop_t3"].astype(float)), cmap="gray")
            ax.imshow(np.ma.masked_less(v / (v.max() + 1e-9), 0.2), cmap="jet", alpha=0.45, vmin=0, vmax=1)
            ax.contour(z["crop_bed"], [0.5], colors="white", linewidths=0.8); ax.contour(z["crop_ftv3"], [0.5], colors="#00e5ff", linewidths=0.8)
    # right side: features -> fusion -> certified decision
    s = m["scores"]; f = m["features"]
    txt = [(0.645, "6  Tumour-bed features\n" f"residue in bed: {f['bed_resid_ftv_ml']:.2f} mL\n" f"volume: {f['T0_ftv_ml']:.0f} → {f['T3_ftv_ml']:.1f} mL\n"
            f"tabular score: {s['tab']:.2f}"),
           (0.81, "7  Fusion + certified rule\n" f"ANCHOR score: {s['fused']:.2f}\n" "threshold (α = 10%): 0.476\n" "→ SURGERY")]
    for x, t in txt:
        ax = fig.add_axes([x, top + 0.1, 0.15, 0.42]); ax.axis("off")
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.02,rounding_size=0.06", fc="#eef6f5" if x > 0.75 else "#f4f5f7",
                                    ec=TEAL if x > 0.75 else "#cfd5db", lw=1.5, transform=ax.transAxes))
        ax.text(0.07, 0.9, t, va="top", fontsize=10.5, color=INK, transform=ax.transAxes, linespacing=1.55)
    for x0, x1 in zip([x + W for x in xs] + [0.795], xs[1:] + [0.645, 0.81]):
        fig.patches.append(FancyArrowPatch((x0 + 0.002, top + h / 2), (x1 - 0.002, top + h / 2), transform=fig.transFigure,
                                           arrowstyle="-|>", mutation_scale=14, color=MUTED, lw=1.4))
    fig.text(0.008, 0.03, f"Real pipeline outputs for one I-SPY 2 patient with residual cancer at surgery ({m['subtype']}). "
             "\nOverlay: magenta = T0, green = T3; bed yellow, enhancement cyan. Steps 1–4: imaging pipeline; 5–7: models and the conformal threshold.",
             fontsize=10, color=MUTED)
    fig.savefig(ROOT / "report/figures/fig_pipeline.png", dpi=150); plt.close(fig)


def panel(ax, i, z, b0, b3):
    if i == 0:
        ax.imshow(norm(z["t0_early"][b0]), cmap="gray"); ax.contour(z["t0_prior"][b0], [0.5], colors="#39d353", linewidths=1.4)
    elif i == 1:
        ax.imshow(norm(z["t3_early"][b3]), cmap="gray")
    elif i == 2:
        t3 = norm(z["t3_early"][b3]); t0 = norm(z["t0_on_t3_registered"][b3])
        ax.imshow(np.dstack([t0, t3, t0])); ax.contour(z["bed0"][b3], [0.5], colors="white", linewidths=1.0)
    elif i == 3:
        ax.imshow(norm(z["t3_early"][b3]), cmap="gray"); ax.contour(z["bed"][b3], [0.5], colors="#ffd400", linewidths=1.4)
        ax.contour(z["t3_ftv"][b3], [0.5], colors="#00e5ff", linewidths=0.9)
    else:
        o = np.load(ROOT / "preds/x5b_occlusion_157270.npz")
        v = np.clip(np.nan_to_num(o["occlusion"][int(o["k"])].astype(float)), 0, None)
        ax.imshow(norm(z["crop_t3"].astype(float)), cmap="gray")
        ax.imshow(np.ma.masked_less(v / (v.max() + 1e-9), 0.2), cmap="jet", alpha=0.45, vmin=0, vmax=1)
        ax.contour(z["crop_bed"], [0.5], colors="white", linewidths=0.8); ax.contour(z["crop_ftv3"], [0.5], colors="#00e5ff", linewidths=0.8)


def main_paper():
    z = np.load(ROOT / "app/demo_cases/ISPY2-157270.anchor.npz"); m = json.loads(str(z["meta"]))
    b0, b3 = box(z["t0_prior"], z["spacing_t0"]), box(z["bed"], z["spacing_t3"])
    s, f = m["scores"], m["features"]
    plt.rcParams.update({"font.size": 9})
    fig = plt.figure(figsize=(7.2, 5.3), facecolor="white")
    titles = ["(a) Pre-treatment MRI (T0)\nwith tumour outline", "(b) Pre-surgery MRI (T3)", "(c) T0 registered to T3\n(magenta T0, green T3)",
              "(d) Tumour bed (yellow) and\nresidual enhancement (cyan)", "(e) Siamese CNN: occlusion\nmap (where the score depends)"]
    W, H = 0.30, 0.34
    pos = [(0.02, 0.56), (0.35, 0.56), (0.68, 0.56), (0.02, 0.10), (0.35, 0.10)]
    for i, (x, y) in enumerate(pos):
        ax = fig.add_axes([x, y, W, H]); ax.axis("off"); ax.set_title(titles[i], fontsize=8.5, color=INK, linespacing=1.15)
        panel(ax, i, z, b0, b3)
    ax = fig.add_axes([0.68, 0.10, 0.30, H]); ax.axis("off")
    ax.set_title("(f) Features, fusion and the\ncertified decision", fontsize=8.5, color=INK, linespacing=1.15)
    ax.add_patch(FancyBboxPatch((0.02, 0.02), 0.96, 0.96, boxstyle="round,pad=0.0,rounding_size=0.05", fc="#f4f6f7", ec="#cfd5db", lw=1.0,
                                transform=ax.transAxes))
    rows = [("Residual FTV in bed", f"{f['bed_resid_ftv_ml']:.2f} mL"), ("FTV T0 → T3", f"{f['T0_ftv_ml']:.0f} → {f['T3_ftv_ml']:.1f} mL"),
            ("Tabular score", f"{s['tab']:.2f}"), ("CNN score", f"{s['deep']:.2f}"), ("ANCHOR (fused)", f"{s['fused']:.2f}"),
            ("Threshold λ (α = 0.10)", "0.476"), ("Pathology at surgery", "residual")]
    for j, (k, v) in enumerate(rows):
        yy = 0.89 - j * 0.1
        ax.text(0.08, yy, k, fontsize=8, color=MUTED, transform=ax.transAxes, va="center")
        ax.text(0.92, yy, v, fontsize=8, color=INK, transform=ax.transAxes, va="center", ha="right")
    ax.add_patch(FancyBboxPatch((0.08, 0.06), 0.84, 0.17, boxstyle="round,pad=0.0,rounding_size=0.04", fc="#fdecea", ec="#c0392b", lw=1.0,
                                transform=ax.transAxes))
    ax.text(0.5, 0.145, "Not cleared  →  surgery", fontsize=8.5, color="#922b21", transform=ax.transAxes, ha="center", va="center",
            weight="bold")
    fig.savefig(ROOT / "report/figures/fig_pipeline_paper.png", dpi=300); plt.close(fig)


if __name__ == "__main__":
    main()
    main_paper()
