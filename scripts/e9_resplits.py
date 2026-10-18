"""E9 (pre-registered: reports/round4_preregistration.md): tab-core vs v2-tab over 200 random re-splits of I-SPY 2.

Each re-split: train / cal / test of the frozen sizes (517 / 173 / 175), stratified by subtype x outcome; both models
fit on train with the frozen recipe (scripts/v2_evaluate.py design + LogisticRegressionCV); CRC alpha = 0.10 on cal;
test FNR and % pCR cleared, overall and per subtype. Logged as gate "e9" (uses all I-SPY 2 labels).
Outputs: reports/e9_resplits.md, preds/e9_resplits.csv
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegressionCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from v2_evaluate import CORE, SUBS, TRAJ, merged  # noqa: E402

N_SPLITS, ALPHA = 200, 0.10


def design(d, cols, med=None):
    X = d[cols].astype(float).replace([np.inf, -np.inf], np.nan)
    for s in ("HR+/HER2-", "HR-/HER2+", "TN"):
        X[f"sub_{s}"] = (d.subtype == s).astype(float).values
    return X.fillna(med) if med is not None else X


def fit_score(tr, cols, others):
    med = design(tr, cols).median()
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000))
    m.fit(design(tr, cols, med).values, tr.y.values)
    return [m.predict_proba(design(o, cols, med).values)[:, 1] for o in others]


def split(d, rng):
    tr, ca, te = [], [], []
    for _, g in d.groupby(["subtype", "y"]):
        idx = rng.permutation(g.index.values)
        n_tr, n_ca = round(len(idx) * 517 / 865), round(len(idx) * 173 / 865)
        tr += list(idx[:n_tr]); ca += list(idx[n_tr:n_tr + n_ca]); te += list(idx[n_tr + n_ca:])
    return d.loc[tr], d.loc[ca], d.loc[te]


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "e9",
                                 "all I-SPY 2 labels (re-splits)", "E9 per reports/round4_preregistration.md"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d = sp[["patient_id", "y", "subtype"]].merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"),
                                                 on="patient_id").reset_index(drop=True)
    rng = np.random.default_rng(2026)
    rows = []
    for k in range(N_SPLITS):
        tr, ca, te = split(d, rng)
        r = {"split": k}
        for name, cols in (("tab", CORE), ("v2", CORE + TRAJ)):
            s_ca, s_te = fit_score(tr, cols, (ca, te))
            lam = crc_threshold(s_ca[ca.y.values == 1], ALPHA)
            c, y = s_te < lam, te.y.values
            r[f"{name}_fnr"] = (c & (y == 1)).sum() / (y == 1).sum()
            r[f"{name}_yield"] = (c & (y == 0)).sum() / (y == 0).sum()
            for g in SUBS:
                m = (te.subtype == g).values
                r[f"{name}_fn_{g}"], r[f"{name}_pos_{g}"] = int((c & (y == 1) & m).sum()), int(((y == 1) & m).sum())
                r[f"{name}_tn_{g}"], r[f"{name}_neg_{g}"] = int((c & (y == 0) & m).sum()), int(((y == 0) & m).sum())
        rows.append(r)
        if k % 20 == 0:
            print(k, flush=True)
    R = pd.DataFrame(rows)
    R.to_csv(ROOT / "preds/e9_resplits.csv", index=False)
    dy = 100 * (R.v2_yield - R.tab_yield)
    L = ["# E9: tab-core vs v2-tab over 200 random re-splits of I-SPY 2", "",
         "Pre-registration: [round4_preregistration.md](round4_preregistration.md). Frozen split sizes (517 / 173 / 175), stratified by "
         "subtype × outcome; both models refit per re-split; CRC α = 0.10 on cal. Percentiles describe split-to-split variation.", "",
         "| Model | Mean test FNR | Share of re-splits with FNR > 0.10 | Mean % pCR cleared (2.5–97.5 pct) |", "|---|---|---|---|"]
    for name, lab in (("tab", "tab-core (15)"), ("v2", "v2-tab (22, + trajectory)")):
        yv = 100 * R[f"{name}_yield"]
        L.append(f"| {lab} | {R[f'{name}_fnr'].mean():.3f} | {100 * (R[f'{name}_fnr'] > ALPHA).mean():.0f}% | "
                 f"{yv.mean():.1f}% ({np.percentile(yv, 2.5):.0f}–{np.percentile(yv, 97.5):.0f}) |")
    L += ["", f"**Paired difference v2-tab − tab-core in % pCR cleared:** mean {dy.mean():+.1f} points "
          f"(2.5–97.5 pct {np.percentile(dy, 2.5):+.1f} to {np.percentile(dy, 97.5):+.1f}); v2-tab clears more in "
          f"{100 * (dy > 0).mean():.0f}% of re-splits, the same in {100 * (dy == 0).mean():.0f}%, fewer in {100 * (dy < 0).mean():.0f}%. "
          f"Paired difference in FNR: mean {R.v2_fnr.mean() - R.tab_fnr.mean():+.3f}.", "",
          "Per subtype (pooled over re-splits):", "", "| Subtype | tab-core FNR | v2-tab FNR | tab-core % pCR cleared | v2-tab % pCR cleared |",
          "|---|---|---|---|---|"]
    for g in SUBS:
        f = lambda n, a, b: R[f"{n}_{a}_{g}"].sum() / max(R[f"{n}_{b}_{g}"].sum(), 1)  # noqa: E731
        L.append(f"| {g} | {f('tab', 'fn', 'pos'):.3f} | {f('v2', 'fn', 'pos'):.3f} | {100 * f('tab', 'tn', 'neg'):.0f}% | {100 * f('v2', 'tn', 'neg'):.0f}% |")
    (ROOT / "reports/e9_resplits.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
