"""H2 + H3 (pre-registered: reports/round5_preregistration.md) on the E9 re-splits (200 random 517 / 173 / 175 splits of
all 865 I-SPY 2 patients, stratified by subtype x outcome, same seed as E9).

Per re-split: tab-core (T3 score) refit on train; B4 T2 model refit on train patients with a T2 scan; CRC alpha = 0.10
on cal; evaluated on test.
  H2  per group (treatment class, race, age band, menopausal status, MammaPrint): realised FNR and % pCR cleared of the
      T3 rule; plus leave-one-treatment-class-out (tab-core fit + calibrated on the other classes, 3 : 1, evaluated on
      the held-out class)
  H3  joint staged rule (delta = 0.1 and delta = inf = T3 only): total FNR, % pCR cleared total and at T2
Inputs: data/derived/features_table.csv, data/derived/long/features, data/derived/ispy2_clinical_extra.csv (IDC).
Outputs: reports/h2_subgroups.md, reports/h3_staged.md, preds/h23_resplits.csv. Logged as gate "h23".
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402
from b_longitudinal import fit_lr, joint  # noqa: E402
from e9_resplits import N_SPLITS, fit_score, split  # noqa: E402
from v2_evaluate import CORE, T2COLS, merged, t2frame  # noqa: E402

ALPHA, DELTA = 0.10, 0.1


def treatment_class(arm):
    a = str(arm)
    if any(k in a for k in ("Trastuzumab", "Pertuzumab", "T-DM1", "Neratinib")):
        return "HER2-targeted"
    if "Pembrolizumab" in a:
        return "Immunotherapy"
    if "ABT 888" in a or "Carboplatin" in a:
        return "PARP + platinum"
    if a.strip() == "Paclitaxel":
        return "Chemotherapy only"
    return "Other targeted"


def groups(d):
    c = pd.read_csv(ROOT / "data/derived/ispy2_clinical_extra.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d = d.merge(c, on="patient_id", how="left")
    d["g_treatment"] = d.arm.map(treatment_class)
    r = d.race.fillna("").astype(str)
    d["g_race"] = np.select([r == "White", r == "Black or African American", r == "Asian"], ["White", "Black", "Asian"], "Other / unknown")
    age = pd.to_numeric(d.age_at_screening, errors="coerce")
    d["g_age"] = pd.cut(age, [0, 40, 50, 60, 120], right=False, labels=["< 40", "40–49", "50–59", "≥ 60"]).astype(str)
    m = d.menopausal_status.fillna("").astype(str)
    d["g_menopause"] = np.select([m.str.startswith("Pre"), m.str.startswith("Peri"), m.str.startswith("Post")], ["Pre", "Peri", "Post"], "N/A")
    d["g_mammaprint"] = d.mp.map({0: "High-1", 1: "High-2"}).fillna("Unknown")
    return d


GCOLS = {"g_treatment": "Treatment class", "g_race": "Race", "g_age": "Age", "g_menopause": "Menopausal status", "g_mammaprint": "MammaPrint"}


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "h23",
                                 "all I-SPY 2 labels (re-splits)", "H2 + H3 per reports/round5_preregistration.md"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d = sp[["patient_id", "y", "subtype"]].merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"),
                                                 on="patient_id").merge(t2frame(ROOT / "data/derived/long/features"), on="patient_id", how="left")
    d = groups(d).reset_index(drop=True)
    rng = np.random.default_rng(2026)  # the E9 re-splits
    rows, grows = [], []
    t2cols = [f"t2_{c}" for c in T2COLS]
    for k in range(N_SPLITS):
        tr, ca, te = split(d, rng)
        s_ca, s_te = fit_score(tr, CORE, (ca, te))
        lam = crc_threshold(s_ca[ca.y.values == 1], ALPHA)
        c, y = s_te < lam, te.y.values
        for gcol in GCOLS:
            for g, idx in te.groupby(gcol).groups.items():
                m = te.index.isin(idx)
                grows.append({"split": k, "gcol": gcol, "group": g, "fn": int((c & (y == 1) & m).sum()), "pos": int(((y == 1) & m).sum()),
                              "tn": int((c & (y == 0) & m).sum()), "neg": int(((y == 0) & m).sum())})
        f2 = fit_lr(tr.dropna(subset=["T2_ftv_ml"]), t2cols)
        cal_f = ca.assign(fused=s_ca, s2=np.where(ca.T2_ftv_ml.notna(), f2(ca), np.nan))
        te_f = te.assign(fused=s_te, s2=np.where(te.T2_ftv_ml.notna(), f2(te), np.nan))
        r = {"split": k}
        for delta, h, t in joint(cal_f, te_f, (np.inf, DELTA), np.random.default_rng(k), n=1):
            tag = "t3only" if np.isinf(delta) else "staged"
            r.update({f"{tag}_fnr": t["fnr"], f"{tag}_yield": t["yield"], f"{tag}_yield_t2": t["yield_t2"]})
        rows.append(r)
        if k % 20 == 0:
            print(k, flush=True)
    R, G = pd.DataFrame(rows), pd.DataFrame(grows)
    R.to_csv(ROOT / "preds/h23_resplits.csv", index=False)
    # ---- H3
    dy = 100 * (R.staged_yield - R.t3only_yield)
    L3 = ["# H3: staged 12-week rule over 200 re-splits of I-SPY 2", "", "Pre-registration: [round5_preregistration.md](round5_preregistration.md). "
          "Same re-splits as E9; tab-core (T3) and the B4 T2 model refit per split; joint rule, CRC α = 0.10 on cal; test results.", "",
          "| Rule | Mean total FNR | Re-splits with FNR > 0.10 | Mean % pCR cleared (2.5–97.5 pct) | Mean % pCR cleared at T2 |", "|---|---|---|---|---|"]
    for tag, lab in (("t3only", "T3 only (δ = ∞)"), ("staged", f"Staged, δ = {DELTA}")):
        yv = 100 * R[f"{tag}_yield"]
        L3.append(f"| {lab} | {R[f'{tag}_fnr'].mean():.3f} | {100 * (R[f'{tag}_fnr'] > ALPHA).mean():.0f}% | {yv.mean():.1f}% "
                  f"({np.percentile(yv, 2.5):.0f}–{np.percentile(yv, 97.5):.0f}) | {100 * R[f'{tag}_yield_t2'].mean():.1f}% |")
    L3 += ["", f"Paired difference staged − T3 only in % pCR cleared: mean {dy.mean():+.1f} points (2.5–97.5 pct {np.percentile(dy, 2.5):+.1f} to "
           f"{np.percentile(dy, 97.5):+.1f}).", "",
           f"Pre-registered criterion (mean FNR ≤ 0.10, ≥ 5% of pCR certified at T2, total yield within 5 points): "
           f"**{'met' if R.staged_fnr.mean() <= ALPHA and R.staged_yield_t2.mean() >= 0.05 and dy.mean() >= -5 else 'not met'}**."]
    (ROOT / "reports/h3_staged.md").write_text("\n".join(L3) + "\n")
    # ---- H2 re-split part
    L2 = ["# H2: does the guarantee hold across treatment arms and patient groups?", "", "Pre-registration: [round5_preregistration.md](round5_preregistration.md). "
          "Tab-core T3 rule, CRC α = 0.10 on cal, 200 E9 re-splits of all 865 I-SPY 2 patients. Per group: mean realised FNR on test (over re-splits "
          "where the group has residual cases in test), share of re-splits with FNR > 0.15, mean % pCR cleared. Cohort counts are over all 865.", "",
          "| Factor | Group | Patients (residual) | Mean FNR (2.5–97.5 pct) | Re-splits FNR > 0.15 | Mean % pCR cleared |", "|---|---|---|---|---|---|"]
    for gcol, lab in GCOLS.items():
        for g, gg in G[G.gcol == gcol].groupby("group"):
            gg = gg[gg.pos > 0]
            fnr = gg.fn / gg.pos
            yl = (gg.tn / gg.neg.replace(0, np.nan)).dropna()
            n_all, n_pos = int((d[gcol] == g).sum()), int(((d[gcol] == g) & (d.y == 1)).sum())
            flag = " ⚠" if fnr.mean() > 0.15 and n_pos >= 30 else ("" if n_pos >= 30 else " (small)")
            L2.append(f"| {lab} | {g} | {n_all} ({n_pos}) | {fnr.mean():.3f} ({np.percentile(fnr, 2.5):.2f}–{np.percentile(fnr, 97.5):.2f}){flag} | "
                      f"{100 * (fnr > 0.15).mean():.0f}% | {100 * yl.mean():.0f}% |")
    # ---- H2 leave-one-treatment-class-out
    L2 += ["", "## Leave one treatment class out", "", "Tab-core fit and calibrated (3 : 1) on the other classes; evaluated once on the held-out class.", "",
           "| Held-out class | Patients (residual) | Missed / residual = FNR (95% CI) | % pCR cleared |", "|---|---|---|---|"]
    rng2 = np.random.default_rng(7)
    for g in sorted(d.g_treatment.dropna().unique()):
        rest, held = d[d.g_treatment != g], d[d.g_treatment == g]
        idx = rng2.permutation(len(rest)); n_tr = int(0.75 * len(rest))
        tr, ca = rest.iloc[idx[:n_tr]], rest.iloc[idx[n_tr:]]
        s_ca, s_h = fit_score(tr, CORE, (ca, held))
        lam = crc_threshold(s_ca[ca.y.values == 1], ALPHA)
        c, y = s_h < lam, held.y.values
        fn, n1, n0 = int((c & (y == 1)).sum()), int((y == 1).sum()), int((y == 0).sum())
        lo, hi = clopper_pearson(fn, n1)
        L2.append(f"| {g} | {len(held)} ({n1}) | {fn}/{n1} = {fn / n1:.3f} ({lo:.3f}–{hi:.3f}) | {100 * (c & (y == 0)).sum() / max(n0, 1):.0f}% |")
    (ROOT / "reports/h2_subgroups.md").write_text("\n".join(L2) + "\n")
    print("\n".join(L3 + [""] + L2))


if __name__ == "__main__":
    main()
