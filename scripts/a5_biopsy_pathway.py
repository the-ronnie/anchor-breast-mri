"""A5: MRI-AI + biopsy pathway, per 100 patients (clinical-impact table, extension X12 done properly).

Pathway: MRI rule decides who is offered image-guided biopsy instead of surgery; surgery is omitted only when the
biopsy also finds no residual disease. Biopsy is assumed 100% specific (a pCR patient never has a positive
biopsy) with sensitivity for residual disease taken from the trials (plug-in, not estimated here):
  core / VAB as in NRG-BR005 (Basik 2025)          50%
  MICRA (van Loevezijn 2020, FNR 37%)              63%
  intelligent VAB (Pfob 2022, FNR ~5%)             95%
Biopsy errors are assumed independent of the MRI score (optimistic: residue invisible on MRI may also be harder
to sample). MRI rules compared:
  ANCHOR (fused), CRC alpha = 0.10 (+ registration-QC deferral, C1)   thresholds from I-SPY 2 cal
  OPTIMIST-style imaging rule: largest residual enhancing component <= 10 mm and its SER <= 1.6
     (EJSO 2026 retrospective; recomputed from our T3 FTV features; no residual FTV counts as meeting it)
  biopsy everyone (no MRI triage)
Outputs: reports/a5_biopsy_pathway.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402

SENS = {"core (NRG-BR005) 50%": 0.50, "MICRA 63%": 0.63, "intelligent VAB 95%": 0.95}
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]


def cohorts():
    f2 = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    p2 = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").merge(f2, on="patient_id")
    lam = crc_threshold(p2[(p2.split == "cal") & (p2.y == 1)].score.values, 0.10)
    f1 = pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"})
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "ANCHOR_fused"]]
    p1 = e.rename(columns={"ANCHOR_fused": "score"}).merge(f1, on="patient_id")
    return {"I-SPY 2 test (n = 175)": p2[p2.split == "test"], "I-SPY 1 external (n = 112)": p1}, lam


def rules(d, lam):
    ld = d.T3_ftv_lcc_ld_mm.fillna(0)
    ser = d.T3_ftv_ser_mean.fillna(0)
    defer = d.reg_qc_voi_dice.fillna(0) < 0.1
    return {"ANCHOR α = 0.10": (d.score < lam).values,
            "ANCHOR α = 0.10 + QC deferral": ((d.score < lam) & ~defer).values,
            "OPTIMIST-style (≤ 10 mm, SER ≤ 1.6)": ((ld <= 10) & (ser <= 1.6)).values,
            "biopsy everyone": np.ones(len(d), bool)}


def per100(sel, y, sens):
    n = len(y)
    res, pcr = (y == 1), (y == 0)
    biopsies = sel.sum()
    missed = (sel & res).sum() * (1 - sens)            # residual cancer left in place
    avoided = (sel & pcr).sum()                         # unnecessary surgeries avoided (pCR, negative biopsy)
    return {"biopsies": 100 * biopsies / n, "avoided": 100 * avoided / n, "missed": 100 * missed / n,
            "pathway_fnr": missed / max(res.sum(), 1), "avoided_pcr": avoided / max(pcr.sum(), 1),
            "omitted": 100 * (avoided + missed) / n,
            "residual_among_omitted": missed / (avoided + missed) if (avoided + missed) else np.nan}


def main():
    C, lam = cohorts()
    L = ["# A5: MRI + biopsy pathway, per 100 patients", "",
         f"MRI rule thresholds from I-SPY 2 cal (λ = {lam:.3f} for ANCHOR at α = 0.10). Surgery is omitted only after a "
         "negative biopsy. Biopsy sensitivity is a plug-in from the trials; specificity assumed 100%; biopsy and MRI "
         "errors assumed independent (optimistic).", ""]
    for cname, d in C.items():
        y = d.y.values.astype(int)
        L += [f"## {cname}: {int((y == 0).sum())} pCR, {int((y == 1).sum())} residual", "",
              "| MRI rule | Biopsy | Biopsies / 100 | Surgeries avoided / 100 (pCR) | Cancers left in place / 100 | "
              "Pathway FNR | % of pCR spared surgery | Residual among omitted |",
              "|---|---|---|---|---|---|---|---|"]
        for rn, sel in rules(d, lam).items():
            for sn, s in SENS.items():
                r = per100(sel, y, s)
                L.append(f"| {rn} | {sn} | {r['biopsies']:.0f} | {r['avoided']:.1f} | {r['missed']:.1f} | "
                         f"{r['pathway_fnr']:.3f} | {100 * r['avoided_pcr']:.0f}% | {r['residual_among_omitted']:.2f} |")
        L.append("")
        # by subtype, intelligent VAB, ANCHOR + QC deferral vs biopsy everyone
        L += [f"### {cname}, by subtype (intelligent VAB 95%)", "",
              "| Subtype | n | Rule | Biopsies / 100 | Surgeries avoided / 100 | Cancers left / 100 | Residual among omitted |",
              "|---|---|---|---|---|---|---|"]
        R = rules(d, lam)
        for sub in SUBS:
            m = (d.subtype == sub).values
            for rn in ("ANCHOR α = 0.10 + QC deferral", "biopsy everyone"):
                r = per100(R[rn][m], y[m], 0.95)
                L.append(f"| {sub} | {m.sum()} | {rn} | {r['biopsies']:.0f} | {r['avoided']:.1f} | {r['missed']:.1f} | "
                         f"{r['residual_among_omitted']:.2f} |")
        L.append("")
    (ROOT / "reports/a5_biopsy_pathway.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
