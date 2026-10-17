"""ANCHOR demo (Gradio): look at one patient's T0 / T3 MRI, tumour bed and the certified rule-out decision.

Uses only files the project already produces: crops (data/derived*/crops/<pid>.npz), features, frozen prediction
files (preds/) and the I-SPY 2 calibration scores for the conformal threshold. Cohorts are shown when their crops are
present locally (NACT-Pilot crops are on the laptop; copy I-SPY 2 / I-SPY 1 crops from Ada on the LAN to add them).
Run:  python app/anchor_demo.py   (then open the printed local URL)
"""
import json
import sys
from pathlib import Path

import gradio as gr
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.features.radiomics_lite import maps  # noqa: E402

CAL = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").query("split == 'cal'")
CAL_POS = CAL.score[CAL.y == 1].values
QC_MIN = 0.1  # registration-QC deferral (C1)


def load_cohorts():
    out = {}
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").query("split == 'test'")
    tab = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv").set_index("patient_id").score
    deep = pd.read_csv(ROOT / "preds/anchor.csv").set_index("patient_id").score
    i2 = fz[["patient_id", "y", "subtype", "score"]].rename(columns={"score": "fused"})
    i2 = i2.assign(tab=i2.patient_id.map(tab), deep=i2.patient_id.map(deep), patient_id=i2.patient_id.astype(str))
    out["I-SPY 2 test"] = (i2, ROOT / "data/derived")
    for name, f, der in (("I-SPY 1", "ext_ispy1_scores.csv", "data/derived_ispy1"), ("NACT-Pilot", "ext_nact_scores.csv", "data/derived_nact")):
        p = ROOT / "preds" / f
        if p.exists():
            e = pd.read_csv(p).rename(columns={"ANCHOR_fused": "fused", "ANCHOR_tab_core": "tab", "anchor": "deep"})
            out[name] = (e[["patient_id", "y", "subtype", "fused", "tab", "deep"]].assign(patient_id=lambda x: x.patient_id.astype(str)),
                         ROOT / der)
    keep = {}
    for name, (d, der) in out.items():
        have = {p.stem for p in (der / "crops").glob("*.npz")}
        d = d[d.patient_id.isin(have) & d.fused.notna()]
        if len(d):
            keep[name] = (d.reset_index(drop=True), der)
    return keep


COHORTS = load_cohorts()


def features(der, pid):
    j = der / "features" / f"{pid}.json"
    if j.exists():
        return json.loads(j.read_text())
    t = der / "features_table.csv"
    if t.exists():
        f = pd.read_csv(t)
        r = f[f.pid.astype(str) == pid]
        if len(r):
            return r.iloc[0].to_dict()
    return {}


def figure(der, pid, z_idx):
    z = np.load(der / "crops" / f"{pid}.npz")
    bed = z["bed"].astype(bool)
    if z_idx is None or z_idx < 0:
        z_idx = int(np.argmax(bed.sum((1, 2)))) if bed.any() else bed.shape[0] // 2
    mp = maps(z["t3_pre"], z["t3_early"], z["t3_late"])
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.9))
    ax[0].imshow(z["t0_early"][z_idx].astype(float), cmap="gray"); ax[0].set_title("Before NAC (T0, registered to T3)", fontsize=9)
    if z["ftv_t0w"][z_idx].any():
        ax[0].contour(z["ftv_t0w"][z_idx], [0.5], colors="lime", linewidths=1)
    ax[1].imshow(z["t3_early"][z_idx].astype(float), cmap="gray"); ax[1].set_title("Before surgery (T3)", fontsize=9)
    ax[1].contour(bed[z_idx], [0.5], colors="yellow", linewidths=1)
    if z["ftv_t3"][z_idx].any():
        ax[1].contour(z["ftv_t3"][z_idx], [0.5], colors="cyan", linewidths=1)
    ser = np.where(bed, mp["ser"], np.nan)[z_idx]
    ax[2].imshow(z["t3_early"][z_idx].astype(float), cmap="gray")
    im = ax[2].imshow(ser, cmap="magma", vmin=0, vmax=1.6); ax[2].set_title("T3 washout (SER) inside the tumour bed", fontsize=9)
    fig.colorbar(im, ax=ax[2], fraction=0.046)
    for a in ax:
        a.axis("off")
    fig.suptitle(f"{pid}, slice {z_idx}: green = tumour before NAC, yellow = tumour bed, cyan = enhancing tissue at T3", fontsize=9)
    fig.tight_layout()
    return fig, z_idx


def decide(cohort, pid, alpha, z_idx, reveal):
    d, der = COHORTS[cohort]
    r = d[d.patient_id == pid].iloc[0]
    f = features(der, pid)
    lam = crc_threshold(CAL_POS, alpha)
    qc = float(f.get("reg_qc_voi_dice", np.nan))
    if r.fused < lam and np.isfinite(qc) and qc < QC_MIN:
        dec = "DEFER — registration failed (tumour bed may be misplaced): standard work-up"
    elif r.fused < lam:
        dec = "CLEAR for biopsy work-up — residual disease excluded at the certified miss rate"
    else:
        dec = "SURGERY — residual disease cannot be excluded"
    fig, z_idx = figure(der, pid, None if z_idx is None else int(z_idx))
    lines = [f"### Decision: {dec}", "",
             f"- ANCHOR risk of residual disease: **{r.fused:.3f}** (threshold λ = {lam:.3f} for a certified miss rate ≤ {alpha:.0%})",
             f"- Components: tabular (volume, shape, tumour bed) {r.tab:.3f}; Siamese CNN {r.deep:.3f}; subtype {r.subtype}",
             f"- Residual enhancing tissue inside the bed: {f.get('bed_resid_ftv_ml', float('nan')):.2f} mL "
             f"(T0 tumour {f.get('T0_ftv_ml', float('nan')):.1f} mL → T3 {f.get('T3_ftv_ml', float('nan')):.2f} mL)",
             f"- Registration QC (warped-VOI Dice): {qc:.2f}" + (" — **failed**" if np.isfinite(qc) and qc < QC_MIN else ""),
             "", "*Guarantee: among patients who still have cancer, at most α are cleared on average (conformal risk control, "
             "I-SPY 2 calibration; held on I-SPY 2 test, I-SPY 1 and NACT-Pilot). It is a triage to biopsy, not a decision to skip surgery.*"]
    if reveal:
        lines += ["", f"**Pathology:** {'residual disease' if r.y == 1 else 'pCR (no residual cancer)'}"]
    return "\n".join(lines), fig, z_idx


def patients(cohort):
    ids = list(COHORTS[cohort][0].patient_id)
    return gr.update(choices=ids, value=ids[0])


with gr.Blocks(title="ANCHOR demo") as demo:
    gr.Markdown("# ANCHOR: certified MRI rule-out of residual breast cancer after chemotherapy\n"
                "Pick a patient; adjust the allowed miss rate α to see the certified threshold move. Research demo on public data.")
    with gr.Row():
        cohort = gr.Dropdown(list(COHORTS), value=list(COHORTS)[0], label="Cohort")
        pid = gr.Dropdown(list(COHORTS[list(COHORTS)[0]][0].patient_id), label="Patient")
        alpha = gr.Slider(0.02, 0.20, value=0.10, step=0.01, label="Allowed miss rate α")
        reveal = gr.Checkbox(False, label="Reveal pathology")
    zslice = gr.Slider(0, 95, value=48, step=1, label="Slice")
    out_md, out_fig = gr.Markdown(), gr.Plot()
    cohort.change(patients, cohort, pid)
    for comp in (pid, alpha, reveal):
        comp.change(lambda c, p, a, r: decide(c, p, a, None, r), [cohort, pid, alpha, reveal], [out_md, out_fig, zslice])
    zslice.release(decide, [cohort, pid, alpha, zslice, reveal], [out_md, out_fig, zslice])
    demo.load(lambda c, p, a, r: decide(c, p, a, None, r), [cohort, pid, alpha, reveal], [out_md, out_fig, zslice])

if __name__ == "__main__":
    print("cohorts with local crops:", {k: len(v[0]) for k, v in COHORTS.items()})
    demo.launch(server_name="127.0.0.1")
