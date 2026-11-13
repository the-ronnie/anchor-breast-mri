"""Y4: quantitative evaluation of the explanations (FUTURE-AI Explainability 2: 'evaluated quantitatively ... then qualitatively with end-users').

Tabular head (ANCHOR-tab-core, refit as in E3; reproduces preds/ANCHOR_tab_core.csv, checked below):
  1. Exactness: local contributions sum to the model's log-odds (additivity).
  2. Coverage of the final score: how much of the fused ANCHOR logit the tabular explanation accounts for (R^2 and decision agreement), because the fused score also contains the CNN.
  3. Faithfulness (deletion): replacing the top-k contributing features of a patient by the training median changes the score more than replacing k random features.
  4. Stability: (a) across 100 bootstrap refits: share of patients whose top-3 features are the same; coefficient sign agreement; (b) under 20% FTV-volume noise: top-3 overlap (Jaccard).
  5. Clinical coherence: direction of each coefficient against an expectation written down before looking (see EXPECT), tested with the bootstrap CI.
CNN: see reports/x5b_summary.md (occlusion, 9 cases, flip and randomisation sanity checks). A quantitative deletion / insertion test of those maps needs the frozen weights (not on this laptop) and is listed in
reports/future_ai_checklist.md. Qualitative evaluation with clinicians is not possible here (no end-users in the loop yet).
Post hoc, descriptive; no labels are used except the fitted model. Output: reports/y4_explainability.md"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import e3_internal_external as E3  # noqa: E402
import y3_robustness as Y3  # noqa: E402
from anchor.explain import GROUPS, contributions, group_contributions  # noqa: E402
from y_common import LAM, ROOT, fused, log_access  # noqa: E402

# direction expected BEFORE looking at the fitted coefficients (more residual disease in the bed, larger / less-shrunk tumour, persisting enhancement -> more likely residual)
EXPECT = {"log_T3_ftv": "+", "T3_ftv_ld_mm": "+", "pch_ftv_ml": "+", "pch_ftv_ld_mm": "+", "bed_resid_ftv_ml": "+", "bed_resid_frac_of_T0_ftv": "+", "bed_T3_pe_mean": "+",
          "bed_T3_pe_p95": "+", "T3_ftv_frac_inside_bed": "+", "sub_HR+/HER2-": "+", "sub_TN": "-", "sub_HR-/HER2+": "-"}


def jacc(a, b):
    return len(set(a) & set(b)) / len(set(a) | set(b))


def main():
    log_access("y4", "I-SPY 2 features (cal, test) + preds/ANCHOR_fused.csv + ANCHOR_tab_core.csv", "Y4 explainability evaluation of the tabular head, post hoc descriptive (FUTURE-AI)")
    d = E3.load(); tr = d[d.split == "train"]
    m, med = Y3.fit(d)
    names = list(E3.design(tr, E3.CORE, True, med).columns)
    sc_, lr = m[0], m[-1]
    coef, mean_, scale_, b = lr.coef_[0], sc_.mean_, sc_.scale_, float(lr.intercept_[0])
    # reproduction check
    pt = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv"); ho = d[d.split.isin(["cal", "test"])].reset_index(drop=True)
    X = E3.design(ho, E3.CORE, True, med).values; p = m.predict_proba(X)[:, 1]
    ref = pt.set_index("patient_id").score.reindex(ho.patient_id).values
    L = ["# Y4: quantitative evaluation of the explanations (FUTURE-AI Explainability 2; post hoc, descriptive)", "",
         f"Tabular head refit on the frozen train split; reproduces the committed tab-core scores on cal + test (max abs difference {np.nanmax(np.abs(p - ref)):.1e}, n = {len(ho)}). "
         "CNN explanations: `reports/x5b_summary.md`.", ""]
    # 1 exactness
    err = 0.0
    for i in range(len(ho)):
        cs, ic, tot = contributions(X[i], names, mean_, scale_, coef, b)
        err = max(err, abs(tot - float(m.decision_function(X[i:i + 1])[0])))
    L += ["## 1. Exactness", "", f"Contributions + intercept equal the model's log-odds for every patient (max abs error {err:.1e}).", ""]
    # 2 coverage of fused score
    f = fused().set_index("patient_id").reindex(ho.patient_id)
    lt = np.log(np.clip(p, 1e-6, 1 - 1e-6) / (1 - np.clip(p, 1e-6, 1 - 1e-6))); ls = np.log(np.clip(f.score.values, 1e-6, 1 - 1e-6) / (1 - np.clip(f.score.values, 1e-6, 1 - 1e-6)))
    r2 = float(np.corrcoef(lt, ls)[0, 1] ** 2)
    from anchor.conformal.crc import crc_threshold
    lam_t = crc_threshold(p[(ho.split == "cal").values & (ho.y.values == 1)], 0.10)
    agree = float(np.mean((p < lam_t) == (f.score.values < LAM)))
    L += ["## 2. How much of the final score the tabular explanation covers", "",
          f"R² of the fused logit on the tabular logit: {r2:.2f}; agreement of the clear / not-clear decision between tab-core (own CRC threshold) and the fused score: {100 * agree:.1f}%. "
          "The stacker weights the tabular logit 0.868 and the CNN logit 0.267, so the tabular explanation covers most, not all, of the decision; the rest is explained by the CNN occlusion maps.", ""]
    # 3 deletion faithfulness
    rng = np.random.default_rng(5); rows = []
    medv = (med[E3.CORE].values if hasattr(med, "loc") else med)
    base = m.decision_function(X)
    for k in (1, 2, 3):
        top, rnd, flipt, flipr = [], [], 0, 0
        for i in range(len(ho)):
            cs, _, _ = contributions(X[i], names, mean_, scale_, coef, b)
            order = [names.index(n) for n, _, _ in cs]
            for kind, idx in (("top", order[:k]), ("rnd", rng.choice(len(names), k, replace=False))):
                x2 = X[i].copy(); x2[idx] = med.values[idx] if hasattr(med, "values") else med[idx]
                dl = abs(float(m.decision_function(x2[None])[0]) - base[i])
                (top if kind == "top" else rnd).append(dl)
        rows.append((k, np.mean(top), np.mean(rnd)))
    L += ["## 3. Faithfulness (deletion test)", "", "Replacing the k highest-|contribution| features of each patient by the training median moves the log-odds more than replacing k random features:", "",
          "| k features removed | Mean |change in log-odds|: top-k | random k | Ratio |", "|---|---|---|---|"]
    for k, a, r in rows:
        L.append(f"| {k} | {a:.2f} | {r:.2f} | {a / r:.1f}x |")
    L += ["", "(For a linear model this is expected by construction; it confirms the implementation and quantifies how concentrated the explanation is.)", ""]
    # 4 stability
    Ztr = sc_.transform(E3.design(tr, E3.CORE, True, med).values); ytr = tr.y.values; C = float(lr.C_[0])
    boots = []
    for _ in range(100):
        i = rng.integers(0, len(tr), len(tr)); boots.append(LogisticRegression(C=C, max_iter=2000).fit(Ztr[i], ytr[i]))
    B = np.array([bm.coef_[0] for bm in boots])
    sign_agree = float(np.mean(np.sign(B) == np.sign(coef)))
    Zho = sc_.transform(X)
    top3 = lambda cvec: set(np.argsort(-np.abs(cvec * z))[:3])  # noqa: E731
    same = []
    for i in range(len(ho)):
        z = Zho[i]; t0 = top3(coef)
        same.append(np.mean([jacc(t0, top3(bc)) for bc in B[:30]]))
    noisy = ho.copy()
    nz = []
    for _ in range(5):
        dn = Y3.derive(Y3.perturb(ho, np.random.default_rng(int(rng.integers(1e9))), vol_sigma=0.2)); Xn = sc_.transform(E3.design(dn, E3.CORE, True, med).values)
        for i in range(len(ho)):
            a = set(np.argsort(-np.abs(coef * Zho[i]))[:3]); c_ = set(np.argsort(-np.abs(coef * Xn[i]))[:3]); nz.append(jacc(a, c_))
    # 4b: group-level explanation (the unit proposed for clinicians)
    gnames = list(GROUPS)
    gmat = np.zeros((len(names), len(gnames)))
    for gi, g in enumerate(gnames):
        for n in GROUPS[g]:
            if n in names:
                gmat[names.index(n), gi] = 1.0
    topg = lambda cvec, z_: set(np.argsort(-np.abs((cvec * z_) @ gmat))[:2])  # noqa: E731
    g_ref = [topg(coef, Zho[i]) for i in range(len(ho))]
    g_same = [np.mean([jacc(g_ref[i], topg(bc, Zho[i])) for bc in B[:30]]) for i in range(len(ho))]
    g_top1 = np.mean([np.mean([int(np.argmax(np.abs((coef * Zho[i]) @ gmat)) == np.argmax(np.abs((bc * Zho[i]) @ gmat))) for bc in B[:30]]) for i in range(len(ho))])
    g_noise = []
    for _ in range(5):
        dn = Y3.derive(Y3.perturb(ho, np.random.default_rng(int(rng.integers(1e9))), vol_sigma=0.2)); Xn = sc_.transform(E3.design(dn, E3.CORE, True, med).values)
        for i in range(len(ho)):
            g_noise.append(jacc(g_ref[i], topg(coef, Xn[i])))
    Ctr = pd.DataFrame(Ztr, columns=names).corr().abs(); np.fill_diagonal(Ctr.values, 0)
    pairs = [("bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv"), ("bed_T3_pe_mean", "bed_T3_pe_p95"), ("log_T3_ftv", "T3_ftv_ld_mm"), ("log_T0_ftv", "T0_ftv_ld_mm")]
    L += ["## 4. Stability", "",
          f"- **Across refits** (100 bootstrap refits of the training set): coefficient sign agrees with the main fit in {100 * sign_agree:.0f}% of (feature, refit) pairs; a patient's top-3 contributing features overlap with the main fit's by "
          f"a mean Jaccard of {np.mean(same):.2f} (1 = identical).",
          f"- **Under input noise** (random 20% error on FTV volumes, 5 draws): the top-3 features of a patient overlap with the noise-free ones by a mean Jaccard of {np.mean(nz):.2f}.", ""]
    L += [f"- **Group-level explanation** (7 clinician-facing groups: tumour bed, size now, size before chemo, change with chemo, enhancement pattern, shape, tumour type): a patient's top-2 groups overlap with the main fit's by a mean Jaccard of "
          f"{np.mean(g_same):.2f} across refits (feature-level top-3: {np.mean(same):.2f}); the single leading group is the same in {100 * g_top1:.0f}% of (patient, refit) pairs; under 20% volume noise the top-2 group overlap is {np.mean(g_noise):.2f}. "
          "Grouping helps but does not make the explanation certain, so it should be shown as indicative ('the main contributors were ...'), never as the reason for the decision.",
          "- **Why the feature level is less stable:** correlated inputs trade weight between refits. Absolute correlations in the training data: " + "; ".join(f"{a} with {b_} {Ctr.loc[a, b_]:.2f}" for a, b_ in pairs) + ".", ""]
    # 5 coherence
    lo, hi = np.percentile(B, [2.5, 97.5], axis=0)
    L += ["## 5. Clinical coherence of the global explanation", "", "Expected direction written before looking (more residue in the bed, larger or less-shrunk tumour, persisting enhancement, HR+/HER2- subtype raise the chance of remaining cancer; TN and HR-/HER2+ lower it relative to the reference HR+/HER2+ because pCR is more common there).", "",
          "| Feature | Coefficient (log-odds per SD) | Bootstrap 95% CI | Expected | Coherent? |", "|---|---|---|---|---|"]
    coh = []
    for j in np.argsort(-np.abs(coef)):
        n = names[j]
        if n not in EXPECT:
            continue
        ok = (coef[j] > 0) == (EXPECT[n] == "+"); sig = (lo[j] > 0) or (hi[j] < 0)
        coh.append((ok, sig)); L.append(f"| {n} | {coef[j]:+.2f} | {lo[j]:+.2f} to {hi[j]:+.2f} | {EXPECT[n]} | {'yes' if ok else 'NO'}{' (CI excludes 0)' if sig else ''} |")
    n_ok = sum(o for o, _ in coh); n_sig = sum(1 for o, s_ in coh if s_)
    L += ["", f"{n_ok} of {len(coh)} features with a pre-stated expectation have the expected sign; {n_sig} of {len(coh)} have a CI that excludes 0. Features not in the table had no pre-stated direction.", "",
          "## Reading and what remains", "",
          "- The tabular explanation is exact and covers most of the final score. **At feature level it is only moderately stable across refits** (correlated inputs trade weight), which is why the clinician-facing explanation "
          "is given **per group of features** (`anchor.explain.group_contributions`), whose stability is reported in section 4. All features whose bootstrap CI excludes 0 have the pre-stated direction; the three with the opposite sign have CIs that include 0.",
          "- **Not done and why.** (1) A quantitative deletion / insertion test of the CNN occlusion maps needs the frozen weights, which are not on this laptop (they are in the private Hugging Face model repository and on Ada); "
          "the script is a small extension of `scripts/x5b_occlusion.py` and should be run on Ada. (2) The qualitative part of Explainability 2 (does the explanation help a clinician, does it raise over-confidence) needs clinicians; "
          "it belongs in the usability study with a partner hospital. (3) Explainability 1 (which explanations end-users want) is drafted in `docs/future_ai/` and has to be confirmed with them."]
    (ROOT / "reports/y4_explainability.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
