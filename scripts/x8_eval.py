"""X8 (evaluation): which acquisition shifts break the certified rule-out? I-SPY 2 cal only (no test data).

Input: preds/x8_perturb.csv (scripts/x8_perturb.py on Ada). For each perturbation:
  deep   frozen Siamese seed-mean probability on the perturbed crops
  tab    frozen ANCHOR-tab-core re-scored with its 4 bed-kinetic inputs shifted by the crop-measured change
         (perturbed - unperturbed crop value; the other 11 inputs come from masks and are unchanged)
  fused  the frozen stacker on [logit tab, logit deep]
Thresholds: CRC alpha = 0.10 on the *unperturbed* cal scores (what a deployed model would use); then realised FNR
and % pCR cleared on the perturbed cal patients (paired with the unperturbed run).
Outputs: reports/x8_robustness.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from c6_deferral_signals import logit, stacker  # noqa: E402
from p4_abbreviated import fit  # noqa: E402
from v2_evaluate import CORE, merged  # noqa: E402

KIN = {"crop_pe_mean": "bed_T3_pe_mean", "crop_pe_p95": "bed_T3_pe_p95", "crop_ser_mean": "bed_T3_ser_mean", "crop_washout": "bed_T3_washout"}
LABEL = {"noise": "noise (sd × pre-contrast sd)", "zblur": "slice blur (mm)", "lowres": "in-plane resolution (zoom)",
         "enh": "enhancement strength (×)", "late": "late-phase timing (×)", "bias": "bias field (amplitude)"}


def main():
    P = pd.read_csv(ROOT / "preds/x8_perturb.csv")
    P["patient_id"] = P.patient_id.astype(str)
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id")
    tr, ca = d2[d2.split == "train"], d2[d2.split == "cal"].set_index("patient_id")
    sc_tab = fit(tr, CORE)
    st = stacker()
    base = P[P.pert == "none"].set_index("patient_id")
    deep_ref = pd.read_csv(ROOT / "preds/anchor.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id").score
    chk = float(np.abs(base.deep - deep_ref.reindex(base.index)).max())
    ids = base.index.intersection(ca.index)
    y = ca.loc[ids, "y"].values.astype(int)

    def scores(pert):
        q = P[P.pert == pert].set_index("patient_id").loc[ids]
        f = ca.loc[ids].copy()
        for c, col in KIN.items():
            f[col] = f[col] + (q[c] - base.loc[ids, c])
        t = sc_tab(f.reset_index())
        fu = st.predict_proba(np.c_[logit(t), logit(q.deep.values)])[:, 1]
        return {"tab": t, "deep": q.deep.values, "fused": fu}

    s0 = scores("none")
    lam = {k: crc_threshold(v[y == 1], 0.10) for k, v in s0.items()}
    L = ["# X8: synthetic acquisition shifts (I-SPY 2 cal, frozen models)", "",
         f"{len(ids)} cal patients ({int(y.sum())} residual). Unperturbed deep scores reproduce preds/anchor.csv to {chk:.1e}. "
         "Thresholds from the unperturbed cal scores (CRC α = 0.10), applied to the perturbed scans. Masks unchanged.", "",
         "| Perturbation | Level | Fused: AUROC | Fused: FNR | Fused: % pCR cleared | Tab-core: FNR / % pCR | Deep: FNR / % pCR |",
         "|---|---|---|---|---|---|---|"]
    for pert in P.pert.unique():
        s = s0 if pert == "none" else scores(pert)
        cells = {}
        for k in ("fused", "tab", "deep"):
            c = s[k] < lam[k]
            cells[k] = ((c & (y == 1)).sum() / (y == 1).sum(), (c & (y == 0)).sum() / (y == 0).sum())
        kind, lev = (pert.split("_") + [""])[:2]
        flag = lambda f: f"**{f:.3f}**" if f > 0.15 else f"{f:.3f}"  # noqa: E731
        L.append(f"| {LABEL.get(kind, 'none')} | {lev} | {roc_auc_score(y, s['fused']):.3f} | {flag(cells['fused'][0])} | "
                 f"{100 * cells['fused'][1]:.0f}% | {flag(cells['tab'][0])} / {100 * cells['tab'][1]:.0f}% | "
                 f"{flag(cells['deep'][0])} / {100 * cells['deep'][1]:.0f}% |")
    L += ["", "Bold = realised FNR above 0.15 (the guarantee is clearly broken on these patients).", ""]
    (ROOT / "reports/x8_robustness.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
