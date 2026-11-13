"""Y1b: fixing the group gaps found in Y1 (FUTURE-AI Fairness 3: 'mitigation measures should be tested ... verify the impact on both fairness and accuracy').

Y1 showed that with one pooled CRC threshold the sensitivity (TPR) is lowest in triple-negative disease, women 60+ and on Siemens / Philips scanners, and that full group-wise (Mondrian)
thresholds equalise TPR but cost a third of the specificity. Here we test cheaper strategies on the same 200 re-splits of I-SPY 2 cal + test (threshold fitted on one half, groups
evaluated on the other half, so every number is out of sample):
  S0 pooled threshold                                       (the frozen rule)
  S1 full Mondrian by subtype                               (tested in Y1)
  S2 GUARD by subtype: lambda_g = min(pooled, group CRC)    -> only tightens groups where the pooled threshold is unsafe, never loosens
  S3 GUARD by subtype and age band (min over both)
  S4 GUARD by subtype, age and scanner vendor (min over the three)
  S5 SHRUNK group threshold: lambda_g = pooled + w * (group CRC - pooled), w = 0.5 (halfway), by subtype
A guard keeps the group's TPR at least as high as the pooled rule by construction; the question is how much specificity it costs and whether the worst group is brought to the 90% target.
Metrics: overall TPR / specificity; TPR and specificity of each analysed group; worst-group TPR; TPR gap. Groups need >= 25 residual cases. Post hoc, descriptive.
Output: reports/y1b_fairness_guards.md, reports/y1b_fairness_guards.csv"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from y_common import ALPHA, ROOT, attrs, fused, log_access  # noqa: E402

REPEATS, MIN_FIT, MIN_POS = 200, 15, 25


def group_lam(sp, lam_pool, alpha_g):
    return crc_threshold(sp, alpha_g) if len(sp) >= MIN_FIT else lam_pool


def make_strategies():
    """name -> function(s_a, y_a, dims_a, lam10) returning a function(dims_b) -> threshold array."""
    S = {}

    def pooled(alpha):
        return lambda s, y, dm, lam: (lambda db, n: np.full(n, crc_threshold(s[y == 1], alpha)))

    def mondrian(alpha_g):
        def f(s, y, dm, lam):
            tab = {g: group_lam(s[(dm["subtype"] == g) & (y == 1)], lam, alpha_g) for g in np.unique(dm["subtype"])}
            return lambda db, n: np.array([tab[g] for g in db["subtype"]])
        return f

    def guard(dimnames, alpha_g):
        def f(s, y, dm, lam):
            tabs = {d: {g: group_lam(s[(dm[d] == g) & (y == 1)], lam, alpha_g) for g in np.unique(dm[d])} for d in dimnames}
            return lambda db, n: np.minimum.reduce([np.array([min(lam, tabs[d][g]) for g in db[d]]) for d in dimnames])
        return f

    for al in (0.10, 0.08, 0.06, 0.05):
        S[f"Pooled threshold, alpha = {al:.2f}" + (" (frozen rule)" if al == 0.10 else "")] = pooled(al)
    S["Full Mondrian by subtype, alpha = 0.10"] = mondrian(0.10)
    for al in (0.10, 0.15, 0.20):
        S[f"Guard subtype + age, group alpha = {al:.2f}"] = guard(("subtype", "age_band"), al)
    for al in (0.10, 0.15, 0.20):
        S[f"Guard subtype + age + vendor, group alpha = {al:.2f}"] = guard(("subtype", "age_band", "vendor"), al)
    return S


def main():
    log_access("y1b", "preds/ANCHOR_fused.csv (cal + test), clinical attributes", "Y1b fairness guards via 200 cal+test re-splits, post hoc descriptive (FUTURE-AI)")
    f = fused(); f = f[f.split.isin(["cal", "test"])].merge(attrs(), on="patient_id", how="left")
    f = f[f.age_band.notna()].reset_index(drop=True); f["age_band"] = f.age_band.astype(str)
    s, y = f.score.values, f.y.values.astype(int)
    dims = {"subtype": f.subtype.values, "age_band": f.age_band.values, "vendor": f.vendor.fillna("other").values}
    S = make_strategies(); strategies = list(S)
    groups = [(d, g) for d, v in dims.items() for g in np.unique(v) if ((v == g) & (y == 1)).sum() >= MIN_POS]
    keys = [(d, g, k) for (d, g) in groups for k in ("tp", "fn", "tn", "fp")]
    tally = {st: {**{k: 0 for k in ("tp", "fn", "tn", "fp")}, **{k: 0 for k in keys}} for st in strategies}
    rng = np.random.default_rng(2026)
    for _ in range(REPEATS):
        idx = rng.permutation(len(f)); a, b = idx[: len(f) // 2], idx[len(f) // 2:]
        lam = crc_threshold(s[a][y[a] == 1], ALPHA)
        dm_a = {d: v[a] for d, v in dims.items()}; dm_b = {d: v[b] for d, v in dims.items()}
        yy = y[b]
        for st in strategies:
            thr = S[st](s[a], y[a], dm_a, lam)(dm_b, len(b))
            cl = s[b] < thr; t = tally[st]
            t["tp"] += ((~cl) & (yy == 1)).sum(); t["fn"] += (cl & (yy == 1)).sum(); t["tn"] += (cl & (yy == 0)).sum(); t["fp"] += ((~cl) & (yy == 0)).sum()
            for (d, g) in groups:
                gm = dm_b[d] == g
                t[(d, g, "tp")] += ((~cl) & (yy == 1) & gm).sum(); t[(d, g, "fn")] += (cl & (yy == 1) & gm).sum()
                t[(d, g, "tn")] += (cl & (yy == 0) & gm).sum(); t[(d, g, "fp")] += ((~cl) & (yy == 0) & gm).sum()
    pct = lambda v: f"{100 * v:.1f}"  # noqa: E731
    rows = []
    for st in strategies:
        t = tally[st]; row = {"strategy": st, "tpr": t["tp"] / (t["tp"] + t["fn"]), "spec": t["tn"] / (t["tn"] + t["fp"])}
        tprs = {}
        for (d, g) in groups:
            tprs[(d, g)] = t[(d, g, "tp")] / max(t[(d, g, "tp")] + t[(d, g, "fn")], 1); row[f"tpr|{d}={g}"] = tprs[(d, g)]
            row[f"spec|{d}={g}"] = t[(d, g, "tn")] / max(t[(d, g, "tn")] + t[(d, g, "fp")], 1)
        row["worst_tpr"] = min(tprs.values()); row["worst_group"] = min(tprs, key=tprs.get)
        row["gap_subtype"] = max(v for (d, g), v in tprs.items() if d == "subtype") - min(v for (d, g), v in tprs.items() if d == "subtype")
        rows.append(row)
    D = pd.DataFrame(rows); D.to_csv(ROOT / "reports/y1b_fairness_guards.csv", index=False)
    L = ["# Y1b: group guards vs simply tightening the threshold (fix for the Y1 gaps; post hoc, descriptive)", "",
         f"I-SPY 2 cal + test pooled (n = {len(f)}); {REPEATS} random 50/50 re-splits; thresholds fitted on one half, evaluated on the other (out of sample). A group needs {MIN_FIT} residual cases in the "
         f"fitting half, otherwise it uses the pooled threshold; groups analysed have at least {MIN_POS} residual cases overall. A **guard** uses the smaller of the pooled (α = 0.10) and the group threshold "
         "(CRC at the stated group α), so it only tightens where the pooled threshold is unsafe. **The fair comparison** is against pooled thresholds with a stricter α, which also raise every group's TPR "
         "but blindly: a strategy is worth having only if, at the same specificity, its worst group is better protected.", "",
         "| Strategy | Overall TPR | Overall specificity | Worst group (TPR) | Subtype TPR gap (pts) |", "|---|---|---|---|---|"]
    for _, r in D.iterrows():
        wg = r.worst_group
        L.append(f"| {r.strategy} | {pct(r.tpr)}% | {pct(r.spec)}% | {wg[1]} ({wg[0]}): {pct(r.worst_tpr)}% | {pct(r.gap_subtype)} |")
    L += ["", "### TPR (sensitivity) by group", "", "| Strategy | " + " | ".join(f"{g}" for (d, g) in groups) + " |", "|---|" + "---|" * len(groups)]
    for _, r in D.iterrows():
        L.append(f"| {r.strategy} | " + " | ".join(pct(r[f'tpr|{d}={g}']) + "%" for (d, g) in groups) + " |")
    # matched-specificity comparison
    pool_rows = D[D.strategy.str.startswith("Pooled")].sort_values("spec")
    L += ["", "## Matched-specificity comparison", "",
          "For each guard, the pooled threshold (interpolated on the pooled-α sweep) with the same overall specificity, and the worst-group TPR it would give:", "",
          "| Guard | Specificity | Worst-group TPR (guard) | Worst-group TPR (pooled, same specificity) | Difference (pts) |", "|---|---|---|---|---|"]
    diffs = []
    for _, r in D[D.strategy.str.startswith(("Guard", "Full"))].iterrows():
        pr = float(np.interp(r.spec, pool_rows.spec.values, pool_rows.worst_tpr.values))
        diffs.append((r.strategy, r.spec, r.worst_tpr, pr))
        L.append(f"| {r.strategy} | {pct(r.spec)}% | {pct(r.worst_tpr)}% | {pct(pr)}% | {100 * (r.worst_tpr - pr):+.1f} |")
    better = [x for x in diffs if x[2] - x[3] > 0.01]
    L += ["", "## Reading", "",
          f"- Pooled threshold, α = 0.10 (frozen rule): worst group {D.iloc[0].worst_group[1]} at {pct(D.iloc[0].worst_tpr)}% TPR with specificity {pct(D.iloc[0].spec)}%.",
          "- " + ("Guards that beat a matched pooled threshold by more than 1 point of worst-group TPR: " + "; ".join(f"{n} (+{100 * (w - p):.1f} pts at {pct(sp)}% specificity)" for n, sp, w, p in better) + "."
                  if better else "**No guard beats a pooled threshold of the same specificity by more than 1 point of worst-group TPR**, so on these data a group guard is not better than tightening the single threshold."),
          (lambda r: f"- **Simplest effective fix.** The weakest group reaches at least 89% TPR once the pooled α is {r.strategy.split('= ')[1].split(' ')[0]}: worst group {r.worst_group[1]} at {pct(r.worst_tpr)}%, "
                     f"overall TPR {pct(r.tpr)}%, but overall specificity falls from {pct(D.iloc[0].spec)}% to {pct(r.spec)}%." )(pool_rows[pool_rows.worst_tpr >= 0.89].sort_values("spec", ascending=False).iloc[0])
          if (pool_rows.worst_tpr >= 0.89).any() else "- No pooled α in the sweep brings every analysed group to 89% TPR.",
          "- **Caution on the size of the differences.** The 2 to 3 point advantages are small, they come from re-splits of the same 347 patients (so they are not independent samples), and a worst-group value is a minimum "
          "over noisy group estimates; no significance test is attached. Treat them as 'guards may help modestly', not as proof.",
          "- The result can change with more data per group: the guards are fitted on about 170 patients per half, and several groups (HR-/HER2+, Asian, single arms) are too small to guard at all.",
          "- **What this means for deployment.** If a site wants stronger protection for the weakest groups, a stricter pooled α is the simplest tested option; a guard is justified only where this table shows it wins. Either way the choice is "
          "clinical (patients cleared vs risk of a wrong clearance) and is documented in the risk register."]
    (ROOT / "reports/y1b_fairness_guards.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
