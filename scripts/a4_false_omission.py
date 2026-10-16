"""A4: certify the false-omission rate (share of cleared patients who still have residual disease, 1 - NPV).

The FNR guarantee (Tiers 2-4) bounds the share of residual-disease patients who get cleared. A surgeon needs the
other number: among cleared patients, how many still have cancer. That rate depends on prevalence, so it needs a
different procedure: conformal selection (Jin & Candes 2023). For each new patient j a conformal p-value for the
null "residual disease" is computed from the calibration set,
    p_j = (1 + #{i in cal : y_i = 1, s_i <= s_j}) / (n_cal + 1)      (clipped score: pCR cal patients never count)
and Benjamini-Hochberg at level q over the batch of new patients selects (clears) patients while keeping
E[false omissions / cleared] <= q. Batch mode: the decision is made for a group of patients together.

Evaluations:
  ispy2   I-SPY 2 cal + test pooled (348 patients), 200 random 50/50 re-splits: calibrate on one half, select on the other
  ispy1   I-SPY 2 cal -> I-SPY 1 (112), plus the same with I-SPY 1 split 50/50 (local cal) for comparison
Compared with the FNR rule (CRC at alpha = 0.10) on the same splits.
Outputs: reports/a4_false_omission.md, reports/a4_false_omission.csv, reports/fig_a4_false_omission.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402

MODELS = {"ANCHOR_fused": "ANCHOR (fused)", "ANCHOR_tab_core": "ANCHOR-tab-core",
          "B2_multifeature_subtype": "B2 published-style", "B0_clinical": "B0 clinical"}
QS = (0.05, 0.10, 0.15, 0.20, 0.30)
N_SPLITS = 200
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]


def conformal_select(s_cal, y_cal, s_new, q):
    """Conformal selection of 'no residual disease' at FDR (false-omission) level q. Returns a boolean mask."""
    pos = np.sort(np.asarray(s_cal)[np.asarray(y_cal) == 1])
    p = (1 + np.searchsorted(pos, s_new, side="right")) / (len(s_cal) + 1)
    m = len(p)
    o = np.argsort(p)
    ok = np.where(p[o] <= q * np.arange(1, m + 1) / m)[0]
    sel = np.zeros(m, bool)
    if len(ok):
        sel[o[: ok.max() + 1]] = True
    return sel


def metrics(cleared, y, g):
    out = {"cleared": int(cleared.sum()), "frac_cleared": cleared.mean(),
           "for": (cleared & (y == 1)).sum() / cleared.sum() if cleared.any() else np.nan,
           "fnr": (cleared & (y == 1)).sum() / max((y == 1).sum(), 1),
           "yield_pcr": (cleared & (y == 0)).sum() / max((y == 0).sum(), 1)}
    for sub in SUBS:
        c = cleared & (g == sub)
        out[f"for_{sub}"] = (c & (y == 1)).sum() / c.sum() if c.any() else np.nan
        out[f"n_cleared_{sub}"] = int(c.sum())
    return out


def rules(s_cal, y_cal, s_new):
    r = {f"select_q{q:.2f}": conformal_select(s_cal, y_cal, s_new, q) for q in QS}
    r["fnr_crc_a0.10"] = s_new < crc_threshold(np.asarray(s_cal)[np.asarray(y_cal) == 1], 0.10)
    return r


def main():
    rng = np.random.default_rng(2026)
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")
    rows = []
    for mod in MODELS:
        d = pd.read_csv(ROOT / f"preds/{mod}.csv")
        pool = d[d.split.isin(["cal", "test"])].reset_index(drop=True)
        s, y, g = pool.score.values, pool.y.values.astype(int), pool.subtype.values
        for k in range(N_SPLITS):  # I-SPY 2 cal + test re-splits
            idx = rng.permutation(len(pool)); h = len(pool) // 2
            a, b = idx[:h], idx[h:]
            for name, cl in rules(s[a], y[a], s[b]).items():
                rows.append({"model": mod, "eval": "ispy2_resplit", "rule": name, "rep": k} | metrics(cl, y[b], g[b]))
        if mod in ext:  # transfer: I-SPY 2 cal -> all of I-SPY 1
            cal = d[d.split == "cal"]
            e = ext.dropna(subset=[mod])
            for name, cl in rules(cal.score.values, cal.y.values, e[mod].values).items():
                rows.append({"model": mod, "eval": "ispy1_transfer", "rule": name, "rep": 0}
                            | metrics(cl, e.y.values.astype(int), e.subtype.values))
            se, ye, ge = e[mod].values, e.y.values.astype(int), e.subtype.values
            for k in range(N_SPLITS):  # local: calibrate on half of I-SPY 1, select on the other half
                idx = rng.permutation(len(e)); h = len(e) // 2
                a, b = idx[:h], idx[h:]
                for name, cl in rules(se[a], ye[a], se[b]).items():
                    rows.append({"model": mod, "eval": "ispy1_local", "rule": name, "rep": k} | metrics(cl, ye[b], ge[b]))
    res = pd.DataFrame(rows)
    res.to_csv(ROOT / "reports/a4_false_omission.csv", index=False)
    agg = res.groupby(["eval", "model", "rule"]).agg(
        mean_for=("for", lambda x: x.fillna(0).mean()), p_for_gt=("for", "size"), mean_cleared=("frac_cleared", "mean"),
        mean_yield_pcr=("yield_pcr", "mean"), mean_fnr=("fnr", "mean"), any_cleared=("cleared", lambda x: (x > 0).mean())).reset_index()
    # P(realised FOR > q) for the selection rules (FOR of an empty selection = 0)
    agg["p_for_gt"] = [np.nan if not r.startswith("select") else
                       (res[(res["eval"] == e) & (res.model == m) & (res.rule == r)]["for"].fillna(0) > float(r[-4:]) + 1e-12).mean()
                       for e, m, r in zip(agg["eval"], agg.model, agg.rule)]
    nice = {f"select_q{q:.2f}": f"conformal selection, q = {q:.2f}" for q in QS} | {"fnr_crc_a0.10": "FNR rule (CRC, α = 0.10)"}
    titles = {"ispy2_resplit": f"I-SPY 2 cal + test, {N_SPLITS} random 50/50 re-splits",
              "ispy1_transfer": "I-SPY 2 cal → I-SPY 1 (n = 112), one shot",
              "ispy1_local": f"I-SPY 1 local, {N_SPLITS} random 50/50 splits"}
    L = ["# A4: certifying the false-omission rate (share of cleared patients with residual disease)", "",
         "Conformal selection (Jin & Candès 2023): conformal p-values for 'residual disease' + Benjamini–Hochberg over "
         "the batch of new patients; guarantees E[false omissions / cleared] ≤ q when calibration and new patients are "
         "exchangeable. Realised false-omission rate (FOR) = 1 − NPV; an empty selection counts as FOR 0.", ""]
    for ev, t in titles.items():
        L += [f"## {t}", "", "| Model | Rule | Mean FOR | P(FOR > q) | % of all cleared | % of pCR cleared | Mean FNR | Runs clearing anyone |",
              "|---|---|---|---|---|---|---|---|"]
        for mod, label in MODELS.items():
            for rule, rn in nice.items():
                r = agg[(agg["eval"] == ev) & (agg.model == mod) & (agg.rule == rule)]
                if not len(r):
                    continue
                r = r.iloc[0]
                pf = "–" if np.isnan(r.p_for_gt) else f"{r.p_for_gt:.2f}"
                L.append(f"| {label} | {rn} | {r.mean_for:.3f} | {pf} | {100 * r.mean_cleared:.0f}% | "
                         f"{100 * r.mean_yield_pcr:.0f}% | {r.mean_fnr:.3f} | {100 * r.any_cleared:.0f}% |")
        L.append("")
    # per subtype, I-SPY 2 re-splits, ANCHOR fused, q = 0.15 vs FNR rule
    sub = res[(res["eval"] == "ispy2_resplit") & (res.model == "ANCHOR_fused") & res.rule.isin(["select_q0.15", "fnr_crc_a0.10"])]
    L += ["## Per subtype (ANCHOR fused, I-SPY 2 re-splits)", "",
          "Mean realised FOR among cleared patients of each subtype, and mean number cleared per half-split (174 patients).", "",
          "| Subtype | FOR, selection q = 0.15 | cleared | FOR, FNR rule α = 0.10 | cleared |", "|---|---|---|---|---|"]
    for s_ in SUBS:
        a_ = sub[sub.rule == "select_q0.15"]; b_ = sub[sub.rule == "fnr_crc_a0.10"]
        L.append(f"| {s_} | {a_[f'for_{s_}'].mean():.3f} | {a_[f'n_cleared_{s_}'].mean():.1f} | "
                 f"{b_[f'for_{s_}'].mean():.3f} | {b_[f'n_cleared_{s_}'].mean():.1f} |")
    (ROOT / "reports/a4_false_omission.md").write_text("\n".join(L) + "\n")
    plot(agg)
    print("\n".join(L))


def plot(agg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(13, 4))
    for i, ev in enumerate(("ispy2_resplit", "ispy1_transfer", "ispy1_local")):
        for mod, label in MODELS.items():
            r = agg[(agg["eval"] == ev) & (agg.model == mod) & agg.rule.str.startswith("select")]
            if not len(r):
                continue
            q = r.rule.str[-4:].astype(float)
            ax[i].plot(q, r.mean_for, "o-", label=f"{label}: FOR")
            ax[i].plot(q, r.mean_yield_pcr, "s--", alpha=0.6, label=f"{label}: % pCR cleared")
        ax[i].plot([0, 0.3], [0, 0.3], "k:", lw=0.8)
        ax[i].set_xlabel("target false-omission rate q"); ax[i].set_title(ev, fontsize=9)
    ax[0].set_ylabel("rate"); ax[0].legend(fontsize=6)
    fig.suptitle("A4: conformal selection — realised false-omission rate and yield", fontsize=10)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_a4_false_omission.png", dpi=120); plt.close(fig)


if __name__ == "__main__":
    main()
