"""H1 (pre-registered: reports/round5_preregistration.md): ANCHOR with an automatic (nnU-Net T0) tumour-bed prior.

Inputs: data/auto_{ispy2,ispy1,nact}/features (pipeline --prior nnunet), preds/anchor_ext_auto_*.csv (frozen Siamese on
the automatic crops). Reference: the frozen expert pipeline on the same patients.
  (a) drop-in   frozen tab-core model + frozen Siamese + frozen stacker on automatic features / crops
  (b) refit     tab-core refit on train automatic features + frozen Siamese + frozen stacker (deviation from the
                pre-registration: the stacker is not refit, because the Siamese train scores are in-sample, not OOF)
  tabular only: expert tab-core vs automatic tab-core refit
All calibrated by CRC alpha = 0.10 on I-SPY 2 cal with their own scores (the frozen threshold applied to (a) is shown too).
Logged as gate "h1". Outputs: reports/h1_automation.md
"""
import csv
import datetime as dt
import getpass
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402
from c6_deferral_signals import logit, stacker  # noqa: E402
from p4_abbreviated import fit  # noqa: E402
from v2_evaluate import CORE, halves, merged  # noqa: E402
import evaluate_nact as EN  # noqa: E402


def auto_frame(coh):
    F = pd.DataFrame([json.loads(p.read_text()) for p in (ROOT / f"data/auto_{coh}/features").glob("*.json")]).rename(columns={"pid": "patient_id"})
    F["patient_id"] = F.patient_id.astype(str)
    F["log_T0_ftv"], F["log_T3_ftv"] = np.log1p(F.T0_ftv_ml), np.log1p(F.T3_ftv_ml)
    deep = pd.concat([pd.read_csv(p) for p in ROOT.glob(f"preds/anchor_ext_auto_{coh}_*.csv")])
    deep["patient_id"] = deep.patient_id.astype(str)
    return F.merge(deep[["patient_id", "score"]].rename(columns={"score": "deep_auto"}), on="patient_id", how="left")


def ext_line(name, s, lam, y):
    ok = np.isfinite(s); s, y = s[ok], y[ok]
    c = s < lam; fn, n1, n0 = int((c & (y == 1)).sum()), int((y == 1).sum()), int((y == 0).sum())
    lo, hi = clopper_pearson(fn, n1)
    return f"| {name} | {fn}/{n1} = {fn / n1:.3f} ({lo:.3f}–{hi:.3f}) | {'held' if lo <= 0.10 else 'broken'} | {int((c & (y == 0)).sum())}/{n0} |"


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "h1",
                                 "I-SPY 2 train+cal, I-SPY 1, NACT labels", "H1 automation audit per reports/round5_preregistration.md"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    d2 = sp.merge(merged(ROOT / "data/derived/features_table.csv", ROOT / "data/derived/long/features"), on="patient_id")
    tr, ca = d2[d2.split == "train"].reset_index(drop=True), d2[d2.split == "cal"].reset_index(drop=True)
    tab_frozen = fit(tr, CORE)  # reproduces the frozen ANCHOR-tab-core exactly
    st = stacker()
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    A2 = sp.merge(auto_frame("ispy2"), on="patient_id")
    atr, aca = A2[A2.split == "train"].reset_index(drop=True), A2[A2.split == "cal"].reset_index(drop=True)
    tab_refit = fit(atr, CORE)
    L = ["# H1: ANCHOR with an automatic tumour outline (nnU-Net T0 mask instead of the expert mask)", "",
         "Pre-registration: [round5_preregistration.md](round5_preregistration.md). No I-SPY 2 test data.", "",
         "## Agreement of the automatic T0 outline with the expert mask (I-SPY 2 train + cal)", "",
         f"Patients: {len(A2)}; prior used: " + ", ".join(f"{k} {v}" for k, v in A2.prior_method.value_counts().items()) + ". "
         f"Dice vs expert: median {A2.prior_nn_dice_vs_expert.median():.2f} (IQR {A2.prior_nn_dice_vs_expert.quantile(.25):.2f}–"
         f"{A2.prior_nn_dice_vs_expert.quantile(.75):.2f}); Dice < 0.3 in {100 * (A2.prior_nn_dice_vs_expert < 0.3).mean():.0f}%.", ""]
    y = aca.y.values
    fused = lambda tabs, deep: st.predict_proba(np.c_[logit(tabs), logit(deep)])[:, 1]  # noqa: E731
    scores = {"expert pipeline (frozen ANCHOR)": fz.score.reindex(aca.patient_id).values,
              "automatic, drop-in (frozen models)": fused(tab_frozen(aca), aca.deep_auto.values),
              "automatic, tab-core refit": fused(tab_refit(aca), aca.deep_auto.values),
              "tabular only: expert tab-core": tab_frozen(ca.set_index("patient_id").loc[aca.patient_id].reset_index()),
              "tabular only: automatic tab-core refit": tab_refit(aca)}
    L += ["## Primary: I-SPY 2 cal (same patients; each score calibrated on its own cal scores)", "",
          "| Score | Cal AUROC | Cal halves: mean FNR | Cal halves: % pCR cleared |", "|---|---|---|---|"]
    lams = {}
    for k, s in scores.items():
        h = halves(s, y)
        lams[k] = crc_threshold(s[y == 1], 0.10)
        L.append(f"| {k} | {roc_auc_score(y, s):.3f} | {h[0]:.3f} | {100 * h[1]:.0f}% |")
    lam_frozen = crc_threshold(fz[(fz.split == "cal") & (fz.y == 1)].score.values, 0.10)
    s_a = scores["automatic, drop-in (frozen models)"]
    L += ["", f"Drop-in without recalibration (frozen λ = {lam_frozen:.3f} on automatic scores): cal FNR "
          f"{((s_a < lam_frozen) & (y == 1)).sum() / (y == 1).sum():.3f}, {100 * ((s_a < lam_frozen) & (y == 0)).sum() / (y == 0).sum():.0f}% of pCR cleared.", ""]
    # external
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "ANCHOR_fused"]].merge(auto_frame("ispy1"), on="patient_id")
    lab = EN.read_labels().dropna(subset=["y"])[["patient_id", "y"]]
    en = pd.read_csv(ROOT / "preds/ext_nact_scores.csv")[["patient_id", "subtype", "ANCHOR_fused"]].merge(lab, on="patient_id").merge(auto_frame("nact"), on="patient_id")
    L += ["## External (threshold from I-SPY 2 cal, each score its own)", "",
          "| Cohort · score | Missed / residual = FNR (95% CI) | Guarantee | pCR cleared |", "|---|---|---|---|"]
    for coh, e in (("I-SPY 1", e1), ("NACT-Pilot", en)):
        ye = e.y.values.astype(int)
        L.append(ext_line(f"{coh} · expert pipeline", e.ANCHOR_fused.values, lam_frozen, ye))
        L.append(ext_line(f"{coh} · automatic, drop-in", fused(tab_frozen(e), e.deep_auto.values), lams["automatic, drop-in (frozen models)"], ye))
        L.append(ext_line(f"{coh} · automatic, tab-core refit", fused(tab_refit(e), e.deep_auto.values), lams["automatic, tab-core refit"], ye))
    (ROOT / "reports/h1_automation.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
