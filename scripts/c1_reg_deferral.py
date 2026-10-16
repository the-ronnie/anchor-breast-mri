"""C1: defer patients whose T0 -> T3 registration failed (label-free QC rule) before applying the rule-out.

QC signals (already in the frozen features, no labels needed):
  reg_qc_voi_dice     Dice of the warped T0 reader VOI with the T3 reader VOI
  bed_overlap_t3voi   share of the tumour bed that lies inside the T3 VOI
A patient is *deferred* (sent to standard work-up, never cleared) when reg_qc_voi_dice < tau.
Two variants at alpha = 0.10 for ANCHOR (fused):
  defer        frozen CRC threshold from I-SPY 2 cal; deferred patients simply are not cleared
  defer+recal  CRC threshold re-fitted on the non-deferred cal patients (the guarantee then covers the
               non-deferred population; valid because the QC rule is fixed and label-free)
tau is chosen on I-SPY 2 train (out-of-fold scores) + cal only, then applied to I-SPY 2 test and I-SPY 1.
Outputs: reports/c1_reg_deferral.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402

ALPHA = 0.10
TAUS = (0.0, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5)
MODEL = "ANCHOR_fused"


def load():
    f2 = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    p2 = pd.read_csv(ROOT / f"preds/{MODEL}.csv").merge(f2[["patient_id", "reg_qc_voi_dice", "bed_overlap_t3voi"]],
                                                         on="patient_id")
    f1 = pd.read_csv(ROOT / "data/derived_ispy1/features_table.csv").rename(columns={"pid": "patient_id"})
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", MODEL]].rename(columns={MODEL: "score"})
    p1 = e.merge(f1[["patient_id", "reg_qc_voi_dice", "bed_overlap_t3voi"]], on="patient_id").assign(split="ispy1")
    return pd.concat([p2, p1], ignore_index=True)


def outcome(d, lam):
    cl = (d.score < lam).values
    y = d.y.values.astype(int)
    fn = int((cl & (y == 1)).sum())
    return {"n": len(d), "cleared": int(cl.sum()), "fn": fn, "fnr": fn / max((y == 1).sum(), 1),
            "fnr_ci": clopper_pearson(fn, int((y == 1).sum())), "yield_pcr": (cl & (y == 0)).sum() / max((y == 0).sum(), 1),
            "npv": (cl & (y == 0)).sum() / cl.sum() if cl.any() else np.nan}


def evaluate(d, tau, recal):
    cal = d[d.split == "cal"]
    keep = lambda x: x[~(x.reg_qc_voi_dice.fillna(0) < tau)] if tau > 0 else x  # noqa: E731
    lam = crc_threshold((keep(cal) if recal else cal).query("y == 1").score.values, ALPHA)
    out = {}
    for sp in ("train", "cal", "test", "ispy1"):
        x = d[d.split == sp]
        deferred = (x.reg_qc_voi_dice.fillna(0) < tau) if tau > 0 else pd.Series(False, index=x.index)
        r = outcome(x.assign(score=np.where(deferred, 1.0, x.score)), lam)  # deferred patients are never cleared
        r["deferred"] = int(deferred.sum())
        out[sp] = r
    return lam, out


def main():
    d = load()
    L = ["# C1: registration-QC deferral before the rule-out (ANCHOR fused, α = 0.10)", "",
         "Deferred = warped-T0-VOI vs T3-VOI Dice < τ (label-free). Deferred patients are never cleared. "
         "'defer + recal' re-fits the CRC threshold on the non-deferred I-SPY 2 cal patients. τ is chosen on "
         "train (out-of-fold) + cal only.", "",
         "QC distribution (median, share < 0.1): " + "; ".join(
             f"{sp} {d[d.split == sp].reg_qc_voi_dice.median():.2f}, {100 * (d[d.split == sp].reg_qc_voi_dice.fillna(0) < 0.1).mean():.0f}%"
             for sp in ("train", "cal", "test", "ispy1")), ""]
    rows = []
    for recal in (False, True):
        for tau in TAUS:
            lam, out = evaluate(d, tau, recal)
            rows.append({"variant": "defer+recal" if recal else "defer", "tau": tau, "lambda": lam} |
                        {f"{sp}_{k}": v for sp, r in out.items() for k, v in r.items()})
    R = pd.DataFrame(rows)
    # choose tau on train + cal: net benefit = missed residual cases avoided - pCR patients no longer cleared
    # (ties -> smaller tau, i.e. fewer deferrals)
    base = R[(R.variant == "defer") & (R.tau == 0)].iloc[0]
    dev = R[R.variant == "defer"].assign(
        fn_saved=lambda x: base.train_fn + base.cal_fn - x.train_fn - x.cal_fn,
        pcr_lost=lambda x: (base.train_cleared - base.train_fn + base.cal_cleared - base.cal_fn)
        - (x.train_cleared - x.train_fn + x.cal_cleared - x.cal_fn))
    dev = dev[dev.tau > 0]
    dev = dev.assign(net=dev.fn_saved - dev.pcr_lost)
    best = dev.sort_values(["net", "tau"], ascending=[False, True]).iloc[0].tau
    L += ["## Choosing τ (train + cal only)", "", "| τ | missed residual avoided | pCR patients lost | net |", "|---|---|---|---|"]
    L += [f"| {r.tau:.2f} | {int(r.fn_saved)} | {int(r.pcr_lost)} | {int(r.net)} |" for _, r in dev.iterrows()] + [""]
    for sp, title in (("train", "I-SPY 2 train (out-of-fold scores; threshold from cal)"), ("cal", "I-SPY 2 cal (in-sample)"),
                      ("test", "I-SPY 2 test"), ("ispy1", "I-SPY 1 external")):
        L += [f"## {title}", "", "| Variant | τ | λ | Deferred | Cleared | Missed residual (FN) | FNR (95% CI) | % pCR cleared | NPV |",
              "|---|---|---|---|---|---|---|---|---|"]
        for _, r in R.iterrows():
            ci = r[f"{sp}_fnr_ci"]
            L.append(f"| {r.variant} | {r.tau:.2f} | {r['lambda']:.3f} | {r[f'{sp}_deferred']} | {r[f'{sp}_cleared']} | "
                     f"{r[f'{sp}_fn']} | {r[f'{sp}_fnr']:.3f} ({ci[0]:.3f}–{ci[1]:.3f}) | {100 * r[f'{sp}_yield_pcr']:.0f}% | "
                     f"{r[f'{sp}_npv']:.2f} |")
        L.append("")
    L += [f"**τ chosen on train + cal (best net benefit, then fewest deferrals):** {best:.2f}.", ""]
    (ROOT / "reports/c1_reg_deferral.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
