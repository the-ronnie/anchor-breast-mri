"""X5 (deep, evaluation): summarise preds/x5_attention.csv (scripts/x5_deep_attention.py) by outcome and decision.

Groups (I-SPY 2 cal and I-SPY 1; threshold = frozen ANCHOR (fused) CRC alpha = 0.10 on I-SPY 2 cal):
pCR cleared, residual missed (cleared), residual flagged, pCR flagged. Per group: Grad-CAM share inside the bed vs the
bed's share of the volume (enrichment = ratio), and the occlusion effect (probability change when the bed / a
same-size control region is blanked). Figure: largest-bed slice with the T3 Grad-CAM for example cal patients.
Outputs: reports/x5_deep.md, reports/fig_x5_gradcam.png
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402


def main():
    a = pd.read_csv(ROOT / "preds/x5_attention.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    lam = crc_threshold(fz[(fz.split == "cal") & (fz.y == 1)].score.values, 0.10)
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "ANCHOR_fused"]].rename(columns={"ANCHOR_fused": "score"})
    lab = pd.concat([fz[fz.split == "cal"][["patient_id", "y", "score"]], e])
    deep = pd.read_csv(ROOT / "preds/anchor.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id").score
    d = a.merge(lab, on="patient_id")
    d["group"] = np.select([(d.score < lam) & (d.y == 0), (d.score < lam) & (d.y == 1), (d.score >= lam) & (d.y == 1)],
                           ["pCR cleared", "residual missed", "residual flagged"], "pCR flagged")
    d["enrich_t3"] = d.cam_t3_in_bed / d.bed_frac_volume
    d["enrich_t0"] = d.cam_t0_in_bed / d.bed_frac_volume
    d["d_bed"], d["d_ctrl"] = d.p_occl_bed - d.p, d.p_occl_ctrl - d.p
    cal = d[d.cohort == "ispy2_cal"]
    r = np.corrcoef(cal.p, deep.reindex(cal.patient_id))[0, 1]
    L = ["# X5 (deep): where does the frozen Siamese look?", "",
         f"I-SPY 2 cal (n = {(d.cohort == 'ispy2_cal').sum()}) and I-SPY 1 (n = {(d.cohort == 'ispy1').sum()} labelled); 5 seeds averaged. "
         f"Sanity check: probabilities here (no flip TTA) vs preds/anchor.csv on cal: r = {r:.3f}. "
         "Occlusion sets the image channels inside the region to the patient's pre-contrast mean (0 after z-scoring).", "",
         "| Cohort | Group | n | Bed share of volume | Grad-CAM share in bed (T3 / T0) | Enrichment T3 / T0 | Δp, bed blanked | Δp, control blanked |",
         "|---|---|---|---|---|---|---|---|"]
    for coh in ("ispy2_cal", "ispy1"):
        for g in ("pCR cleared", "residual missed", "residual flagged", "pCR flagged"):
            x = d[(d.cohort == coh) & (d.group == g)]
            if not len(x):
                continue
            L.append(f"| {'I-SPY 2 cal' if coh == 'ispy2_cal' else 'I-SPY 1'} | {g} | {len(x)} | {100 * x.bed_frac_volume.median():.1f}% | "
                     f"{100 * x.cam_t3_in_bed.median():.1f}% / {100 * x.cam_t0_in_bed.median():.1f}% | {x.enrich_t3.median():.1f}× / {x.enrich_t0.median():.1f}× | "
                     f"{x.d_bed.median():+.3f} | {x.d_ctrl.median():+.3f} |")
    for coh in ("ispy2_cal", "ispy1"):
        x = d[d.cohort == coh].dropna(subset=["d_ctrl"])
        p = wilcoxon(x.d_bed, x.d_ctrl).pvalue
        pos = x[x.y == 1]; neg = x[x.y == 0]
        L += ["", f"**{'I-SPY 2 cal' if coh == 'ispy2_cal' else 'I-SPY 1'}:** median Grad-CAM enrichment in the bed {x.enrich_t3.median():.1f}× (T3), "
              f"{x.enrich_t0.median():.1f}× (T0); blanking the bed changes the probability by {x.d_bed.median():+.3f} vs {x.d_ctrl.median():+.3f} "
              f"for a same-size control region (Wilcoxon p = {p:.1e}); residual {pos.d_bed.median():+.3f}, pCR {neg.d_bed.median():+.3f}."]
    (ROOT / "reports/x5_deep.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    z = np.load(ROOT / "preds/x5_examples.npz")
    pick = []
    for g in ("pCR cleared", "residual missed", "residual flagged"):
        x = cal[cal.group == g].sort_values("p")
        pick += [(g, pid) for pid in x.patient_id.iloc[[0, len(x) // 2, -1]] if f"{pid}__img" in z.files] if len(x) >= 3 else \
            [(g, pid) for pid in x.patient_id if f"{pid}__img" in z.files]
    fig, ax = plt.subplots(3, 3, figsize=(9, 9.4))
    for k, (g, pid) in enumerate(pick[:9]):
        axk = ax.flat[k]
        img, bed, cam = (z[f"{pid}__{n}"].astype(float) for n in ("img", "bed", "cam"))
        axk.imshow(img, cmap="gray"); axk.imshow(np.ma.masked_less(cam / (cam.max() + 1e-9), 0.2), cmap="jet", alpha=0.45, vmin=0, vmax=1)
        axk.contour(bed, [0.5], colors="white", linewidths=0.8); axk.set_title(f"{g}\n{pid}", fontsize=8); axk.axis("off")
    for k in range(len(pick), 9):
        ax.flat[k].axis("off")
    fig.suptitle("Frozen ANCHOR Siamese: T3 Grad-CAM (colour) and tumour bed (white), largest-bed slice, I-SPY 2 cal", fontsize=9)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_x5_gradcam.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
