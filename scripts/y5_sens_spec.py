"""Y5: sensitivity, specificity, predictive values of the frozen rule-out, with exact CIs (FUTURE-AI Evaluation, General 4).

Positive = residual disease (the class the rule must not miss). 'Cleared' = test-negative. Sensitivity = 1 - FNR; specificity = share of
pCR patients cleared (the 'yield'). Frozen ANCHOR at lambda = 0.4764 (I-SPY 2 cal, CRC alpha = 0.10). Post hoc, descriptive: no re-fitting.
Output: reports/y5_sens_spec.md, reports/y5_sens_spec.csv, paper/latex/tab_sens_spec.tex"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from y_common import LAM, ROOT, cp, external, fused, log_access, rule_metrics  # noqa: E402

TRIPOD = None


def row(name, d, lam=LAM):
    m = rule_metrics(d.score, d.y, lam)
    s_lo, s_hi = cp(m["tp"], m["n_pos"]); p_lo, p_hi = cp(m["tn"], m["n_neg"])
    n_lo, n_hi = cp(m["tn"], m["cleared"]) if m["cleared"] else (float("nan"),) * 2
    return {"cohort": name, **m, "sens_lo": s_lo, "sens_hi": s_hi, "spec_lo": p_lo, "spec_hi": p_hi, "npv_lo": n_lo, "npv_hi": n_hi}


def main():
    log_access("y5", "preds/ANCHOR_fused.csv (cal, test) + ext_ispy1_scores + ext_nact_scores", "Y5 sensitivity / specificity table, post hoc descriptive (FUTURE-AI)")
    f = fused()
    e1, e2 = external()
    rows = [row("I-SPY 2 cal (threshold set here)", f[f.split == "cal"]), row("I-SPY 2 held-out test", f[f.split == "test"]),
            row("I-SPY 1 (external)", e1), row("NACT-Pilot (external)", e2)]
    t = f[f.split == "test"]
    from sklearn.metrics import roc_curve  # Youden comparator chosen on train out-of-fold (as in tier3_gate.md)
    tr = f[f.split == "train"]
    fpr, tpr, thr = roc_curve(tr.y, tr.score)
    yl = float(thr[(tpr - fpr).argmax()])
    rows.append(row(f"I-SPY 2 held-out test, Youden cut-off ({yl:.2f})", t, yl))
    d = pd.DataFrame(rows)
    d.to_csv(ROOT / "reports/y5_sens_spec.csv", index=False)
    pct = lambda v: f"{100 * v:.1f}"  # noqa: E731
    L = ["# Y5: sensitivity and specificity of the rule-out (post hoc, descriptive)", "",
         "Positive class = residual disease. **Sensitivity** = share of residual cancers *not* cleared (1 − miss rate). **Specificity** = share of pCR patients cleared (the 'yield'). "
         "**NPV** = share of cleared patients who truly have pCR; **PPV** = share of not-cleared patients with residual disease. Exact (Clopper-Pearson) 95% CIs. "
         f"Frozen ANCHOR, λ = {LAM:.4f} (CRC α = 0.10 on I-SPY 2 cal); the Youden row uses a cut-off chosen on train out-of-fold scores.", "",
         "| Cohort | Residual / pCR | Sensitivity (95% CI) | Specificity (95% CI) | NPV (95% CI) | PPV | TP / FN / TN / FP |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['cohort']} | {r['n_pos']} / {r['n_neg']} | {pct(r['sens'])}% ({pct(r['sens_lo'])}–{pct(r['sens_hi'])}) | "
                 f"{pct(r['spec'])}% ({pct(r['spec_lo'])}–{pct(r['spec_hi'])}) | {r['npv']:.2f} ({r['npv_lo']:.2f}–{r['npv_hi']:.2f}) | {r['ppv']:.2f} | "
                 f"{r['tp']} / {r['fn']} / {r['tn']} / {r['fp']} |")
    L += ["", "Reading: the rule is built for high sensitivity (a miss rate near 10%) and pays with low specificity (about a third of pCR patients cleared on "
          "I-SPY 2, 60% on I-SPY 1). NACT-Pilot has only 5 pCR patients, so its specificity is not interpretable. The Youden row shows the usual "
          "trade-off: higher specificity, but a sensitivity far below the 90% target."]
    (ROOT / "reports/y5_sens_spec.md").write_text("\n".join(L) + "\n")
    tex = [r"\begin{tabular}{lccccc}", r"\toprule", r"Cohort & Resid./pCR & Sensitivity & Specificity & NPV & PPV \\", r"\midrule"]
    for r in rows[:4]:
        tex.append(f"{r['cohort'].replace('(threshold set here)', '(cal)')} & {r['n_pos']}/{r['n_neg']} & {pct(r['sens'])}\\% ({pct(r['sens_lo'])}--{pct(r['sens_hi'])}) & "
                   f"{pct(r['spec'])}\\% ({pct(r['spec_lo'])}--{pct(r['spec_hi'])}) & {r['npv']:.2f} & {r['ppv']:.2f} \\\\")
    tex += [r"\bottomrule", r"\end{tabular}"]
    (ROOT / "paper/latex/tab_sens_spec.tex").write_text("\n".join(tex) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
