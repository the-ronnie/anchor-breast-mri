"""Y6: validation of the quality-control rules (anchor.qc) on real patients (FUTURE-AI Traceability 3).

For every I-SPY 2 hold-out (cal + test) and I-SPY 1 patient the QC is run with the same inputs the pipeline produced (tab-core features, DCE phase counts, voxel size, registration Dice, bed overlap and volume),
with aggregate training ranges only. Reported: (1) how often each flag fires (the false-alarm burden on in-distribution I-SPY 2 data, and what an external cohort triggers);
(2) the effect on the decision: patients cleared by the score, then deferred by QC: misses removed vs pCR lost; (3) the same with the seed-disagreement rule (I-SPY 2 only).
Post hoc, descriptive. Output: reports/y6_qc_validation.md"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor.qc import CORE_FEATURES, check_inputs, decide, load_ranges  # noqa: E402
from y_common import LAM, ROOT, external, fused, log_access  # noqa: E402


def run(df, seeds=None):
    ranges = load_ranges(); out = []
    for i, r in df.reset_index(drop=True).iterrows():
        feats = {k: (None if pd.isna(r.get(k)) else float(r[k])) for k in CORE_FEATURES}
        try:
            sp = json.loads(r["T3_spacing"]) if isinstance(r.get("T3_spacing"), str) else None
        except ValueError:
            sp = None
        qc = check_inputs(feats, ranges, n_phases=(int(r.T0_nphases), int(r.T3_nphases)), spacing_mm=None if sp is None else (float(sp[0]), float(sp[2])),
                          reg_qc=None if pd.isna(r.reg_qc_voi_dice) else float(r.reg_qc_voi_dice), bed_overlap=None if pd.isna(r.bed_overlap_t3voi) else float(r.bed_overlap_t3voi),
                          bed_ml=None if pd.isna(r.bed_ml) else float(r.bed_ml))
        ss = None if seeds is None else seeds[i]
        dec, _ = decide(float(r.score), LAM, qc, ss, seed_policy="defer")
        sd = bool(ss is not None and min(ss) < LAM <= max(ss))
        out.append(dict(codes=sorted({c for c, _, _ in qc.flags}), defer_codes=sorted({c for c, lv, _ in qc.flags if lv == "DEFER"}), status=qc.status, decision=dec,
                        qc_defer=qc.defer, seed_straddle=sd))
    return pd.DataFrame(out)


def main():
    log_access("y6", "preds/ANCHOR_fused.csv (+ seeds) and feature tables for I-SPY 2 cal/test and I-SPY 1", "Y6 QC rules validation, post hoc descriptive (FUTURE-AI)")
    f = fused(); f = f[f.split.isin(["cal", "test"])]
    ft = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    sd = pd.read_csv(ROOT / "preds/ANCHOR_fused_seeds.csv")
    h = f.merge(ft, on="patient_id").merge(sd, on="patient_id").reset_index(drop=True)
    e1, _ = external(); f1 = pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"}); x = e1.merge(f1, on="patient_id").reset_index(drop=True)
    cohorts = {"I-SPY 2 hold-out (cal + test)": (h, h[[f"seed{k}" for k in range(5)]].values), "I-SPY 1 (external)": (x, None)}
    L = ["# Y6: validation of the quality-control rules on real data (post hoc, descriptive)", "",
         "QC rules: see `src/anchor/qc.py` (docstring lists each rule and the report it comes from). Ranges: aggregate I-SPY 2 training percentiles (`reports/qc_ranges.json`). "
         "Q01 bed feature missing, Q02 empty bed, Q03 registration (Dice < 0.1 or unavailable), Q04 bed outside the T3 region (review), Q05 fewer than 3 phases, Q06 impossible value, "
         "Q07 voxel size outside the training range (review), Q08 value outside the training 0.5-99.5 percentile range (review), Q10 seeds straddle the threshold.", ""]
    for cname, (df, seeds) in cohorts.items():
        R = run(df, seeds); y = df.y.values.astype(int); cleared = (df.score.values < LAM)
        nres, npcr = int((y == 1).sum()), int((y == 0).sum())
        L += [f"## {cname} (n = {len(df)}: {nres} residual, {npcr} pCR)", ""]
        cnt = pd.Series([c for cs in R.codes for c in cs]).value_counts()
        L.append("- Flags fired: " + (", ".join(f"{k}: {v} ({100 * v / len(df):.1f}%)" for k, v in cnt.items()) if len(cnt) else "none") + ". "
                 f"Status: OK {int((R.status == 'OK').sum())}, REVIEW {int((R.status == 'REVIEW').sum())}, DEFER (QC) {int(R.qc_defer.sum())}.")
        # effect on decisions
        base_miss, base_tn = int((cleared & (y == 1)).sum()), int((cleared & (y == 0)).sum())
        qd = R.qc_defer.values; sd_ = R.seed_straddle.values
        rows = [("Score only (frozen rule)", cleared)]
        rows.append(("+ QC defer rules (Q01-Q06)", cleared & ~qd))
        if seeds is not None:
            rows.append(("+ QC and seed disagreement as DEFER (opt-in, tier-3 rule)", cleared & ~qd & ~sd_))
        L += ["", "| Rule | Residual cancers cleared (misses) | Miss rate | pCR cleared | Specificity | Patients deferred |", "|---|---|---|---|---|---|"]
        for nm, cl in rows:
            L.append(f"| {nm} | {int((cl & (y == 1)).sum())} / {nres} | {100 * (cl & (y == 1)).sum() / nres:.1f}% | {int((cl & (y == 0)).sum())} / {npcr} | {100 * (cl & (y == 0)).sum() / npcr:.1f}% | "
                     f"{int((cleared & ~cl).sum())} of {int(cleared.sum())} cleared |")
        # per-rule attribution (each rule alone, among cleared patients)
        L += ["", "Each rule alone (cleared patients it would defer):", "", "| Rule | Cleared patients deferred | Misses removed | pCR lost |", "|---|---|---|---|"]
        names = {"Q01": "Q01 bed feature missing", "Q02": "Q02 empty bed", "Q03": "Q03 registration check", "Q05": "Q05 < 3 phases", "Q06": "Q06 impossible value"}
        for code, nm in names.items():
            m_ = cleared & np.array([code in dc for dc in R.defer_codes])
            if m_.sum():
                L.append(f"| {nm} | {int(m_.sum())} | {int((m_ & (y == 1)).sum())} | {int((m_ & (y == 0)).sum())} |")
        if seeds is not None:
            m_ = cleared & sd_; L.append(f"| Q10 seed disagreement | {int(m_.sum())} | {int((m_ & (y == 1)).sum())} | {int((m_ & (y == 0)).sum())} |")
        L.append("")
    L += ["## Reading", "",
          "- **Burden.** On in-distribution I-SPY 2 hold-out data the DEFER rules fire for a small minority (see the status line above), so they can be switched on without swamping clinicians. "
          "The range check (Q08) is a REVIEW flag only: by construction about 1% of values per feature fall outside the 0.5 to 99.5 percentile range, and it separates I-SPY 1 from I-SPY 2 only weakly "
          "(about 14% vs 10% of patients), so it is a prompt to look, not a detector of a different population (that is the job of the label-free screens A6 / S2 and local recertification).",
          "- **Benefit.** On I-SPY 1 the registration rule alone removes 2 of the 8 misses at the cost of 1 pCR patient, reproducing C1 (FNR 0.098 to 0.073); on I-SPY 2 it removes 1 of 16 for 2 pCR patients.",
          "- **A rule that was wrong and was fixed.** The first version treated T3 sphericity above 1 as impossible and deferred 3% of in-distribution patients; the data show values up to 1.29 for tiny residual tumours "
          "(voxelisation), so the limit is now 1.5. Rules should be validated on real data before they are switched on.",
          "- **Seed disagreement is a REVIEW note by default.** As a DEFER rule (tier 3) it defers 24 of the 54 cleared patients here for 9 of 16 misses removed (and 15 pCR patients lost); Y2 / Y2b show that this is not reliably better than "
          "random deferral of the same number (20.8% of random draws do as well). It is available as an opt-in (`seed_policy=\"defer\"`)."]
    (ROOT / "reports/y6_qc_validation.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
