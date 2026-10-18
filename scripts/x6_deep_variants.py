"""X6 / P4 (deep): MedicalNet-pretrained Siamese (anchor_mednet) and abbreviated-protocol Siamese (anchor_ap) vs the
frozen Siamese (anchor). No test data: train OOF / cal / I-SPY 1 (+ NACT-Pilot if scored).

Per deep model: cal AUROC, cal-halves certified yield (CRC alpha = 0.10); I-SPY 1 AUROC, misses, % pCR cleared.
Fused: logistic stacker on [logit tab, logit deep] fit on train OOF (as tier3_analysis.fuse), with tab = frozen
tab-core for anchor / anchor_mednet and tab-core-AP (no late phase, scripts/p4_abbreviated.py) for anchor_ap.
Logged as gate "x6_p4" (I-SPY 1 / NACT labels).
Outputs: reports/x6_deep_variants.md
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402
from c6_deferral_signals import logit  # noqa: E402
from p4_abbreviated import LATE, fit  # noqa: E402
from v2_evaluate import CORE, halves, merged  # noqa: E402
import evaluate_nact as EN  # noqa: E402

MODELS = {"anchor": "frozen Siamese (scratch)", "anchor_mednet": "MedicalNet-initialised Siamese", "anchor_ap": "abbreviated-protocol Siamese (no late phase)"}


def ext_cells(y, s, lam):
    ok = np.isfinite(s); y, s = y[ok], s[ok]
    c = s < lam; fn, n1 = int((c & (y == 1)).sum()), int((y == 1).sum())
    lo, hi = clopper_pearson(fn, n1)
    return f"{roc_auc_score(y, s):.3f} | {fn}/{n1} = {fn / n1:.3f} ({lo:.2f}–{hi:.2f}) | {100 * (c & (y == 0)).sum() / (y == 0).sum():.0f}%"


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "x6_p4",
                                 "I-SPY 1 + NACT labels (deep variants)", "X6 MedicalNet Siamese / P4 abbreviated-protocol Siamese"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id")
    tr = d2[d2.split == "train"].reset_index(drop=True)
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "anchor"]]
    d1 = e1.merge(merged(ROOT / "data/derived_ispy1/features_table.csv", ROOT / "data/derived_ispy1/long/features"), on="patient_id")
    y1 = d1.y.values.astype(int)
    fn_, _ = EN.load_nact()
    dn = EN.read_labels().dropna(subset=["y", "subtype"])[["patient_id", "y", "subtype"]].merge(fn_, on="patient_id")
    dn["log_T0_ftv"], dn["log_T3_ftv"] = np.log1p(dn.T0_ftv_ml), np.log1p(dn.T3_ftv_ml)
    yn = dn.y.values.astype(int)

    def nact_miss(s, lam):
        ok = np.isfinite(s)
        return f"{int(((s < lam) & (yn == 1) & ok).sum())}/{int(((yn == 1) & ok).sum())}"
    tabs = {"core": fit(tr, CORE), "ap": fit(tr, [c for c in CORE if c not in LATE])}
    # train OOF tab scores (5-fold, as the frozen tab-core preds file) for the stacker
    oof = {k: np.full(len(tr), np.nan) for k in tabs}
    for k, cols in (("core", CORE), ("ap", [c for c in CORE if c not in LATE])):
        for f in range(5):
            m = tr.cv_fold.values == f
            oof[k][m] = fit(tr[~m].reset_index(drop=True), cols)(tr[m])
    L = ["# X6 / P4: deep variants (no test data)", "", "CRC α = 0.10 on I-SPY 2 cal; I-SPY 1 labels already unlocked (logged).", "",
         "| Model | Cal AUROC | Cal halves: FNR / % pCR cleared | I-SPY 1 AUROC | I-SPY 1 missed / residual (95% CI) | I-SPY 1 % pCR cleared | NACT missed / residual |",
         "|---|---|---|---|---|---|---|"]
    for name, label in MODELS.items():
        p = ROOT / f"preds/{name}.csv"
        if not p.exists():
            L.append(f"| {label} | (not available yet) | | | | | |"); continue
        d = pd.read_csv(p).assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
        ext = d1.anchor.values if name == "anchor" else pd.read_csv(ROOT / f"preds/{name}_ext_ispy1.csv").set_index("patient_id").score.reindex(d1.patient_id).values
        cal = d2[d2.split == "cal"]
        s_cal = d.score.reindex(cal.patient_id).values; y_cal = cal.y.values
        lam = crc_threshold(s_cal[y_cal == 1], 0.10); h = halves(s_cal, y_cal)
        nf = ROOT / f"preds/{name}_ext_nact.csv"
        en = pd.read_csv(nf).set_index("patient_id").score.reindex(dn.patient_id).values if nf.exists() else np.full(len(dn), np.nan)
        L.append(f"| {label} | {roc_auc_score(y_cal, s_cal):.3f} | {h[0]:.3f} / {100 * h[1]:.0f}% | {ext_cells(y1, ext, lam)} | {nact_miss(en, lam)} |")
        # fused
        tk = "ap" if name == "anchor_ap" else "core"
        s_tr = d.score.reindex(tr.patient_id).values
        ok = np.isfinite(s_tr) & np.isfinite(oof[tk])
        st = LogisticRegression().fit(np.c_[logit(oof[tk][ok]), logit(s_tr[ok])], tr.y.values[ok])
        fu = lambda dd, deep: st.predict_proba(np.c_[logit(tabs[tk](dd)), logit(deep)])[:, 1]  # noqa: E731
        f_cal, f_ext = fu(cal, s_cal), fu(d1, ext)
        lamf = crc_threshold(f_cal[y_cal == 1], 0.10); hf = halves(f_cal, y_cal)
        L.append(f"| → fused with tab-core{'-AP' if tk == 'ap' else ''} (stacker {st.coef_[0][0]:.2f} / {st.coef_[0][1]:.2f}) | "
                 f"{roc_auc_score(y_cal, f_cal):.3f} | {hf[0]:.3f} / {100 * hf[1]:.0f}% | {ext_cells(y1, f_ext, lamf)} | "
                 f"{nact_miss(fu(dn, en) if np.isfinite(en).all() else np.full(len(dn), np.nan), lamf)} |")
    (ROOT / "reports/x6_deep_variants.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
