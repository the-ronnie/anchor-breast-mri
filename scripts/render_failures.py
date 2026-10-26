"""Render image overlays for the failure cases in reports/tier4_failures.csv (run where the crops are, i.e. on Ada).

Each panel: T0 early (warped to T3) with T0 FTV, T3 early with tumour bed (yellow), T3 FTV (cyan), nnU-Net T3 (red),
and T3 SER map inside the bed, at the bed slice with the most residual FTV (or the largest bed area).
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CROPS = {"ispy2_test": ROOT / "data/derived/crops", "ispy1": ROOT / "data/derived_ispy1/crops"}
out = ROOT / "reports/failures"
out.mkdir(parents=True, exist_ok=True)
F = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else ROOT / "reports/tier4_failures.csv")
for _, r in F.iterrows():
    z = np.load(CROPS[r.cohort] / f"{r.patient_id}.npz")
    bed, ftv = z["bed"].astype(bool), z["ftv_t3"].astype(bool)
    score = (ftv & bed).sum((1, 2)) if (ftv & bed).any() else bed.sum((1, 2))
    k = int(np.argmax(score))
    pre, early, late = (z[f"t3_{p}"].astype(float) for p in ("pre", "early", "late"))
    ser = np.where(bed, np.clip((early - pre) / np.where(np.abs(late - pre) < 1, np.nan, late - pre), 0, 2), np.nan)
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.8))
    ax[0].imshow(z["t0_early"][k].astype(float), cmap="gray"); ax[0].contour(z["ftv_t0w"][k], [0.5], colors="lime")
    ax[0].set_title("T0 early (warped), FTV green")
    ax[1].imshow(early[k], cmap="gray"); ax[1].contour(bed[k], [0.5], colors="yellow")
    shown = ["bed yellow"]  # name only the overlays actually drawn on this slice
    if ftv[k].any():
        ax[1].contour(ftv[k], [0.5], colors="cyan"); shown.append("FTV cyan")
    else:
        shown.append("no FTV on this slice")
    if "nn_t3" in z.files and z["nn_t3"][k].any():
        ax[1].contour(z["nn_t3"][k], [0.5], colors="red"); shown.append("nnU-Net red")
    ax[1].set_title("T3: " + ", ".join(shown))
    ax[2].imshow(early[k], cmap="gray"); im = ax[2].imshow(ser[k], cmap="magma", vmin=0, vmax=1.6, alpha=0.8)
    ax[2].set_title("T3 SER in bed (>1.1 = washout)"); fig.colorbar(im, ax=ax[2], fraction=0.046)
    for a in ax:
        a.axis("off")
    fig.suptitle(f"{r.cohort} {r.patient_id} ({r.subtype}): residual disease, cleared (score {r.score:.3f} < λ {r.lam:.3f})")
    fig.tight_layout(); fig.savefig(out / f"{r.cohort}_{r.patient_id}.png", dpi=90); plt.close(fig)
    print("ok", r.patient_id, flush=True)
