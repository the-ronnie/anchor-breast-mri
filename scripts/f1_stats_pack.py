"""F1: statistics pack for the report (no new test look: uses the already-unlocked v2 / frozen predictions).

  1. Paired comparison of ANCHOR v2 vs frozen ANCHOR (fused) on the I-SPY 2 test split and I-SPY 1: exact McNemar
     on pCR patients cleared and on residual patients missed; paired bootstrap CI of the differences.
  2. Calibration: slope / intercept (logistic recalibration), Brier score, reliability curves; I-SPY 2 test,
     I-SPY 1, NACT-Pilot.
  3. Operating curves: % pCR cleared and realised FNR vs alpha (0.02-0.20), thresholds from I-SPY 2 cal.
  4. Precision of subgroup FNRs: Clopper-Pearson upper bound when 10% of n residual cases are missed, and the
     number of residual cases needed for that bound to fall below 0.15 / 0.20; actual subgroup sizes.
Outputs: reports/f1_stats_pack.md, reports/fig_f1_calibration.png, reports/fig_f1_alpha.png
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import brier_score_loss

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import calibration_slope_intercept, clopper_pearson  # noqa: E402

SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
ALPHAS = np.round(np.arange(0.02, 0.201, 0.01), 2)


def cohorts():
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv")
    v2 = pd.read_csv(ROOT / "preds/ANCHOR_v2.csv")
    cal = {"fused": fz[fz.split == "cal"], "v2": v2[v2.split == "cal"]}
    te = fz[fz.split == "test"][["patient_id", "y", "subtype", "score"]].rename(columns={"score": "fused"}).merge(
        v2[v2.split == "test"][["patient_id", "score"]].rename(columns={"score": "v2"}), on="patient_id")
    e1 = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", "ANCHOR_fused"]].rename(
        columns={"ANCHOR_fused": "fused"}).merge(pd.read_csv(ROOT / "preds/ANCHOR_v2_ext_ispy1.csv")[["patient_id", "score"]].rename(
            columns={"score": "v2"}), on="patient_id")
    en = pd.read_csv(ROOT / "preds/ext_nact_scores.csv")[["patient_id", "y", "subtype", "ANCHOR_fused"]].rename(
        columns={"ANCHOR_fused": "fused"}).dropna(subset=["fused"])
    return cal, {"I-SPY 2 test": te, "I-SPY 1": e1, "NACT-Pilot": en}


def lam(cal, m, a=0.10):
    c = cal[m]
    return crc_threshold(c.score[c.y == 1].values, a)


def paired(d, lf, lv, rng, n=5000):
    y = d.y.values.astype(int)
    cf, cv = d.fused.values < lf, d.v2.values < lv
    out = {}
    for name, grp in (("pCR cleared", y == 0), ("residual missed", y == 1)):
        a, b = cv & ~cf & grp, cf & ~cv & grp
        n10, n01 = int(a.sum()), int(b.sum())
        p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
        diffs = []
        idx0 = np.where(grp)[0]
        for _ in range(n):
            s = rng.choice(idx0, len(idx0))
            diffs.append(cv[s].mean() - cf[s].mean())
        out[name] = (n10, n01, p, cv[grp].mean() - cf[grp].mean(), *np.percentile(diffs, [2.5, 97.5]))
    return out


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "f1_stats",
                                 "preds/ANCHOR_fused.csv + ANCHOR_v2.csv (test) + I-SPY 1 + NACT", "F1 statistics pack on already-unlocked predictions"])
    cal, C = cohorts()
    lf, lv = lam(cal, "fused"), lam(cal, "v2")
    rng = np.random.default_rng(0)
    L = ["# F1: statistics pack", "", "Uses predictions already unlocked (frozen ANCHOR, ANCHOR v2); thresholds from I-SPY 2 cal (CRC α = 0.10 unless stated).", "",
         "## 1. ANCHOR v2 vs frozen ANCHOR (paired)", "",
         "| Cohort | Outcome | v2 only | frozen only | Exact McNemar p | Difference v2 − frozen (paired bootstrap 95% CI) |", "|---|---|---|---|---|---|"]
    for k in ("I-SPY 2 test", "I-SPY 1"):
        for name, (n10, n01, p, dlt, lo, hi) in paired(C[k], lf, lv, rng).items():
            L.append(f"| {k} | {name} | {n10} | {n01} | {p:.3f} | {100 * dlt:+.1f} points ({100 * lo:+.1f} to {100 * hi:+.1f}) |")
    # calibration
    L += ["", "## 2. Calibration", "", "| Cohort | Model | n | Observed residual rate | Mean predicted | Calibration intercept | Slope | Brier |",
          "|---|---|---|---|---|---|---|---|"]
    fig, ax = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for i, (k, d) in enumerate(C.items()):
        for m, col in (("fused", "#1f77b4"), ("v2", "#d62728")):
            if m not in d:
                continue
            y, p = d.y.values.astype(int), d[m].values
            cs = calibration_slope_intercept(y, p) if len(np.unique(y)) > 1 else {"intercept": np.nan, "slope": np.nan}
            L.append(f"| {k} | {m} | {len(d)} | {y.mean():.2f} | {p.mean():.2f} | {cs['intercept']:.2f} | {cs['slope']:.2f} | {brier_score_loss(y, p):.3f} |")
            q = pd.qcut(p, 5 if len(d) > 60 else 3, duplicates="drop")
            g = pd.DataFrame({"p": p, "y": y, "q": q}).groupby("q", observed=True).mean()
            ax[i].plot(g.p, g.y, "o-", color=col, label="frozen ANCHOR" if m == "fused" else "ANCHOR v2")
        ax[i].plot([0, 1], [0, 1], ":", color="grey"); ax[i].set_title(k); ax[i].set_xlabel("predicted risk of residual disease")
        ax[i].set_xlim(0, 1); ax[i].set_ylim(0, 1.02)
    ax[0].set_ylabel("observed residual rate"); ax[0].legend(frameon=False)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_f1_calibration.png", dpi=150); plt.close(fig)
    # alpha curves
    L += ["", "## 3. Operating curves (threshold from I-SPY 2 cal at each α)", "",
          "| α | " + " | ".join(f"{k} {m}: FNR / % pCR" for k in ("I-SPY 2 test", "I-SPY 1") for m in ("fused", "v2")) + " | NACT fused: FNR |",
          "|---|" + "---|" * 5]
    curves = {}
    for a in ALPHAS:
        cells = []
        for k in ("I-SPY 2 test", "I-SPY 1", "NACT-Pilot"):
            d = C[k]; y = d.y.values.astype(int)
            for m in ("fused", "v2"):
                if m not in d:
                    continue
                c = d[m].values < lam(cal, m, a)
                fnr, yl = (c & (y == 1)).sum() / (y == 1).sum(), (c & (y == 0)).sum() / max((y == 0).sum(), 1)
                curves.setdefault((k, m), []).append((a, fnr, yl))
                cells.append(f"{fnr:.3f}" if k == "NACT-Pilot" else f"{fnr:.3f} / {100 * yl:.0f}%")
        if a in (0.02, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20):
            L.append(f"| {a:.2f} | " + " | ".join(cells) + " |")
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    sty = {"fused": "-", "v2": "--"}; colc = {"I-SPY 2 test": "#1f77b4", "I-SPY 1": "#ff7f0e", "NACT-Pilot": "#2ca02c"}
    for (k, m), v in curves.items():
        v = np.array(v)
        ax[0].plot(v[:, 0], v[:, 1], sty[m], color=colc[k], label=f"{k}, {'frozen' if m == 'fused' else 'v2'}")
        if k != "NACT-Pilot":
            ax[1].plot(v[:, 0], 100 * v[:, 2], sty[m], color=colc[k])
    ax[0].plot(ALPHAS, ALPHAS, ":", color="grey", label="FNR = α")
    ax[0].set_xlabel("α (target miss rate)"); ax[0].set_ylabel("realised FNR"); ax[0].legend(frameon=False, fontsize=7)
    ax[1].set_xlabel("α"); ax[1].set_ylabel("% of pCR patients cleared")
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_f1_alpha.png", dpi=150); plt.close(fig)
    # precision of subgroup FNRs
    L += ["", "## 4. How precise can a subgroup FNR be?", "",
          "Clopper–Pearson 95% upper bound when exactly 10% of n residual cases are missed:", "",
          "| n residual cases | 10 | 20 | 30 | 50 | 100 | 200 | 400 |", "|---|---|---|---|---|---|---|---|",
          "| upper bound | " + " | ".join(f"{clopper_pearson(int(round(0.1 * n)), n)[1]:.2f}" for n in (10, 20, 30, 50, 100, 200, 400)) + " |"]
    need = {}
    for ub in (0.20, 0.15):
        n = 10
        while clopper_pearson(int(round(0.1 * n)), n)[1] > ub:
            n += 1
        need[ub] = n
    L += ["", f"To show FNR ≤ 0.20 needs ≈ {need[0.20]} residual cases in a subgroup; ≤ 0.15 needs ≈ {need[0.15]}.", "",
          "Residual cases per subtype:", "", "| Subtype | I-SPY 2 cal | I-SPY 2 test | I-SPY 1 | NACT-Pilot |", "|---|---|---|---|---|"]
    for s in SUBS:
        L.append(f"| {s} | {int(((cal['fused'].subtype == s) & (cal['fused'].y == 1)).sum())} | "
                 + " | ".join(str(int(((d.subtype == s) & (d.y == 1)).sum())) for d in C.values()) + " |")
    L += ["", "So every per-subtype FNR in this project is descriptive: no subgroup reaches the size needed for a 0.15 bound, and the HER2+ "
          "subgroups are an order of magnitude short.", "", "![calibration](fig_f1_calibration.png)", "![alpha](fig_f1_alpha.png)"]
    (ROOT / "reports/f1_stats_pack.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
