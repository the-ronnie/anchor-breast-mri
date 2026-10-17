"""C7 (#7): learning curve - how many training patients does the certified rule-out need?

Training set: random stratified subsamples of the I-SPY 2 train split (n = 50 ... 517, 20 repeats); calibration fixed
(the full I-SPY 2 cal split, CRC alpha = 0.10); evaluation on the I-SPY 2 test split and on I-SPY 1. Models: the
ANCHOR-tab-core recipe and B1 (FTV only) for reference. Output: reports/c7_learning_curve.md, fig_c7_learning_curve.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
import c3b_harmonisation as H  # noqa: E402  (external cohort loader)
import e3_internal_external as E3  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402

NS = (50, 100, 150, 200, 300, 400, 517)
REPS = 20
MODELS = {"ANCHOR-tab-core": (E3.CORE, True), "B1 FTV": (["log_T3_ftv"], False)}


def main():
    d2 = E3.load()
    e1 = H.external("derived_ispy1")
    tr, cal, te = (d2[d2.split == s] for s in ("train", "cal", "test"))
    rng = np.random.default_rng(2026)
    rows = []
    for n in NS:
        for rep in range(REPS if n < len(tr) else 1):
            idx = []
            for (_, g) in tr.groupby(["subtype", "y"]):  # stratified subsample
                k = max(1, int(round(n * len(g) / len(tr))))
                idx += list(rng.choice(g.index, min(k, len(g)), replace=False))
            sub = tr.loc[idx]
            for name, (cols, s) in MODELS.items():
                med = E3.design(sub, cols, s).median()
                m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
                m.fit(E3.design(sub, cols, s, med).values, sub.y.values)
                sc = lambda d: m.predict_proba(E3.design(d, cols, s, med).values)[:, 1]  # noqa: E731
                s_cal, s_te, s_1 = sc(cal), sc(te), sc(e1)
                lam = crc_threshold(s_cal[cal.y.values == 1], 0.10)
                r = {"n": len(sub), "rep": rep, "model": name}
                for nm, ss, yy in (("test", s_te, te.y.values), ("ispy1", s_1, e1.y.values.astype(int))):
                    cl = ss < lam
                    r[f"{nm}_auroc"] = roc_auc_score(yy, ss)
                    r[f"{nm}_fnr"] = (cl & (yy == 1)).sum() / (yy == 1).sum()
                    r[f"{nm}_yield"] = (cl & (yy == 0)).sum() / (yy == 0).sum()
                rows.append(r)
    R = pd.DataFrame(rows)
    g = R.groupby(["model", "n"]).agg(["mean", "std"])
    L = ["# C7: learning curve (training-set size), α = 0.10", "",
         f"Stratified subsamples of I-SPY 2 train ({REPS} repeats per size); calibration fixed (full cal split); "
         "evaluated on the I-SPY 2 test split and I-SPY 1. Cells: mean (SD over repeats).", "",
         "| Model | n train | Test AUROC | Test FNR | Test % pCR cleared | I-SPY 1 AUROC | I-SPY 1 FNR | I-SPY 1 % pCR cleared |",
         "|---|---|---|---|---|---|---|---|"]
    for (mod, n), r in g.iterrows():
        f = lambda c, pct=False: (f"{100 * r[(c, 'mean')]:.0f}% ({100 * np.nan_to_num(r[(c, 'std')]):.0f})" if pct  # noqa: E731
                                  else f"{r[(c, 'mean')]:.3f} ({np.nan_to_num(r[(c, 'std')]):.3f})")
        L.append(f"| {mod} | {n} | {f('test_auroc')} | {f('test_fnr')} | {f('test_yield', True)} | {f('ispy1_auroc')} | "
                 f"{f('ispy1_fnr')} | {f('ispy1_yield', True)} |")
    (ROOT / "reports/c7_learning_curve.md").write_text("\n".join(L) + "\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(12, 3.4))
    for mod in MODELS:
        x = R[R.model == mod].groupby("n").mean(numeric_only=True)
        for a, (c, t) in zip(ax, (("test_auroc", "test AUROC"), ("test_yield", "test % pCR cleared (α = 10%)"),
                                  ("ispy1_fnr", "I-SPY 1 FNR"))):
            a.plot(x.index, x[c], "o-", label=mod); a.set_title(t, fontsize=9); a.set_xlabel("training patients")
    ax[2].axhline(0.10, color="k", lw=0.7, ls=":"); ax[0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_c7_learning_curve.png", dpi=120); plt.close(fig)
    print("\n".join(L))


if __name__ == "__main__":
    main()
