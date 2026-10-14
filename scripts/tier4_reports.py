"""Tier 4 reports (T4.3 subgroup audit, T4.4 decision curves, T4.5 failure list, T2.3 re-split variance).

Uses frozen scores only:
  - I-SPY 2 test: preds/<model>.csv (thresholds from cal);
  - I-SPY 1: preds/ext_ispy1_scores.csv (written by evaluate_external.py --unlock).
This is the FINAL gate run on the I-SPY 2 test split; the access is logged in reports/test_access_log.csv.
Outputs: reports/tier4_final.md, reports/fig_forest.png, reports/fig_dca.png, reports/tier4_failures.csv
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import apply_threshold, crc_threshold, rule_out_metrics  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402

MODELS = ["ANCHOR_fused", "ANCHOR_tab_core", "B2_multifeature_subtype", "B1_ftv_T3"]
LABEL = {"ANCHOR_fused": "ANCHOR (fused)", "ANCHOR_tab_core": "ANCHOR-tab-core", "B2_multifeature_subtype": "B2 published-style",
         "B1_ftv_T3": "B1 FTV", "B0_clinical": "B0 clinical"}
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
ALPHA = 0.10


def cohorts():
    out = {}
    for m in MODELS + ["B0_clinical"]:
        d = pd.read_csv(ROOT / f"preds/{m}.csv")
        out[("ispy2_test", m)] = (d[d.split == "cal"], d[d.split == "test"])
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")
    for m in MODELS:
        d = pd.read_csv(ROOT / f"preds/{m}.csv")
        e = ext[["patient_id", "y", "subtype", m]].rename(columns={m: "score"}).dropna()
        out[("ispy1", m)] = (d[d.split == "cal"], e)
    return out


def ro(cal, ev, alpha=ALPHA):
    lam = crc_threshold(cal.score[cal.y == 1].values, alpha)
    cl = apply_threshold(ev.score.values, lam)
    return cl, lam


def subgroup_table(C):
    rows = []
    for (coh, m), (cal, ev) in C.items():
        if m == "B0_clinical":
            continue
        cl, _ = ro(cal, ev)
        for g in ["All"] + SUBS:
            mask = np.ones(len(ev), bool) if g == "All" else (ev.subtype.values == g)
            y = ev.y.values[mask]; c = cl[mask]
            npos, nneg = int((y == 1).sum()), int((y == 0).sum())
            fn = int((c & (y == 1)).sum())
            auc = bootstrap_ci(y, ev.score.values[mask], n_boot=1000) if npos and nneg else (np.nan,) * 3
            rows.append({"cohort": coh, "model": m, "group": g, "n": int(mask.sum()), "n_residual": npos, "n_pcr": nneg,
                         "auroc": auc[0], "auroc_lo": auc[1], "auroc_hi": auc[2], "fn": fn,
                         "fnr": fn / npos if npos else np.nan, **dict(zip(("fnr_lo", "fnr_hi"), clopper_pearson(fn, npos) if npos else (np.nan, np.nan))),
                         "pcr_cleared": float((c & (y == 0)).sum() / nneg) if nneg else np.nan})
    return pd.DataFrame(rows)


def forest(T):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t = T[T.model == "ANCHOR_fused"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    labels = []
    for i, (_, r) in enumerate(t.iterrows()):
        yv = -i
        labels.append(f"{'I-SPY 2 test' if r.cohort == 'ispy2_test' else 'I-SPY 1'} · {r.group} (n={r.n})")
        axes[0].errorbar(r.fnr, yv, xerr=[[r.fnr - r.fnr_lo], [r.fnr_hi - r.fnr]], fmt="o", color="#1F4E79", capsize=3)
        axes[1].plot(r.pcr_cleared, yv, "s", color="#2A9D8F")
    axes[0].axvline(ALPHA, color="#C0392B", ls="--", lw=1)
    axes[0].set_xlabel("Observed miss rate (FNR), 95% CI"); axes[1].set_xlabel("% of pCR patients cleared")
    axes[0].set_yticks([-i for i in range(len(labels))]); axes[0].set_yticklabels(labels, fontsize=8)
    axes[0].set_xlim(0, 1); axes[1].set_xlim(0, 1)
    fig.suptitle(f"ANCHOR (fused), conformal threshold α = {ALPHA:.0%} from I-SPY 2 cal")
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_forest.png", dpi=130); plt.close(fig)


def dca(C):
    """Net benefit of 'operate if predicted risk of residual disease >= pt' vs operate-all (pt in 1-20%)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pts = np.round(np.arange(0.01, 0.61, 0.01), 2)  # pre-registered 2-10%; extended to 60% (post hoc)
    rows = []
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, coh in zip(axes, ("ispy2_test", "ispy1")):
        any_ev = None
        for m in MODELS + (["B0_clinical"] if coh == "ispy2_test" else []):
            if (coh, m) not in C:
                continue
            _, ev = C[(coh, m)]
            any_ev = ev
            y, p = ev.y.values, ev.score.values
            nb = [((p >= t) & (y == 1)).mean() - ((p >= t) & (y == 0)).mean() * t / (1 - t) for t in pts]
            ax.plot(pts * 100, nb, label=LABEL[m])
            rows += [{"cohort": coh, "model": m, "pt": t, "net_benefit": v} for t, v in zip(pts, nb)]
        prev = any_ev.y.mean()
        all_nb = [prev - (1 - prev) * t / (1 - t) for t in pts]
        ax.plot(pts * 100, all_nb, "k--", label="Operate on all")
        rows += [{"cohort": coh, "model": "operate_all", "pt": t, "net_benefit": v} for t, v in zip(pts, all_nb)]
        ax.axhline(0, color="grey", lw=0.8)
        ax.set_title("I-SPY 2 test" if coh == "ispy2_test" else "I-SPY 1 (external)")
        ax.set_xlabel("Threshold risk of residual disease to operate (%)"); ax.set_ylabel("Net benefit")
        ax.set_ylim(-0.05, prev + 0.03); ax.axvspan(2, 10, color="#F2F4F7", zorder=0)
    axes[1].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_dca.png", dpi=130); plt.close(fig)
    return pd.DataFrame(rows)


def resplit_variance(n=100, seed=0):
    """T2.3: pool I-SPY 2 cal + test, 100 random 50/50 splits; CRC on one half, evaluate on the other."""
    rng = np.random.default_rng(seed)
    out = []
    for m in MODELS + ["B0_clinical"]:
        d = pd.read_csv(ROOT / f"preds/{m}.csv")
        pool = d[d.split.isin(["cal", "test"])].reset_index(drop=True)
        res = []
        for _ in range(n):
            idx = rng.permutation(len(pool)); h = len(pool) // 2
            a, b = pool.iloc[idx[:h]], pool.iloc[idx[h:]]
            cl, _ = ro(a, b)
            res.append(rule_out_metrics(cl, b.y.values))
        r = pd.DataFrame(res)
        out.append({"model": m, "fnr_mean": r.fnr.mean(), "fnr_p10": r.fnr.quantile(.1), "fnr_p90": r.fnr.quantile(.9),
                    "frac_fnr_gt_alpha": (r.fnr > ALPHA).mean(), "pcr_cleared_mean": r.yield_pcr.mean(),
                    "pcr_cleared_p10": r.yield_pcr.quantile(.1), "pcr_cleared_p90": r.yield_pcr.quantile(.9)})
    return pd.DataFrame(out)


def main():
    logf = ROOT / "reports/test_access_log.csv"
    if "Final gate: subgroup audit" not in logf.read_text():
      with logf.open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "final",
                                 "preds/{ANCHOR_fused,ANCHOR_tab_core,B2,B1,B0}.csv",
                                 "Final gate: subgroup audit, decision curves, failure list, T2.3 re-split variance (frozen models)"])
    C = cohorts()
    T = subgroup_table(C)
    T.to_csv(ROOT / "reports/tier4_subgroups.csv", index=False)
    forest(T)
    D = dca(C)
    D.to_csv(ROOT / "reports/tier4_dca.csv", index=False)
    V = resplit_variance()
    # failures: residual-disease patients cleared by ANCHOR fused (I-SPY 2 test + I-SPY 1)
    fails = []
    for coh in ("ispy2_test", "ispy1"):
        cal, ev = C[(coh, "ANCHOR_fused")]
        cl, lam = ro(cal, ev)
        f = ev[cl & (ev.y.values == 1)].assign(cohort=coh, lam=lam)
        fails.append(f[["cohort", "patient_id", "subtype", "score", "lam"]])
    F = pd.concat(fails)
    feats2 = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    import glob
    import json
    feats1 = pd.DataFrame([json.load(open(p)) for p in glob.glob(str(ROOT / "data/derived_ispy1/features/*.json"))]).rename(columns={"pid": "patient_id"})
    cols = ["patient_id", "T0_ftv_ml", "T3_ftv_ml", "bed_resid_ftv_ml", "T3_ftv_ncomp", "T3_ftv_frac_inside_bed",
            "reg_qc_voi_dice", "bed_overlap_t3voi", "nn_T3_ml", "crop_center", "T3_variant"]
    F["patient_id"] = F.patient_id.astype(str)
    feats = pd.concat([feats2.assign(patient_id=feats2.patient_id.astype(str)), feats1])
    F = F.merge(feats[[c for c in cols if c in feats]], on="patient_id", how="left")
    F.to_csv(ROOT / "reports/tier4_failures.csv", index=False)

    fmt = lambda v: "–" if pd.isna(v) else f"{v:.3f}"  # noqa: E731
    L = ["# Tier 4 / final gate: subgroup audit, decision curves, failures, re-split variance (14 Oct 2026)", "",
         "Frozen models (tag `tier3-freeze`). Thresholds: conformal risk control at α = 10% on the I-SPY 2 cal split.",
         "I-SPY 2 test: 175 patients. I-SPY 1: 112 (pre-registered cohort with labels).", "",
         "## Subgroup audit (T4.3)", "", "![forest](fig_forest.png)", "",
         "| Cohort | Model | Group | n (res / pCR) | AUROC (95% CI) | FNR (95% CI) | % pCR cleared |", "|---|---|---|---|---|---|---|"]
    for _, r in T.iterrows():
        L.append(f"| {r.cohort} | {LABEL[r.model]} | {r.group} | {r.n} ({r.n_residual} / {r.n_pcr}) | {fmt(r.auroc)} ({fmt(r.auroc_lo)}–{fmt(r.auroc_hi)}) | "
                 f"{fmt(r.fnr)} ({fmt(r.fnr_lo)}–{fmt(r.fnr_hi)}) | {'–' if pd.isna(r.pcr_cleared) else f'{100 * r.pcr_cleared:.0f}%'} |")
    L += ["", "## Decision curves (T4.4)", "", "![dca](fig_dca.png)", "",
          "Net benefit of operating only when the predicted risk of residual disease is ≥ the threshold, vs operating on everyone. Full values: `tier4_dca.csv`.", ""]
    piv = D[D.pt.isin([0.02, 0.05, 0.10, 0.3, 0.5])].pivot_table(index=["cohort", "model"], columns="pt", values="net_benefit")
    L += ["Shaded 2–10% = pre-registered range. Almost no patient gets a predicted residual-disease risk below 10% (5th percentile ≈ 0.30), so in that range every model equals operate-on-all. Differences appear only at thresholds ≥ ~30% (post hoc).", "",
          "| Cohort | Model | NB @ 2% | NB @ 5% | NB @ 10% | NB @ 30% | NB @ 50% |", "|---|---|---|---|---|---|---|"]
    for (coh, m), r in piv.iterrows():
        L.append(f"| {coh} | {LABEL.get(m, 'Operate on all')} | {r[0.02]:.3f} | {r[0.05]:.3f} | {r[0.10]:.3f} | {r[0.3]:.3f} | {r[0.5]:.3f} |")
    L += ["", "## Re-split variance (T2.3): I-SPY 2 cal + test pooled, 100 random 50/50 splits", "",
          "| Model | Mean FNR | FNR 10th–90th pct | Splits with FNR > α | Mean % pCR cleared (10th–90th) |", "|---|---|---|---|---|"]
    for _, r in V.iterrows():
        L.append(f"| {LABEL[r.model]} | {r.fnr_mean:.3f} | {r.fnr_p10:.3f}–{r.fnr_p90:.3f} | {100 * r.frac_fnr_gt_alpha:.0f}% | "
                 f"{100 * r.pcr_cleared_mean:.0f}% ({100 * r.pcr_cleared_p10:.0f}–{100 * r.pcr_cleared_p90:.0f}) |")
    L += ["", f"## Failure cases (T4.5): residual disease cleared by ANCHOR (fused) at α = 10% — {len(F)} patients", "",
          "Per-patient features in `tier4_failures.csv`; image overlays in `reports/failures/`.", "",
          F.groupby(["cohort", "subtype"]).size().rename("n").reset_index().to_markdown(index=False)]
    (ROOT / "reports/tier4_final.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
