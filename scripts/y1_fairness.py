"""Y1: fairness metrics for the rule-out (FUTURE-AI Fairness 1-3).

Groups: tumour subtype, age band, race group, ethnicity, scanner vendor, treatment arm (all I-SPY 2). Sex/gender is not analysable (all female).
Metrics per group, computed OUT OF SAMPLE: I-SPY 2 cal + test are pooled (348 patients) and split 200 times into random halves; the CRC
threshold (alpha = 0.10) is fitted on one half and the other half is evaluated; metrics are averaged over repeats and groups' evaluation
halves are pooled. Reported per group:
  TPR (= sensitivity; equal opportunity), FPR-equivalent = 1 - specificity (equalised odds uses TPR and FPR), clearing rate (statistical parity).
Gaps = max - min across groups with >= MIN_POS residual cases in the pooled data. Mitigation tested: group-wise (Mondrian) CRC thresholds
by subtype and by age band, compared on the same splits (fairness gap, overall yield). Post hoc, descriptive; frozen scores, no re-fitting.
Output: reports/y1_fairness.md, reports/y1_fairness.csv"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor.conformal.crc import crc_threshold, mondrian_thresholds  # noqa: E402
from y_common import ALPHA, ROOT, attrs, cp, fused, log_access  # noqa: E402

REPEATS, MIN_POS = 200, 25


def main():
    log_access("y1", "preds/ANCHOR_fused.csv (cal + test), clinical attributes", "Y1 fairness metrics via 200 cal+test re-splits, post hoc descriptive (FUTURE-AI)")
    f = fused()
    f = f[f.split.isin(["cal", "test"])].merge(attrs(), on="patient_id", how="left").reset_index(drop=True)
    f = f[f.age_band.notna()].reset_index(drop=True)  # drops 1 patient without age
    f["age_band"] = f.age_band.astype(str)
    dims = {"subtype": "subtype", "age_band": "age_band", "race_group": "race_group", "vendor": "vendor", "hispanic": "hispanic", "arm": "arm"}
    rng = np.random.default_rng(2026)
    y, s = f.y.values.astype(int), f.score.values
    acc = {(d, g): dict(tp=0, fn=0, tn=0, fp=0, clr=0, n=0) for d, col in dims.items() for g in f[col].dropna().unique()}
    mit = {k: dict(tp=0, fn=0, tn=0, fp=0, clr=0, n=0) for k in ("pooled", "mondrian_subtype", "mondrian_age")}
    mit_g = {k: {(d, g): dict(tp=0, fn=0) for d, col in (("subtype", "subtype"), ("age_band", "age_band")) for g in f[col].dropna().unique()} for k in mit}
    for _ in range(REPEATS):
        idx = rng.permutation(len(f)); a, b = idx[: len(f) // 2], idx[len(f) // 2:]
        lam = crc_threshold(s[a][y[a] == 1], ALPHA)
        lam_sub = mondrian_thresholds(s[a], y[a], f.subtype.values[a], ALPHA, min_pos=15)
        lam_age = mondrian_thresholds(s[a], y[a], f.age_band.values[a], ALPHA, min_pos=15)
        cl = {"pooled": s[b] < lam,
              "mondrian_subtype": s[b] < np.array([lam_sub.get(g, lam_sub["__pooled__"]) for g in f.subtype.values[b]]),
              "mondrian_age": s[b] < np.array([lam_age.get(g, lam_age["__pooled__"]) for g in f.age_band.values[b]])}
        for k, c in cl.items():
            yy = y[b]
            m = mit[k]; m["tp"] += ((~c) & (yy == 1)).sum(); m["fn"] += (c & (yy == 1)).sum(); m["tn"] += (c & (yy == 0)).sum(); m["fp"] += ((~c) & (yy == 0)).sum()
            m["clr"] += c.sum(); m["n"] += len(yy)
            for d in ("subtype", "age_band"):
                for g in f[d].dropna().unique():
                    gm = f[d].values[b] == g
                    mit_g[k][(d, g)]["tp"] += ((~c) & (yy == 1) & gm).sum(); mit_g[k][(d, g)]["fn"] += (c & (yy == 1) & gm).sum()
        c = cl["pooled"]; yy = y[b]
        for d, col in dims.items():
            for g in f[col].dropna().unique():
                gm = f[col].values[b] == g
                r = acc[(d, g)]
                r["tp"] += ((~c) & (yy == 1) & gm).sum(); r["fn"] += (c & (yy == 1) & gm).sum()
                r["tn"] += (c & (yy == 0) & gm).sum(); r["fp"] += ((~c) & (yy == 0) & gm).sum()
                r["clr"] += (c & gm).sum(); r["n"] += gm.sum()
    rows = []
    for (d, g), r in acc.items():
        npos, nneg = r["tp"] + r["fn"], r["tn"] + r["fp"]
        if r["n"] == 0:
            continue
        rows.append(dict(dimension=d, group=g, n_patients=int((f[dims[d]] == g).sum()), n_resid=int(((f[dims[d]] == g) & (f.y == 1)).sum()),
                         tpr=r["tp"] / max(npos, 1), fnr=r["fn"] / max(npos, 1), spec=r["tn"] / max(nneg, 1), fpr=r["fp"] / max(nneg, 1), clear_rate=r["clr"] / r["n"]))
    d = pd.DataFrame(rows)
    d["reportable"] = d.n_resid >= MIN_POS
    d.to_csv(ROOT / "reports/y1_fairness.csv", index=False)
    gaps = []
    for dim, g in d[d.reportable].groupby("dimension"):
        gaps.append(dict(dimension=dim, groups=len(g), tpr_gap=g.tpr.max() - g.tpr.min(), fpr_gap=g.fpr.max() - g.fpr.min(), parity_gap=g.clear_rate.max() - g.clear_rate.min(),
                         worst_group=g.loc[g.tpr.idxmin(), "group"]))
    G = pd.DataFrame(gaps)
    pct = lambda v: f"{100 * v:.1f}"  # noqa: E731
    L = ["# Y1: fairness evaluation of the rule-out (FUTURE-AI Fairness 3; post hoc, descriptive)", "",
         f"I-SPY 2 cal + test pooled (n = {len(f)}); {REPEATS} random 50/50 re-splits; threshold = CRC α = 0.10 on one half, metrics on the other half (out of sample), "
         "pooled over repeats. Frozen ANCHOR scores. Sex/gender cannot be analysed (all patients are female). **TPR** = sensitivity (equal opportunity); "
         "**FPR** = 1 − specificity; equalised odds asks for equal TPR *and* FPR; **clearing rate** = share of all patients cleared (statistical parity). "
         f"Groups with fewer than {MIN_POS} residual-disease patients are shown but flagged 'small' and excluded from the gaps. Treatment arm is partly confounded with subtype (for example neratinib and trastuzumab arms are HER2+).", ""]
    for dim, g in d.groupby("dimension", sort=False):
        L += [f"## {dim}", "", "| Group | Patients | Residual | Sensitivity (TPR) | Miss rate (FNR) | Specificity | FPR | Clearing rate | |", "|---|---|---|---|---|---|---|---|---|"]
        for _, r in g.sort_values("n_patients", ascending=False).iterrows():
            L.append(f"| {r.group} | {r.n_patients} | {r.n_resid} | {pct(r.tpr)}% | {pct(r.fnr)}% | {pct(r.spec)}% | {pct(r.fpr)}% | {pct(r.clear_rate)}% | {'' if r.reportable else 'small'} |")
        L.append("")
    L += ["## Gaps across groups (groups with enough residual cases)", "", "| Dimension | Groups | TPR gap (pts) | FPR gap (pts) | Parity gap (pts) | Lowest-TPR group |", "|---|---|---|---|---|---|"]
    for _, r in G.iterrows():
        L.append(f"| {r.dimension} | {r.groups} | {pct(r.tpr_gap)} | {pct(r.fpr_gap)} | {pct(r.parity_gap)} | {r.worst_group} |")
    # mitigation
    msum = {}
    L += ["", "## Mitigation tested: group-wise (Mondrian) thresholds", "",
          "Same splits. A group-wise threshold is fitted per group (pooled fallback below 15 residual cases in the fitting half).", "",
          "| Threshold | Overall sensitivity | Overall specificity | Subtype TPR gap | Age TPR gap |", "|---|---|---|---|---|"]
    for k, nm in (("pooled", "Pooled (frozen ANCHOR rule)"), ("mondrian_subtype", "By subtype"), ("mondrian_age", "By age band")):
        m = mit[k]
        sens, spec = m["tp"] / (m["tp"] + m["fn"]), m["tn"] / (m["tn"] + m["fp"])
        tg = {}
        for dim in ("subtype", "age_band"):
            ts = [v["tp"] / (v["tp"] + v["fn"]) for (dd, g), v in mit_g[k].items() if dd == dim and v["tp"] + v["fn"] >= MIN_POS * REPEATS / 2 and g in set(d[(d.dimension == dim) & d.reportable].group)]
            tg[dim] = max(ts) - min(ts) if ts else float("nan")
        L.append(f"| {nm} | {pct(sens)}% | {pct(spec)}% | {pct(tg['subtype'])} | {pct(tg['age_band'])} |")
        msum[k] = dict(spec=spec, sub=tg["subtype"], age=tg["age_band"])
    g = lambda dim, grp, col: float(d[(d.dimension == dim) & (d.group == grp)][col].iloc[0])  # noqa: E731
    gp = lambda dim, col: G[G.dimension == dim][col].iloc[0]  # noqa: E731
    L += ["", "## Reading", "",
          f"1. **Protection (TPR) is uneven.** With one pooled threshold, sensitivity is lowest in triple-negative disease ({pct(g('subtype', 'TN', 'tpr'))}%), women aged 60+ ({pct(g('age_band', '60+', 'tpr'))}%) "
          f"and on Philips ({pct(g('vendor', 'Philips', 'tpr'))}%) and Siemens ({pct(g('vendor', 'Siemens', 'tpr'))}%) scanners, and highest in HR+/HER2- disease ({pct(g('subtype', 'HR+/HER2-', 'tpr'))}%) "
          f"and on GE scanners ({pct(g('vendor', 'GE', 'tpr'))}%). White and Black patients differ by {pct(gp('race_group', 'tpr_gap'))} points in TPR; Asian patients (small group) cannot be judged.",
          f"2. **Benefit (specificity) is uneven in the opposite direction.** HR+/HER2- patients are protected best but few of those with pCR are cleared (specificity {pct(g('subtype', 'HR+/HER2-', 'spec'))}%), "
          f"while triple-negative patients are cleared more often ({pct(g('subtype', 'TN', 'spec'))}%). The pooled rule trades protection against benefit across subtypes: an equalised-odds gap, not only a sensitivity gap.",
          f"3. **Mitigation.** Group-wise thresholds nearly equalise TPR across subtypes (gap {pct(msum['pooled']['sub'])} to {pct(msum['mondrian_subtype']['sub'])} points) or age bands "
          f"({pct(msum['pooled']['age'])} to {pct(msum['mondrian_age']['age'])} points) but cost specificity (overall {pct(msum['pooled']['spec'])}% to {pct(msum['mondrian_subtype']['spec'])}% for subtype, "
          f"{pct(msum['mondrian_age']['spec'])}% for age). This matches A3 / H2, so they are not adopted as the default; mix-weighted thresholds (S2 / H8) are the tested alternative when a site's mix differs.",
          "4. **Residual bias is documented**, not removed: see the information leaflet, the risk register and `reports/future_ai_checklist.md` (Fairness 3). Sex/gender, income and geography cannot be assessed with these data."]
    (ROOT / "reports/y1_fairness.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
