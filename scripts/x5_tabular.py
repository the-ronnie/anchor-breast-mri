"""X5 (tabular part): what drives ANCHOR v2 and the frozen tab-core? No test data (train / cal / I-SPY 1 only).

  1. Standardised coefficients of v2-tab with bootstrap 95% CIs (200 refits on resampled train patients).
  2. Permutation importance on I-SPY 2 cal: drop in AUROC and in certified yield (cal halves, CRC alpha = 0.10) when
     one feature is permuted (20 permutations); features grouped (tumour size / shape, change, bed, kinetics, trajectory).
  3. Why v2 clears patients the frozen tab-core does not: per-patient logit contributions (coef x standardised value)
     of the trajectory block, for patients cleared by v2 but not by tab-core (cal + I-SPY 1); the 5 I-SPY 1 TN
     residual cases newly cleared by v2 vs TN residual cases of I-SPY 2.
Outputs: reports/x5_tabular.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from a6_transportability import design  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402
from v2_evaluate import CORE, TRAJ, halves, merged  # noqa: E402
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

GROUP = {"log_T0_ftv": "size", "log_T3_ftv": "size", "T0_ftv_ld_mm": "size", "T3_ftv_ld_mm": "size",
         "T0_ftv_sphericity": "shape", "T3_ftv_sphericity": "shape", "pch_ftv_ml": "T0→T3 change", "pch_ftv_ld_mm": "T0→T3 change",
         "bed_resid_ftv_ml": "tumour bed", "bed_resid_frac_of_T0_ftv": "tumour bed", "T3_ftv_frac_inside_bed": "tumour bed",
         "bed_T3_pe_mean": "kinetics", "bed_T3_pe_p95": "kinetics", "bed_T3_ser_mean": "kinetics", "bed_T3_washout": "kinetics"}
GROUP.update({t: "trajectory (T1 / T2)" for t in TRAJ})


class Fit:
    def __init__(self, tr, cols, C=None):
        X = design(tr, cols); self.med = X.median(); X = X.fillna(self.med); self.ref = list(X.columns); self.cols = cols
        self.sc = StandardScaler().fit(X.values)
        Z = self.sc.transform(X.values)
        if C is None:
            C = LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000).fit(Z, tr.y.values).C_[0]
        self.C = C
        self.lr = LogisticRegression(C=C, max_iter=5000).fit(Z, tr.y.values)

    def z(self, d):
        return self.sc.transform(design(d, self.cols, self.ref, self.med).values)

    def score(self, d):
        return self.lr.predict_proba(self.z(d))[:, 1]

    def contrib(self, d):
        return pd.DataFrame(self.z(d) * self.lr.coef_[0], columns=self.ref, index=d.index)


def main():
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id")
    tr, ca = d2[d2.split == "train"].reset_index(drop=True), d2[d2.split == "cal"].reset_index(drop=True)
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype"]]
    d1 = e1.merge(merged(ROOT / "data/derived_ispy1/features_table.csv", ROOT / "data/derived_ispy1/long/features"), on="patient_id")
    v2, tc = Fit(tr, CORE + TRAJ), Fit(tr, CORE)
    ref = pd.read_csv(ROOT / "preds/ANCHOR_v2.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    chk = np.abs(v2.score(ca) - ref.score.reindex(ca.patient_id).values).max()
    rng = np.random.default_rng(0)
    B = []
    for _ in range(200):
        b = tr.iloc[rng.integers(0, len(tr), len(tr))].reset_index(drop=True)
        B.append(Fit(b, CORE + TRAJ, C=v2.C).lr.coef_[0])
    B = np.array(B)
    L = ["# X5 (tabular): what drives ANCHOR v2", "", f"Refit check: v2 cal scores reproduce preds/ANCHOR_v2.csv to {chk:.1e}. No test data.", "",
         "## 1. Standardised coefficients (log-odds of residual disease per SD; bootstrap 95% CI, 200 refits)", "",
         "| Feature | Group | Coefficient | 95% CI |", "|---|---|---|---|"]
    order = np.argsort(-np.abs(v2.lr.coef_[0]))
    for i in order:
        f = v2.ref[i]; lo, hi = np.percentile(B[:, i], [2.5, 97.5])
        L.append(f"| {f} | {GROUP.get(f, 'subtype')} | {v2.lr.coef_[0][i]:+.2f} | {lo:+.2f} to {hi:+.2f}{' *' if lo * hi > 0 else ''} |")
    L += ["", "\\* CI excludes 0.", ""]
    # permutation importance on cal
    y = ca.y.values
    s0 = v2.score(ca); a0, y0 = roc_auc_score(y, s0), halves(s0, y, n=50)[1]
    L += ["## 2. Permutation importance on I-SPY 2 cal (20 permutations per feature)", "",
          f"Baseline: AUROC {a0:.3f}, certified yield (cal halves) {100 * y0:.0f}%.", "",
          "| Feature | Group | AUROC drop | Certified-yield drop (points) |", "|---|---|---|---|"]
    rows = []
    for f in CORE + TRAJ:
        da, dy = [], []
        for _ in range(20):
            p = ca.copy(); p[f] = rng.permutation(p[f].values)
            s = v2.score(p); da.append(a0 - roc_auc_score(y, s)); dy.append(y0 - halves(s, y, n=50)[1])
        rows.append((f, np.mean(da), 100 * np.mean(dy)))
    for f, da, dy in sorted(rows, key=lambda r: -r[2]):
        L.append(f"| {f} | {GROUP[f]} | {da:+.3f} | {dy:+.1f} |")
    gsum = pd.DataFrame(rows, columns=["f", "da", "dy"]).assign(g=lambda x: x.f.map(GROUP)).groupby("g")[["da", "dy"]].sum()
    L += ["", "By group (sum of single-feature drops): " + "; ".join(f"{g} AUROC {r.da:+.3f}, yield {r.dy:+.1f}" for g, r in gsum.iterrows()) + ".", ""]
    # newly cleared patients
    lam_v = crc_threshold(v2.score(ca)[y == 1], 0.10); lam_t = crc_threshold(tc.score(ca)[y == 1], 0.10)
    L += ["## 3. Who does v2 clear that tab-core does not?", "",
          "| Cohort | Newly cleared (pCR / residual) | Trajectory-block logit contribution: newly cleared | all cleared by both |", "|---|---|---|---|"]
    tb = [c for c in v2.ref if c in TRAJ]
    for coh, d in (("I-SPY 2 cal", ca), ("I-SPY 1", d1)):
        sv, st = v2.score(d), tc.score(d)
        new, both = (sv < lam_v) & ~(st < lam_t), (sv < lam_v) & (st < lam_t)
        cb = v2.contrib(d)[tb].sum(1)
        L.append(f"| {coh} | {int((new & (d.y == 0)).sum())} / {int((new & (d.y == 1)).sum())} | {cb[new].mean():+.2f} | {cb[both].mean():+.2f} |")
    sv, st = v2.score(d1), tc.score(d1)
    tn_new = d1[(sv < lam_v) & ~(st < lam_t) & (d1.y == 1) & (d1.subtype == "TN")]
    tn_ref = d2[(d2.y == 1) & (d2.subtype == "TN") & (d2.split != "test")]
    tn_pcr = d2[(d2.y == 0) & (d2.subtype == "TN") & (d2.split != "test")]
    L += ["", f"### The {len(tn_new)} I-SPY 1 TN residual cases newly cleared by v2 (medians)", "",
          "| Feature | These cases | I-SPY 2 TN residual (train + cal) | I-SPY 2 TN pCR (train + cal) |", "|---|---|---|---|"]
    for f in TRAJ + ["bed_resid_ftv_ml", "pch_ftv_ml"]:
        L.append(f"| {f} | {tn_new[f].median():.3g} | {tn_ref[f].median():.3g} | {tn_pcr[f].median():.3g} |")
    (ROOT / "reports/x5_tabular.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
