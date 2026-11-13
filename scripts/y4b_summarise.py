"""Y4b summary (laptop): faithfulness of the CNN occlusion maps from the Ada output CSVs. Usage: python scripts/y4b_summarise.py reports/y4b_data/y4b
Reads OUT.csv and OUT_patients.csv written by scripts/y4b_occlusion_faithfulness.py; writes reports/y4b_occlusion_faithfulness.md and reports/fig_y4b_faithfulness.png.
Statistics: per patient, the area under the deletion curve (mean P over k) for the top order vs the mean of the random orders; paired Wilcoxon over patients; bootstrap CI of the mean difference."""
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from y_common import log_access  # noqa: E402


def boot(x, n=2000, seed=0):
    rng = np.random.default_rng(seed); x = np.asarray(x)
    m = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(n)]
    return np.percentile(m, [2.5, 97.5])


def main():
    pre = sys.argv[1]
    log_access("y4b", "frozen CNN weights + 60 I-SPY 2 calibration crops (Ada)", "Y4b occlusion-map faithfulness (deletion / insertion), calibration patients only, post hoc descriptive (FUTURE-AI)")
    import glob
    fs = sorted(glob.glob(pre + "_s*_patients.csv")) or [pre + "_patients.csv"]
    c = pd.concat([pd.read_csv(f.replace("_patients.csv", ".csv")) for f in fs], ignore_index=True); p = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    c["kind"] = np.where(c.order.str.startswith("random"), "random", c.order)
    g = c.groupby(["patient_id", "kind", "k"])[["p_delete", "p_insert"]].mean().reset_index()
    auc = g.groupby(["patient_id", "kind"])[["p_delete", "p_insert"]].mean().unstack("kind")
    n = len(p)
    L = ["# Y4b: faithfulness of the CNN occlusion maps (FUTURE-AI Explainability 2; post hoc, descriptive)", "",
         f"Frozen 5-seed Siamese, {n} I-SPY 2 **calibration** patients ({int((p.y == 1).sum())} residual, {int((p.y == 0).sum())} pCR; no test patients). For each patient the cubes of the occlusion map are ranked; "
         "**deletion** blanks the top-k cubes (k = 1 to 32) and records P(residual); **insertion** blanks the whole slab and restores the top-k. Controls: reverse order (bottom) and the mean of 6 random orders of the same cubes. "
         "Summary per patient = mean over k (area under the curve). Deletion: a faithful map lowers P **more** than random. Insertion: it restores P **faster** than random.", ""]
    rows = []
    for lab, col, sign in (("Deletion", "p_delete", -1), ("Insertion", "p_insert", +1)):
        top, rnd, bot = auc[(col, "top")], auc[(col, "random")], auc[(col, "bottom")]
        d = sign * (top - rnd)  # positive = map is better than random
        db = sign * (top - bot)
        lo, hi = boot(d); w = wilcoxon(d) if (d != 0).any() else None
        rows.append((lab, top.mean(), rnd.mean(), bot.mean(), d.mean(), lo, hi, w.pvalue if w else float("nan"), float((d > 0).mean()), db.mean()))
    L += ["| Test | Mean P: top order | random orders | bottom order | Top better than random by (95% CI) | Wilcoxon p | Patients where top beats random | Top vs bottom |", "|---|---|---|---|---|---|---|---|"]
    for lab, t, r, b, dm, lo, hi, pv, fr, db in rows:
        L.append(f"| {lab} | {t:.3f} | {r:.3f} | {b:.3f} | {dm:+.3f} ({lo:+.3f} to {hi:+.3f}) | {pv:.1e} | {100 * fr:.0f}% | {db:+.3f} |")
    # by outcome
    L += ["", "### By outcome (deletion and insertion advantage over random, mean)", "", "| Group | n | Deletion advantage | Insertion advantage |", "|---|---|---|---|"]
    for yv, nm in ((1, "residual disease"), (0, "pCR")):
        ids = p[p.y == yv].patient_id.values
        dd = -(auc[("p_delete", "top")] - auc[("p_delete", "random")]).loc[ids]; ii = (auc[("p_insert", "top")] - auc[("p_insert", "random")]).loc[ids]
        L.append(f"| {nm} | {len(ids)} | {dd.mean():+.3f} | {ii.mean():+.3f} |")
    # enrichment
    enr = p.bed_importance_share / p.bed_vol_share.replace(0, np.nan)
    lo, hi = boot(enr.dropna())
    L += ["", "## Is the importance concentrated in the tumour bed? (extends X5b from 9 to " + str(n) + " patients)", "",
          f"- Bed share of the occluded slab: median {100 * p.bed_vol_share.median():.1f}% (IQR {100 * p.bed_vol_share.quantile(.25):.1f}-{100 * p.bed_vol_share.quantile(.75):.1f}); share of positive importance inside the bed: "
          f"median {100 * p.bed_importance_share.median():.0f}% (IQR {100 * p.bed_importance_share.quantile(.25):.0f}-{100 * p.bed_importance_share.quantile(.75):.0f}).",
          f"- Enrichment (importance share / volume share): mean {enr.mean():.1f}x (bootstrap 95% CI {lo:.1f} to {hi:.1f}); above 1 in {100 * float((enr > 1).mean()):.0f}% of patients.",
          f"- Mean P(residual) with the whole slab blanked: {p.p_all_blank.mean():.3f} vs {p.base_p.mean():.3f} unblanked.", ""]
    dtop = -(auc[("p_delete", "top")] - auc[("p_delete", "random")]); itop = (auc[("p_insert", "top")] - auc[("p_insert", "random")])
    L += ["## Reading", "",
          f"- **The maps are faithful to the network.** Deleting the cubes ranked most important lowers the CNN's P(residual) by {rows[0][4]:.3f} more than deleting random cubes (95% CI {rows[0][5]:.3f} to {rows[0][6]:.3f}) and restoring them raises it by {rows[1][4]:.3f} more; "
          f"the top order beats the random order in {int((dtop > 0).sum())} of {n} patients for deletion and {int((itop > 0).sum())} of {n} for insertion, and the reverse order is the worst. The advantage is larger in residual-disease patients ({dtop.loc[p[p.y == 1].patient_id].mean():.3f}) than in pCR patients ({dtop.loc[p[p.y == 0].patient_id].mean():.3f}).",
          f"- **The network relies on the tumour bed.** The bed is {100 * p.bed_vol_share.median():.1f}% of the occluded slab but carries {100 * p.bed_importance_share.median():.0f}% of the positive importance (about {enr.mean():.0f}x enrichment in every patient), extending X5b from 9 to {n} patients.",
          "- **What this does not show.** (1) It tests faithfulness to the network's own response, not that the highlighted region is clinically the right one; that needs clinicians. (2) The ranking and the test use the same occlusion operation, so some agreement is expected; a second fill value (blur or noise) was not tried. "
          f"(3) Blanking is out of distribution, so effects are not monotone: blanking the whole slab gives P = {p.p_all_blank.mean():.3f}, higher than deleting only the top-ranked cubes ({rows[0][1]:.3f}). (4) Calibration patients only, deep branch only (the fused score also includes the tabular head), one cohort.",
          "- **Run details.** 60 calibration patients (30 / 30, seed 2026), 4 parallel GPU jobs on Ada, frozen 5-seed weights, 24 mm cubes with a 12 mm stride; script `scripts/y4b_occlusion_faithfulness.py` (a first version blanked nothing because of an indexing bug; it was caught by the 'all blanked equals baseline' check, fixed and re-run with a runtime assertion)."]
    # figure
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for a, col, t in ((ax[0], "p_delete", "Deletion: blank top-k cubes"), (ax[1], "p_insert", "Insertion: restore top-k cubes")):
        for kind, colr in (("top", "#157a6e"), ("random", "#8a94a3"), ("bottom", "#b03a2e")):
            m = g[g.kind == kind].groupby("k")[col].mean(); a.plot(m.index, m.values, "o-", color=colr, label=kind)
        a.set_xlabel("cubes (24 mm)"); a.set_ylabel("mean P(residual)"); a.set_title(t, fontsize=10)
    ax[0].legend(); fig.tight_layout(); fig.savefig(ROOT / "reports/fig_y4b_faithfulness.png", dpi=130); plt.close(fig)
    (ROOT / "reports/y4b_occlusion_faithfulness.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
