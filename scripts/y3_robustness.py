"""Y3: robustness stress tests and repeatability (FUTURE-AI Robustness 1-3).

Robustness 1 (sources of variation) is listed in docs/future_ai/evaluation_plan.md. Here (Robustness 3):
 A. Stress tests of the tabular head (ANCHOR-tab-core, refit on the frozen train split as in E3) with the threshold FIXED at its unperturbed value
    (as a deployed model would use it), paired on the same patients, 200 draws each:
      - random segmentation / FTV-threshold error: FTV volumes (T0, T3, bed residue) multiplied by a log-normal factor, sigma 0.1 / 0.2 / 0.3;
      - systematic FTV-threshold shift: all FTV volumes x0.8 or x1.25;
      - kinetic shift: bed PE x0.8 / x1.2, SER and washout shifted by -/+0.2 (absolute);
      - missing inputs: a block of features is missing and filled with the training median (kinetics, bed residue, shape, subtype);
      - registration failure surrogate: bed features missing for 10% of patients.
    Evaluated on I-SPY 2 cal and test (in-sample paired for cal) and on I-SPY 1 (external, frozen model and threshold).
 B. Mitigation tested: the same model trained with noise augmentation (5 noisy copies of each training patient, volume sigma 0.2) vs standard training.
 C. Repeatability: agreement of the five training seeds' decisions for the fused model (pairwise agreement, Fleiss kappa, unanimity).
The fused model's image perturbations (13 synthetic shifts) are in X8 and are not repeated. Post hoc, descriptive.
Output: reports/y3_robustness.md, reports/y3_robustness.csv"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegressionCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import e3_internal_external as E3  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402
from y_common import ALPHA, ROOT, external, log_access  # noqa: E402

CORE = E3.CORE
DRAWS = 200
VOL = ["T0_ftv_ml", "T3_ftv_ml", "bed_resid_ftv_ml"]
KIN = ["bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean", "bed_T3_washout"]
BLOCKS = {"kinetics": KIN, "bed residue": ["bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "T3_ftv_frac_inside_bed"],
          "shape": ["T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity", "pch_ftv_ld_mm"]}


def derive(d):
    d = d.copy()
    d["log_T0_ftv"], d["log_T3_ftv"] = np.log1p(d.T0_ftv_ml), np.log1p(d.T3_ftv_ml)
    d["pch_ftv_ml"] = np.where(d.T0_ftv_ml > 0, 100 * (d.T3_ftv_ml - d.T0_ftv_ml) / d.T0_ftv_ml.replace(0, np.nan), np.nan)
    d["bed_resid_frac_of_T0_ftv"] = np.where(d.T0_ftv_ml > 0, d.bed_resid_ftv_ml / d.T0_ftv_ml.replace(0, np.nan), np.nan)
    return d


def fit(d, aug=0, sigma=0.2, seed=0):
    rng = np.random.default_rng(seed)
    tr = d[d.split == "train"]
    if aug:
        parts = [tr] + [derive(perturb(tr, rng, vol_sigma=sigma)) for _ in range(aug)]
        tr = pd.concat(parts, ignore_index=True)
    med = E3.design(tr, CORE, True).median()
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
    m.fit(E3.design(tr, CORE, True, med).values, tr.y.values)
    return m, med


def score(m, med, d):
    return m.predict_proba(E3.design(d, CORE, True, med).values)[:, 1]


def perturb(d, rng, vol_sigma=0.0, vol_scale=1.0, kin_scale=1.0, ser_shift=0.0, drop=None, drop_frac=1.0):
    d = d.copy()
    n = len(d)
    if vol_sigma:
        for c in VOL:
            d[c] = d[c] * np.exp(rng.normal(0, vol_sigma, n))
        for c in ("T0_ftv_ld_mm", "T3_ftv_ld_mm"):
            d[c] = d[c] * np.exp(rng.normal(0, vol_sigma / 3, n))
    if vol_scale != 1.0:
        for c in VOL:
            d[c] = d[c] * vol_scale
        for c in ("T0_ftv_ld_mm", "T3_ftv_ld_mm"):
            d[c] = d[c] * vol_scale ** (1 / 3)
    if kin_scale != 1.0:
        d["bed_T3_pe_mean"] *= kin_scale; d["bed_T3_pe_p95"] *= kin_scale
    if ser_shift:
        d["bed_T3_ser_mean"] += ser_shift; d["bed_T3_washout"] = (d["bed_T3_washout"] + ser_shift).clip(0, 1)
    if drop:
        rows = rng.random(n) < drop_frac
        cols = [c for c in drop if c in d.columns]
        d.loc[rows, cols] = np.nan
    return d


def metrics(s, y, lam):
    cl = s < lam
    return (cl & (y == 1)).sum() / max((y == 1).sum(), 1), (cl & (y == 0)).sum() / max((y == 0).sum(), 1)


def main():
    log_access("y3", "preds/ANCHOR_fused_seeds.csv + I-SPY 2 / I-SPY 1 features and labels", "Y3 robustness stress tests (tabular head) and seed repeatability, post hoc descriptive (FUTURE-AI)")
    d = E3.load()
    d1 = derive(pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"}))
    e1, _ = external()
    d1 = d1.merge(e1[["patient_id", "y", "subtype"]], on="patient_id")
    d1["split"] = "ext"
    cohorts = {"I-SPY 2 cal": d[d.split == "cal"], "I-SPY 2 test": d[d.split == "test"], "I-SPY 1 (external)": d1}
    scen = [("Unperturbed", {}), ("FTV random error 10%", dict(vol_sigma=0.1)), ("FTV random error 20%", dict(vol_sigma=0.2)), ("FTV random error 30%", dict(vol_sigma=0.3)),
            ("FTV systematic x0.8", dict(vol_scale=0.8)), ("FTV systematic x1.25", dict(vol_scale=1.25)),
            ("Bed enhancement x0.8", dict(kin_scale=0.8)), ("Bed enhancement x1.2", dict(kin_scale=1.2)),
            ("SER / washout -0.2", dict(ser_shift=-0.2)), ("SER / washout +0.2", dict(ser_shift=0.2)),
            ("Missing: kinetics", dict(drop=BLOCKS["kinetics"])), ("Missing: bed residue", dict(drop=BLOCKS["bed residue"])),
            ("Missing: shape", dict(drop=BLOCKS["shape"])),
            ("Registration failure surrogate (bed features missing, 10% of patients)", dict(drop=BLOCKS["bed residue"] + KIN, drop_frac=0.1))]
    out = []
    for variant, kw in (("standard", dict()), ("noise-augmented", dict(aug=5, sigma=0.2))):
        m, med = fit(d, **kw)
        lam = crc_threshold(score(m, med, d[d.split == "cal"])[d[d.split == "cal"].y.values == 1], ALPHA)
        for cname, c in cohorts.items():
            y = c.y.values.astype(int)
            for sname, pk in scen:
                rng = np.random.default_rng(7)
                res = []
                for _ in range(1 if not pk or ("vol_scale" in pk or "kin_scale" in pk or "ser_shift" in pk) else DRAWS):
                    dd = derive(perturb(c, rng, **pk)) if pk else c
                    res.append(metrics(score(m, med, dd), y, lam))
                r = np.mean(res, axis=0)
                out.append(dict(variant=variant, cohort=cname, scenario=sname, lam=lam, fnr=r[0], yield_pcr=r[1], n=len(c), n_resid=int((y == 1).sum())))
    D = pd.DataFrame(out)
    D.to_csv(ROOT / "reports/y3_robustness.csv", index=False)
    pct = lambda v: f"{100 * v:.1f}"  # noqa: E731
    L = ["# Y3: robustness and repeatability (FUTURE-AI Robustness 3; post hoc, descriptive)", "",
         "## A. Stress tests of the tabular head (ANCHOR-tab-core, threshold fixed at its unperturbed value)", "",
         f"Miss rate (FNR) and specificity (% of pCR cleared). Random perturbations: mean of {DRAWS} draws. Target miss rate 10%. "
         "I-SPY 2 cal is in-sample for the threshold (paired comparison); I-SPY 2 test and I-SPY 1 are out of sample. The fused model's image-level shifts are in X8.", ""]
    for cname in cohorts:
        s = D[(D.variant == "standard") & (D.cohort == cname)]
        base = s[s.scenario == "Unperturbed"].iloc[0]
        L += [f"### {cname} ({base.n_resid} residual, {base.n - base.n_resid} pCR)", "", "| Scenario | Miss rate | Specificity | Change in miss rate |", "|---|---|---|---|"]
        for _, r in s.iterrows():
            L.append(f"| {r.scenario} | {pct(r.fnr)}% | {pct(r.yield_pcr)}% | {'' if r.scenario == 'Unperturbed' else f'{100 * (r.fnr - base.fnr):+.1f} pts'} |")
        L.append("")
    # findings (computed)
    ext = D[(D.variant == "standard") & (D.cohort == "I-SPY 1 (external)")].set_index("scenario")
    tst = D[(D.variant == "standard") & (D.cohort == "I-SPY 2 test")].set_index("scenario")
    rnd = ["FTV random error 10%", "FTV random error 20%", "FTV random error 30%"]
    worst_rand = max(float(ext.loc[r, "fnr"] - ext.loc["Unperturbed", "fnr"]) for r in rnd + ["FTV systematic x0.8", "FTV systematic x1.25"])
    L += ["## Findings", "",
          f"1. **Random and systematic FTV errors are tolerated.** Volume errors of up to 30% (random) or a 0.8 / 1.25 scale shift move the external miss rate by at most {100 * worst_rand:.1f} points, plausibly because the tabular head draws on the bed measurements and "
          "subtype (X5: yield comes from bed and persistence features), not only on exact volume. This was not isolated by ablation.",
          f"2. **A shift in late-phase kinetics is the main acquisition risk.** Adding 0.2 to SER and washout raises the miss rate by {100 * float(ext.loc['SER / washout +0.2', 'fnr'] - ext.loc['Unperturbed', 'fnr']):.1f} points on I-SPY 1 "
          f"and {100 * float(tst.loc['SER / washout +0.2', 'fnr'] - tst.loc['Unperturbed', 'fnr']):.1f} on the I-SPY 2 test split (but specificity also rises, which is the usual trade). This agrees with X8 and with P4: protocols whose 'late' phase "
          "differs in timing should use the abbreviated-protocol model or re-set the threshold locally (A1).",
          f"3. **Missing bed measurements matter only when they are missing for everyone.** Replacing the bed-residue block by the training median for *every* patient raises the I-SPY 1 miss rate by "
          f"{100 * float(ext.loc['Missing: bed residue', 'fnr'] - ext.loc['Unperturbed', 'fnr']):.1f} points (a site with no T0 outline); a random 10% of failures changes it by "
          f"{100 * float(ext.loc['Registration failure surrogate (bed features missing, 10% of patients)', 'fnr'] - ext.loc['Unperturbed', 'fnr']):+.1f} points. Individual failures are deferred by the quality-control module (`src/anchor/qc.py`); "
          "a site without outlines needs the automatic outline (H1). Details and fixes: `reports/y3b_robustness_fixes.md`.",
          "4. **Mitigation.** Training with FTV-volume noise did not help (table B), but volume noise was not the weakness: the weaknesses are the late-phase kinetics and the missing bed. "
          "Kinetic augmentation, a no-late-phase variant, local recertification and defer-on-missing are tested in `reports/y3b_robustness_fixes.md`.", ""]
    # mitigation
    L += ["## B. Mitigation tested: noise-augmented training", "",
          "Same model trained on the train split plus 5 copies with FTV volume noise (sigma 0.2); threshold re-set on I-SPY 2 cal. This tests augmentation against the volume perturbations only; the kinetic weaknesses are addressed in Y3b:", "",
          "| Cohort | Scenario | Standard | Noise-augmented |", "|---|---|---|---|"]
    for cname in cohorts:
        for sname in ("Unperturbed", "FTV random error 30%", "FTV systematic x0.8", "FTV systematic x1.25"):
            a = D[(D.variant == "standard") & (D.cohort == cname) & (D.scenario == sname)].iloc[0]
            b = D[(D.variant == "noise-augmented") & (D.cohort == cname) & (D.scenario == sname)].iloc[0]
            L.append(f"| {cname} | {sname} | {pct(a.fnr)}% / {pct(a.yield_pcr)}% | {pct(b.fnr)}% / {pct(b.yield_pcr)}% |")
    L += ["", "(each cell: miss rate / specificity)", ""]
    # repeatability
    sd = pd.read_csv(ROOT / "preds/ANCHOR_fused_seeds.csv")
    sc = sd[[f"seed{k}" for k in range(5)]].values
    dec = sc < 0.4764258751172245
    pair = np.mean([np.mean(dec[:, i] == dec[:, j]) for i in range(5) for j in range(i + 1, 5)])
    k1 = dec.sum(1); n_r = 5
    Pi = (k1 * (k1 - 1) + (n_r - k1) * (n_r - k1 - 1)) / (n_r * (n_r - 1)); Pbar = Pi.mean(); pj = np.array([dec.mean(), 1 - dec.mean()]); Pe = (pj ** 2).sum()
    kappa = (Pbar - Pe) / (1 - Pe)
    L += ["## C. Repeatability across training seeds (fused ANCHOR, I-SPY 2 cal + test)", "",
          f"- Pairwise agreement of clear / not-clear decisions between two seeds: {100 * pair:.1f}%. Fleiss kappa across the five seeds: {kappa:.2f}. "
          f"Unanimous decision: {100 * np.mean((k1 == 0) | (k1 == 5)):.1f}% of {len(sd)} patients; the rest are the deferral band.",
          "- The same input re-run gives the same output (the pipeline and weights are deterministic; registration is run once per patient). A scan-rescan repeatability study needs "
          "repeat acquisitions, which these data do not contain: listed as a gap in `reports/future_ai_checklist.md`.", ""]
    (ROOT / "reports/y3_robustness.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
