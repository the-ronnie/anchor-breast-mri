"""E2: one-shot external evaluation on Breast-MRI-NACT-Pilot, as pre-registered in reports/e2_nact_preregistration.md.

Tabular models are refit on I-SPY 2 train exactly as for I-SPY 1 (functions imported from evaluate_external.py) and
checked to reproduce the frozen cal scores. Deep scores, when present, come from preds/<model>_ext_nact.csv
(frozen weights; scored on Ada) and the fused ANCHOR uses the frozen stacker. Thresholds: CRC on I-SPY 2 cal.

Usage:
  python scripts/evaluate_nact.py --check                       # no labels: refit check + cohort counts
  python scripts/evaluate_nact.py --unlock --reason "..."       # reads the outcome sheet; logged
Outputs: reports/e2_nact.md, reports/e2_nact.json, preds/ext_nact_scores.csv
"""
import argparse
import csv
import datetime as dt
import getpass
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import evaluate_external as EX  # noqa: E402
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402

DERN = ROOT / "data/derived_nact"
SHEET = ROOT / "data/locked/SharedClinicalAndRFS.xls"
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]


def load_nact():
    f = pd.DataFrame([json.loads(p.read_text()) for p in sorted((DERN / "features").glob("*.json"))])
    f = f.rename(columns={"pid": "patient_id"})
    n_all = len(f)
    f = f[(f.T0_nphases >= 3) & (f.T3_nphases >= 3)]
    rad = DERN / "radiomics.csv"
    if rad.exists():
        f = f.merge(pd.read_csv(rad).rename(columns={"pid": "patient_id"}), on="patient_id", how="left")
    return EX.prep(f), n_all


def read_labels():
    d = pd.read_excel(SHEET, sheet_name="Clinical and DFS Data")
    d = d[d["Patient ID"].notna()]
    num = lambda c: pd.to_numeric(d[c], errors="coerce")  # noqa: E731
    out = pd.DataFrame({"patient_id": d["Patient ID"].astype(str).str.replace("_", "-"),
                        "path": num("path size (cm)"), "ln": num("LN"), "er": num("ER positive"),
                        "pr": num("PR Positive"), "her2": num("HER2 Positive"),
                        "censor": num("censor"), "dfs_weeks": num("DFS time (weeks)")})
    out["pcr"] = np.where(out.path.isna() | out.ln.isna(), np.nan, ((out.path == 0) & (out.ln == 0)).astype(float))
    hr = np.where(out.er.isna() & out.pr.isna(), np.nan, ((out.er == 1) | (out.pr == 1)).astype(float))
    her2 = out.her2.values
    sub = np.full(len(out), None, object)
    ok = ~np.isnan(hr) & ~np.isnan(her2)
    sub[ok & (hr == 1) & (her2 == 0)] = "HR+/HER2-"; sub[ok & (hr == 1) & (her2 == 1)] = "HR+/HER2+"
    sub[ok & (hr == 0) & (her2 == 1)] = "HR-/HER2+"; sub[ok & (hr == 0) & (her2 == 0)] = "TN"
    out["subtype"], out["y"] = sub, 1 - out.pcr
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--unlock", action="store_true")
    ap.add_argument("--reason", default="")
    a = ap.parse_args()
    d2, rcols = EX.load_ispy2()
    dn, n_all = load_nact()
    print(f"NACT-Pilot processed: {n_all}; after the >= 3-phase rule: {len(dn)}")
    models = {}
    for name in EX.SPECS:
        if name == "B3_radiomics" and not any(c.startswith("rad_") for c in dn.columns):
            continue
        m, cols, med = EX.fit_model(name, d2, rcols)
        cal = d2.split == "cal"
        ref = pd.read_csv(ROOT / f"preds/{name}.csv").set_index("patient_id").score
        mine = pd.Series(EX.score(m, cols, med, d2[cal], rcols, name), index=d2.patient_id[cal])
        dev = float((mine - ref.reindex(mine.index)).abs().max())
        print(f"{name}: refit vs frozen cal scores max |diff| = {dev:.2e}")
        if dev > (2e-3 if EX.SPECS[name][2] else 1e-6):
            sys.exit(f"{name}: refit does not reproduce the frozen model")
        models[name] = (m, cols, med)
    if not a.unlock:
        return
    if not a.reason:
        sys.exit("--reason required")
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(),
                                 "e2_external_nact", SHEET.name, a.reason])
    lab = read_labels()
    dn = dn.drop(columns=[c for c in ("subtype", "y") if c in dn]).merge(lab, on="patient_id", how="left")
    excl = {"no label": int(dn.y.isna().sum()), "no receptor status": int((dn.y.notna() & dn.subtype.isna()).sum())}
    dn = dn[dn.y.notna() & dn.subtype.notna()].reset_index(drop=True)
    print(f"labelled: {len(dn)} (residual {int(dn.y.sum())}, pCR {int((dn.y == 0).sum())}); excluded {excl}")
    scores = {name: pd.Series(EX.score(m, cols, med, dn, rcols, name), index=dn.patient_id.values)
              for name, (m, cols, med) in models.items()}
    for name in ("anchor", "b5_t3"):
        f = ROOT / f"preds/{name}_ext_nact.csv"
        if f.exists():
            scores[name] = pd.read_csv(f).set_index("patient_id").score.reindex(dn.patient_id.values)
    if "anchor" in scores:
        import tier3_analysis as T3
        st = T3.fuse("ANCHOR_tab_core", "anchor", "ANCHOR_fused")
        X = np.column_stack([T3.logit(scores["ANCHOR_tab_core"].values), T3.logit(scores["anchor"].values)])
        ok = np.isfinite(X).all(1); fz = np.full(len(X), np.nan); fz[ok] = st.predict_proba(X[ok])[:, 1]
        scores["ANCHOR_fused"] = pd.Series(fz, index=dn.patient_id.values)
    out = {"n": len(dn), "n_residual": int(dn.y.sum()), "excluded": excl,
           "subtypes": dn.subtype.value_counts().to_dict(), "models": {}}
    L = ["# E2: Breast-MRI-NACT-Pilot external test (one shot)", "",
         f"Pre-registration: [e2_nact_preregistration.md](e2_nact_preregistration.md). Every read of the outcome sheet is logged in `test_access_log.csv` (16 Oct: tabular models; 17 Oct: deep / fused added, tabular rows unchanged). "
         f"Cohort: {n_all} processed → {len(dn)} labelled with receptor status ({int(dn.y.sum())} residual, "
         f"{int((dn.y == 0).sum())} pCR); excluded {excl}. Subtypes: {out['subtypes']}.", "",
         "| Model | AUROC (95% CI) | α | Cleared | % of pCR cleared | Observed FNR (95% CI) | Mondrian FNR | Held? |",
         "|---|---|---|---|---|---|---|---|"]
    defer = dn.reg_qc_voi_dice.fillna(0).values < 0.1
    for name, s in scores.items():
        cal = pd.read_csv(ROOT / f"preds/{name}.csv"); cal = cal[cal.split == "cal"]
        e = pd.DataFrame({"score": s.values, "y": dn.y.values, "subtype": dn.subtype.values, "defer": defer}).dropna(subset=["score"])
        r = {"n": len(e), "auroc": bootstrap_ci(e.y.values, e.score.values)}
        for alpha in (0.10, 0.05):
            r[f"alpha={alpha}"] = EX.rule_out(cal, e, alpha)
            lam = crc_threshold(cal.score[cal.y == 1].values, alpha)
            cl = (e.score.values < lam) & ~e.defer.values
            fn, npos = int((cl & (e.y.values == 1)).sum()), int((e.y == 1).sum())
            r[f"alpha={alpha}"]["with_qc_deferral"] = {"fn": fn, "fnr": fn / npos, "fnr_ci95": clopper_pearson(fn, npos),
                                                       "cleared": int(cl.sum())}
            p = r[f"alpha={alpha}"]["plain"]
            lo, hi = p["fnr_ci95"]
            L.append(f"| {name} | {r['auroc'][0]:.3f} ({r['auroc'][1]:.2f}–{r['auroc'][2]:.2f}) | {alpha:.2f} | {p['cleared']} | "
                     f"{100 * p['yield_pcr']:.0f}% | {p['fnr']:.3f} ({lo:.3f}–{hi:.3f}) | {r[f'alpha={alpha}']['mondrian']['fnr']:.3f} | "
                     f"{'yes' if lo <= alpha else '**no**'} |")
        out["models"][name] = r
    L += ["", "QC deferral (warped-VOI Dice < 0.1, C1) at α = 0.10: " + "; ".join(
        f"{k} FNR {v['alpha=0.1']['with_qc_deferral']['fnr']:.3f}" for k, v in out["models"].items()) + "."]
    (ROOT / "reports/e2_nact.json").write_text(json.dumps(out, indent=1, default=float))
    (ROOT / "reports/e2_nact.md").write_text("\n".join(L) + "\n")
    per = dn[["patient_id", "y", "subtype"]].copy()
    for name, s in scores.items():
        per[name] = s.values
    per.to_csv(ROOT / "preds/ext_nact_scores.csv", index=False)
    print("\n".join(L))


if __name__ == "__main__":
    main()
