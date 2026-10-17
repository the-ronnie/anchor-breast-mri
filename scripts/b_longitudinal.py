"""B1-B4: analyses of the four-visit (T0 -> T1 -> T2 -> T3) features from anchor.longitudinal.

Inputs: data/derived/long/features/*.json (Ada run), data/derived/features_table.csv (frozen T0/T3 features incl.
nnU-Net at T0/T3), the frozen split, preds/ANCHOR_fused.csv (frozen T3 rule), reports/tier4_failures.csv.

B3  segmentation-shift curve: MAMA-MIA nnU-Net non-empty rate in pCR patients and Dice vs UCSF FTV per visit
B1  trajectories: FTV per visit by response and subtype; AUROC of early change (dFTV1, dFTV2) and of bed residue
    per visit; trajectory phenotypes (k-means on relative FTV + persistence) with pCR rate per phenotype
B2  shrinkage pattern: AUROC of pattern / change features (train + cal); pattern of ANCHOR-cleared residual vs
    cleared pCR patients (cal + test)
B4  staged certification: a T2 model (T0-T2 features + subtype, logistic, fit on train) clears patients at 12 weeks
    if s2 < lambda2 (CRC at alpha2 on cal); everyone else waits for the frozen T3 rule at alpha3 (CRC on cal).
    Union bound: total FNR <= alpha2 + alpha3. Also: does adding trajectory features to ANCHOR-tab-core raise the
    certified yield at T3?
Outputs: reports/b_longitudinal.md, reports/fig_b3_segshift.png, reports/fig_b1_trajectories.png
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import bootstrap_ci, clopper_pearson  # noqa: E402

V = ("T0", "T1", "T2", "T3")
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
ALPHA = 0.10
FROZEN_CORE = ["log_T0_ftv", "log_T3_ftv", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity", "pch_ftv_ml",
               "pch_ftv_ld_mm", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95",
               "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed"]


def load():
    rows = [json.loads(p.read_text()) for p in sorted((ROOT / "data/derived/long/features").glob("*.json"))]
    L = pd.DataFrame(rows).rename(columns={"pid": "patient_id"})
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    F = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"})
    keep = ["patient_id"] + [c for c in F.columns if c.startswith(("nn_T0", "nn_T3")) or c in
                              ("bed_resid_ftv_ml", "reg_qc_voi_dice")]
    d = sp.merge(L, on="patient_id").merge(F[keep], on="patient_id", how="left")
    Fz = F.assign(log_T0_ftv=np.log1p(F.T0_ftv_ml), log_T3_ftv=np.log1p(F.T3_ftv_ml))[["patient_id"] + FROZEN_CORE]
    d = d.merge(Fz.rename(columns={c: f"fz_{c}" for c in FROZEN_CORE}), on="patient_id", how="left")
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv")[["patient_id", "score"]].rename(columns={"score": "fused"})
    d = d.merge(fz, on="patient_id", how="left")
    for tp in V:
        if f"{tp}_ftv_ml" in d:
            d[f"log_{tp}_ftv"] = np.log1p(d[f"{tp}_ftv_ml"])
    for k in ("T1", "T2", "T3"):
        if f"{k}_ftv_ml" in d:
            d[f"rel_{k}"] = np.log1p(d[f"{k}_ftv_ml"]) - np.log1p(d["T0_ftv_ml"])
    return d


def auc(y, x):
    m = np.isfinite(x)
    if m.sum() < 10 or len(np.unique(y[m])) < 2:
        return np.nan
    a = roc_auc_score(y[m], x[m])
    return max(a, 1 - a)


# ------------------------------------------------------------------ B3
def b3(d, L):
    L += ["## B3: segmentation shift across visits (MAMA-MIA nnU-Net, held-out folds)", "",
          "Share of patients with a non-empty nnU-Net prediction (> 0.1 mL) and median Dice vs the UCSF FTV, per visit.", "",
          "| Visit | pCR: n | pCR: non-empty | residual: non-empty | median Dice vs FTV (all) | median predicted mL in pCR |",
          "|---|---|---|---|---|---|"]
    curve = {}
    for tp in V:
        ml, dc = f"nn_{tp}_ml", f"nn_{tp}_dice_vs_ftv"
        if ml not in d:
            continue
        x = d[d[ml].notna()]
        p, r = x[x.pcr == 1], x[x.pcr == 0]
        ne_p, ne_r = (p[ml] > 0.1).mean(), (r[ml] > 0.1).mean()
        curve[tp] = {"all": (ne_p, ne_r)} | {s: ((p[p.subtype == s][ml] > 0.1).mean(),) for s in SUBS}
        L.append(f"| {tp} | {len(p)} | {100 * ne_p:.0f}% | {100 * ne_r:.0f}% | {x[dc].median():.3f} | {p[ml].median():.2f} |")
    L.append("")
    return curve


# ------------------------------------------------------------------ B1
def b1(d, L):
    y = d.y.values
    L += ["## B1: tumour trajectories", "", "Median FTV (mL) per visit by response.", "",
          "| Group | n | " + " | ".join(V) + " |", "|---|---|" + "---|" * len(V)]
    for g, m in (("pCR", d.pcr == 1), ("residual", d.pcr == 0)):
        L.append(f"| {g} | {m.sum()} | " + " | ".join(f"{d.loc[m, f'{tp}_ftv_ml'].median():.2f}" for tp in V) + " |")
    feats = [("T0 FTV", "log_T0_ftv"), ("ΔFTV T0→T1 (%)", "pch1_ftv_ml"), ("ΔFTV T0→T2 (%)", "pch2_ftv_ml"),
             ("ΔFTV T0→T3 (%)", "pch3_ftv_ml"), ("FTV at T2", "log_T2_ftv"), ("FTV at T3", "log_T3_ftv"),
             ("bed residue T1 (mL)", "bed1_resid_ftv_ml"), ("bed residue T2 (mL)", "bed2_resid_ftv_ml"),
             ("bed residue T3, chained (mL)", "bed3_resid_ftv_ml"), ("bed residue T3, direct (mL)", "bed3d_resid_ftv_ml"),
             ("persistence T1→T2", "chg12_persist"), ("persistence T2→T3", "chg23_persist")]
    L += ["", "Single-feature AUROC for residual disease (direction-free; all patients with the feature).", "",
          "| Feature | n | AUROC |", "|---|---|---|"]
    for name, c in feats:
        if c in d:
            L.append(f"| {name} | {int(d[c].notna().sum())} | {auc(y, d[c].values.astype(float)):.3f} |")
    # phenotypes: k-means on relative FTV at T1/T2/T3 + persistence (patients with all four visits)
    cols = [c for c in ("rel_T1", "rel_T2", "rel_T3", "chg12_persist", "chg23_persist") if c in d]
    x = d.dropna(subset=cols)
    if len(x) >= 40:
        Z = StandardScaler().fit_transform(x[cols].fillna(0))
        km = KMeans(4, n_init=20, random_state=0).fit(Z)
        x = x.assign(phen=km.labels_)
        order = x.groupby("phen").rel_T3.mean().sort_values().index  # 0 = steepest shrinkage
        x["phen"] = x.phen.map({p: i for i, p in enumerate(order)})
        L += ["", f"Trajectory phenotypes (k-means, k = 4, on {', '.join(cols)}; {len(x)} patients with all four visits).", "",
              "| Phenotype | n | median rel. FTV T1 / T2 / T3 (log ratio vs T0) | pCR rate | " + " | ".join(SUBS) + " |",
              "|---|---|---|---|" + "---|" * len(SUBS)]
        for p_, g in x.groupby("phen"):
            sub = " | ".join(f"{100 * (g.subtype == s).mean():.0f}%" for s in SUBS)
            L.append(f"| {p_} | {len(g)} | {g.rel_T1.median():.2f} / {g.rel_T2.median():.2f} / {g.rel_T3.median():.2f} | "
                     f"{100 * g.pcr.mean():.0f}% | {sub} |")
        fail = pd.read_csv(ROOT / "reports/tier4_failures.csv")
        fids = set(fail[fail.cohort == "ispy2_test"].patient_id.astype(int))
        ff = x[x.patient_id.isin(fids)]
        L.append(f"\nANCHOR's wrongly cleared I-SPY 2 test patients with all four visits: {len(ff)} → phenotypes "
                 f"{ff.phen.value_counts().sort_index().to_dict()}.")
    L.append("")


# ------------------------------------------------------------------ B2
def b2(d, L):
    tc = d[d.split.isin(["train", "cal"])]
    y = tc.y.values
    feats = [c for c in d.columns if c.startswith(("pat", "chg")) and d[c].dtype != object]
    L += ["## B2: shrinkage pattern and spatial change", "", "Single-feature AUROC for residual disease (train + cal; features with ≥ 200 patients), top 12.", "",
          "| Feature | n | AUROC |", "|---|---|---|"]
    feats = [c for c in feats if tc[c].notna().sum() >= 200]  # chg13_* exists only for the few patients without T2
    res = sorted(((auc(y, tc[c].values.astype(float)), c) for c in feats), key=lambda t: -np.nan_to_num(t[0]))
    for a, c in res[:12]:
        L.append(f"| {c} | {int(tc[c].notna().sum())} | {a:.3f} |")
    cal = d[d.split == "cal"]
    lam = crc_threshold(cal.fused[cal.y == 1].values, ALPHA) if cal.fused.notna().sum() > 20 else np.nan
    ct = d[d.split.isin(["cal", "test"]) & (d.fused < lam)]
    if len(ct):
        L += ["", f"ANCHOR-cleared patients in cal + test (λ = {lam:.3f}): {len(ct)} ({int(ct.y.sum())} residual). "
              "Median pattern features, cleared residual vs cleared pCR:", "",
              "| Feature | cleared residual | cleared pCR |", "|---|---|---|"]
        for c in ("pat3_radial_mean", "pat3_inside_r0", "pat3_hull_ratio", "pat3_disp", "chg23_new_frac", "chg23_persist",
                  "T3_ftv_ncomp", "bed3d_resid_ftv_ml"):
            if c in ct:
                L.append(f"| {c} | {ct[ct.y == 1][c].median():.3f} | {ct[ct.y == 0][c].median():.3f} |")
    L.append("")


# ------------------------------------------------------------------ B4
def fit_lr(tr, cols):
    X = tr[cols].astype(float).replace([np.inf, -np.inf], np.nan)
    med = X.median()
    X = X.fillna(med).join(pd.get_dummies(tr.subtype, prefix="s", drop_first=True).astype(float))
    m = make_pipeline(StandardScaler(), LogisticRegressionCV(Cs=10, cv=4, scoring="neg_log_loss", max_iter=5000)).fit(X.values, tr.y.values)
    ref = list(X.columns)

    def score(df):
        Z = df[cols].astype(float).replace([np.inf, -np.inf], np.nan).fillna(med)
        Z = Z.join(pd.get_dummies(df.subtype, prefix="s", drop_first=True).astype(float)).reindex(columns=ref, fill_value=0.0)
        return m.predict_proba(Z.values)[:, 1]
    return score


def staged(cal, test, a2, a3, rng, n=200):
    """cal/test frames with s2 (NaN = no T2) and fused. Returns half-split and test metrics of the staged rule."""
    def rule(c, t):
        c2 = c[c.s2.notna()]
        l2 = crc_threshold(c2.s2[c2.y == 1].values, a2) if a2 > 0 else -1
        l3 = crc_threshold(c.fused[c.y == 1].values, a3)
        at2 = (t.s2 < l2).fillna(False).values
        at3 = ~at2 & (t.fused < l3).values
        y = t.y.values
        return {"fnr": ((at2 | at3) & (y == 1)).sum() / (y == 1).sum(), "yield": ((at2 | at3) & (y == 0)).sum() / (y == 0).sum(),
                "yield_t2": (at2 & (y == 0)).sum() / (y == 0).sum(), "fn": int(((at2 | at3) & (y == 1)).sum()), "npos": int((y == 1).sum())}
    hs = []
    for _ in range(n):
        idx = rng.permutation(len(cal)); h = len(cal) // 2
        hs.append(rule(cal.iloc[idx[:h]], cal.iloc[idx[h:]]))
    return pd.DataFrame(hs).mean().to_dict(), rule(cal, test)


def joint(cal, test, deltas, rng, alpha=ALPHA, n=200):
    """Valid staged rule without a union bound: one parameter lam, clear if s2 < lam - delta or fused < lam.
    The miss indicator is monotone in lam, so CRC on the combined loss controls the total FNR at alpha."""
    def fit(c, delta):
        s = np.minimum(c.s2.fillna(np.inf).values + delta, c.fused.values)  # cleared iff s < lam
        return crc_threshold(s[c.y.values == 1], alpha)
    def apply(t, lam, delta):
        at2 = (t.s2.fillna(np.inf).values < lam - delta)
        at3 = ~at2 & (t.fused.values < lam)
        y = t.y.values
        return {"fnr": ((at2 | at3) & (y == 1)).sum() / (y == 1).sum(), "yield": ((at2 | at3) & (y == 0)).sum() / (y == 0).sum(),
                "yield_t2": (at2 & (y == 0)).sum() / (y == 0).sum(), "fn": int(((at2 | at3) & (y == 1)).sum()), "npos": int((y == 1).sum())}
    rows = []
    for delta in deltas:
        hs = []
        for _ in range(n):
            idx = rng.permutation(len(cal)); h = len(cal) // 2
            a_, b_ = cal.iloc[idx[:h]], cal.iloc[idx[h:]]
            hs.append(apply(b_, fit(a_, delta), delta))
        rows.append((delta, pd.DataFrame(hs).mean().to_dict(), apply(test, fit(cal, delta), delta)))
    return rows


def b4(d, L):
    tr, cal, te = (d[d.split == s] for s in ("train", "cal", "test"))
    t2cols = [c for c in ("log_T0_ftv", "log_T1_ftv", "log_T2_ftv", "pch1_ftv_ml", "pch2_ftv_ml", "T2_ftv_ld_mm",
                          "bed2_resid_ftv_ml", "bed2_resid_frac_of_T0_ftv", "bed2_pe_mean", "bed2_ser_mean",
                          "chg12_persist", "pat2_radial_mean") if c in d]
    if tr.y.nunique() < 2 or len(tr) < 50:
        L += ["## B4: staged certification", "", f"(skipped: only {len(tr)} training patients so far)", ""]
        return
    has2 = tr.dropna(subset=["T2_ftv_ml"])
    s2 = fit_lr(has2, t2cols)
    d = d.assign(s2=np.where(d.T2_ftv_ml.notna(), s2(d), np.nan))
    cal, te = d[d.split == "cal"], d[d.split == "test"]
    L += ["## B4: staged certification (certify at T2, otherwise wait for T3)", "",
          f"T2 model: logistic on {', '.join(t2cols)} + subtype (train patients with T2). "
          f"T2-model AUROC: cal {auc(cal.y.values, cal.s2.values):.3f}, test {auc(te.y.values, te.s2.values):.3f}. "
          "Total FNR ≤ α₂ + α₃ by the union bound.", "",
          "| α₂ (T2) | α₃ (T3) | Cal halves: mean FNR | Cal halves: % pCR cleared (at T2) | Test: FNR (95% CI) | Test: % pCR cleared (at T2) |",
          "|---|---|---|---|---|---|"]
    rng = np.random.default_rng(0)
    for a2, a3 in ((0.0, 0.10), (0.02, 0.08), (0.03, 0.07), (0.05, 0.05)):
        h, t = staged(cal, te, a2, a3, rng)
        lo, hi = clopper_pearson(t["fn"], t["npos"])
        L.append(f"| {a2:.2f} | {a3:.2f} | {h['fnr']:.3f} | {100 * h['yield']:.0f}% ({100 * h['yield_t2']:.0f}%) | "
                 f"{t['fnr']:.3f} ({lo:.2f}–{hi:.2f}) | {100 * t['yield']:.0f}% ({100 * t['yield_t2']:.0f}%) |")
    L += ["", "Joint staged rule (one parameter λ; clear at T2 if s₂ < λ − δ, otherwise at T3 if fused < λ; CRC on the "
          "combined miss indicator controls the total FNR at α = 0.10 without a union bound). δ = ∞ is the T3-only rule.", "",
          "| δ | Cal halves: mean FNR | Cal halves: % pCR cleared (at T2) | Test: FNR (95% CI) | Test: % pCR cleared (at T2) |",
          "|---|---|---|---|---|"]
    for delta, h, t in joint(cal, te, (np.inf, 0.3, 0.2, 0.1, 0.0), np.random.default_rng(1)):
        lo, hi = clopper_pearson(t["fn"], t["npos"])
        L.append(f"| {delta} | {h['fnr']:.3f} | {100 * h['yield']:.0f}% ({100 * h['yield_t2']:.0f}%) | "
                 f"{t['fnr']:.3f} ({lo:.2f}–{hi:.2f}) | {100 * t['yield']:.0f}% ({100 * t['yield_t2']:.0f}%) |")
    # trajectory-augmented T3 tabular model
    core = [f"fz_{c}" for c in FROZEN_CORE]  # the frozen ANCHOR-tab-core inputs, values from the frozen pipeline
    traj = [c for c in ("pch1_ftv_ml", "pch2_ftv_ml", "bed2_resid_ftv_ml", "chg12_persist", "chg23_persist", "chg23_new_frac",
                        "pat3_radial_mean") if c in d]
    core = [c for c in core if c in d]
    assert len(core) == len(FROZEN_CORE), "frozen core features missing"
    L += ["", "T3 tabular model with vs without trajectory features (logistic, fit on train; CRC α = 0.10 on cal).", "",
          "| Inputs | Cal AUROC | Cal halves: mean FNR | Cal halves: % pCR cleared | Test AUROC | Test FNR | Test % pCR cleared |",
          "|---|---|---|---|---|---|---|"]
    for name, cols in (("frozen ANCHOR-tab-core inputs (T0 + T3)", core), ("same + T1 / T2 trajectory", core + traj)):
        f = fit_lr(tr, cols)
        dd = d.assign(fused=f(d))  # reuse the staged() evaluator with alpha2 = 0
        cal, te = dd[dd.split == "cal"], dd[dd.split == "test"]
        h, t = staged(cal.assign(s2=np.nan), te.assign(s2=np.nan), 0.0, ALPHA, np.random.default_rng(0))
        L.append(f"| {name} | {auc(cal.y.values, cal.fused.values):.3f} | {h['fnr']:.3f} | {100 * h['yield']:.0f}% | "
                 f"{auc(te.y.values, te.fused.values):.3f} | {t['fnr']:.3f} | {100 * t['yield']:.0f}% |")
    L.append("")


def plot(d, curve):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if curve:
        fig, ax = plt.subplots(figsize=(5, 3.6))
        tps = list(curve)
        ax.plot(tps, [100 * curve[t]["all"][0] for t in tps], "o-", lw=2, color="k", label="pCR, all")
        for s in SUBS:
            ax.plot(tps, [100 * curve[t][s][0] for t in tps], ".--", label=f"pCR, {s}")
        ax.plot(tps, [100 * curve[t]["all"][1] for t in tps], "s-", color="#e76f51", label="residual, all")
        ax.set_ylabel("% with nnU-Net 'tumour' > 0.1 mL"); ax.set_ylim(0, 105); ax.legend(fontsize=6)
        ax.set_title("B3: pre-treatment segmenter across NAC", fontsize=9)
        fig.tight_layout(); fig.savefig(ROOT / "reports/fig_b3_segshift.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(1, 4, figsize=(13, 3.4), sharey=True)
    for a, s in zip(ax, SUBS):
        for g, c in ((1, "#2a9d8f"), (0, "#e76f51")):
            x = d[(d.subtype == s) & (d.pcr == g)]
            if len(x):
                med = [x[f"{tp}_ftv_ml"].median() for tp in V]
                q1 = [x[f"{tp}_ftv_ml"].quantile(0.25) for tp in V]; q3 = [x[f"{tp}_ftv_ml"].quantile(0.75) for tp in V]
                a.plot(V, med, "o-", color=c, label="pCR" if g else "residual"); a.fill_between(V, q1, q3, color=c, alpha=0.15)
        a.set_yscale("symlog", linthresh=0.1); a.set_title(s, fontsize=9)
    ax[0].set_ylabel("FTV (mL), median and IQR"); ax[0].legend(fontsize=7)
    fig.suptitle("B1: functional tumour volume across the four visits", fontsize=10)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_b1_trajectories.png", dpi=130); plt.close(fig)


def main():
    d = load()
    L = ["# B1–B4: four-visit analyses", "", f"Patients with four-visit features: {len(d)} "
         f"(T1 {int(d.T1_ftv_ml.notna().sum()) if 'T1_ftv_ml' in d else 0}, T2 {int(d.T2_ftv_ml.notna().sum()) if 'T2_ftv_ml' in d else 0}; "
         f"train {int((d.split == 'train').sum())} / cal {int((d.split == 'cal').sum())} / test {int((d.split == 'test').sum())}).", ""]
    curve = b3(d, L)
    b1(d, L)
    b2(d, L)
    b4(d, L)
    plot(d, curve)
    (ROOT / "reports/b_longitudinal.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
