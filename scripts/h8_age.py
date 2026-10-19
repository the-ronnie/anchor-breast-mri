"""H8 (pre-registered: reports/round5_preregistration.md): women aged >= 60.

Part A  descriptive: frozen ANCHOR (fused) / tab-core scores and MRI features, >= 60 vs < 60, residual and pCR patients;
        treatment class. All 865 I-SPY 2 patients (train out-of-fold, cal, test scores).
Part B  age-mix-weighted CRC (the S2 method with age bands as groups) and age x subtype weighting; calibration pool =
        I-SPY 2 cal + train OOF (frozen fused); 500 random halves; target age mixes. Label-free: the target residual mix is
        estimated from the target's age (x subtype) distribution and I-SPY 2's residual rate per cell.
Logged as gate "h8". Outputs: reports/h8_age.md
"""
import csv
import datetime as dt
import getpass
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from h23_resplits import groups  # noqa: E402

ALPHA = 0.10
AGES = ["< 40", "40–49", "50–59", "≥ 60"]
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]


def threshold(s, g, cells, pi, alpha=ALPHA):
    """Weighted CRC with fixed target residual mix pi over cells (weights pi_g / p_hat_g, test weight = max weight)."""
    s, g = np.asarray(s, float), np.asarray(g)
    N = len(s)
    n = {k: (g == k).sum() for k in cells}
    p_hat = {k: n[k] / N for k in cells}
    w = max(pi[k] / p_hat[k] for k in cells if p_hat[k] > 0 and pi[k] > 0)
    best = -np.inf
    for lam in np.sort(s):
        F = sum(pi[k] * ((s < lam) & (g == k)).sum() / n[k] for k in cells if n[k])
        if (N * F + w) / (N + w) <= alpha:
            best = lam
        else:
            break
    return best


def mix(p_all, r, cells, residual=True):
    z = {k: p_all.get(k, 0) * (r[k] if residual else 1 - r[k]) for k in cells}
    t = sum(z.values())
    return {k: z[k] / t for k in cells}


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "h8",
                                 "I-SPY 2 labels (all) + frozen scores", "H8 per reports/round5_preregistration.md"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").assign(patient_id=lambda x: x.patient_id.astype(str))[["patient_id", "score"]]
    tc = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv").assign(patient_id=lambda x: x.patient_id.astype(str))[["patient_id", "score"]]
    F = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"}).assign(patient_id=lambda x: x.patient_id.astype(str))
    d = groups(sp[["patient_id", "y", "subtype", "split"]]).merge(fz.rename(columns={"score": "fused"}), on="patient_id") \
        .merge(tc.rename(columns={"score": "tab"}), on="patient_id").merge(F, on="patient_id", how="left")
    d = d[d.g_age.isin(AGES)].copy()
    d["old"] = d.g_age == "≥ 60"
    L = ["# H8: women aged ≥ 60", "", "Pre-registration: [round5_preregistration.md](round5_preregistration.md).", "",
         "## Part A: what is different about older women? (descriptive, all I-SPY 2)", "",
         "| Quantity | Group | ≥ 60: median | < 60: median | Mann–Whitney p |", "|---|---|---|---|---|"]
    feats = {"fused": "ANCHOR (fused) score", "tab": "tab-core score", "T0_ftv_ml": "T0 FTV (mL)", "T3_ftv_ml": "T3 FTV (mL)",
             "pch_ftv_ml": "FTV change (%)", "bed_resid_ftv_ml": "bed residue (mL)", "bed_resid_frac_of_T0_ftv": "bed residue / T0 FTV",
             "T3_ftv_frac_inside_bed": "share of T3 FTV in bed", "T3_bpe_mean": "BPE proxy at T3", "T0_bpe_mean": "BPE proxy at T0"}
    for grp, lab in ((1, "residual"), (0, "pCR")):
        for c, name in feats.items():
            a, b = d[(d.y == grp) & d.old][c].dropna(), d[(d.y == grp) & ~d.old][c].dropna()
            if len(a) > 5 and len(b) > 5:
                L.append(f"| {name} | {lab} | {a.median():.3g} | {b.median():.3g} | {mannwhitneyu(a, b).pvalue:.3f} |")
    tcls = pd.crosstab(d.old.map({True: "≥ 60", False: "< 60"}), d.g_treatment, normalize="index").round(2)
    L += ["", "Treatment class by age (row shares):", "", tcls.to_markdown(), ""]
    # Part B
    pool = d[d.split.isin(["cal", "train"])].reset_index(drop=True)
    pos = pool[pool.y == 1]
    r_age = d.groupby("g_age").y.mean().to_dict()
    d["cell"] = d.g_age + " | " + d.subtype
    pool = pool.assign(cell=pool.g_age + " | " + pool.subtype)
    cells = sorted(d.cell.unique())
    r_cell = d.groupby("cell").y.mean().to_dict()
    p2_age = d.g_age.value_counts(normalize=True).to_dict()
    p2_cell = d.cell.value_counts(normalize=True).to_dict()

    def scale_age(mult):
        z = {k: p2_age[k] * mult.get(k, 1) for k in AGES}; t = sum(z.values()); return {k: z[k] / t for k in AGES}

    def cell_mix(p_age):  # target cell mix: age shares rescaled, subtype-within-age as in I-SPY 2
        z = {c: p2_cell.get(c, 0) * p_age[c.split(" | ")[0]] / p2_age[c.split(" | ")[0]] for c in cells}
        t = sum(z.values()); return {c: z[c] / t for c in cells}
    scen = {"I-SPY 2 age mix": scale_age({}), "≥ 60 ×2": scale_age({"≥ 60": 2}), "≥ 60 ×3": scale_age({"≥ 60": 3}),
            "≥ 60 ×0.5 (younger)": scale_age({"≥ 60": 0.5})}
    rng = np.random.default_rng(0)
    res = {k: {m: [] for m in ("pooled", "age-mix", "age × subtype mix")} for k in scen}
    for _ in range(500):
        idx = rng.permutation(len(pool)); h = len(pool) // 2
        A, B = pool.iloc[idx[:h]], pool.iloc[idx[h:]]
        Ap = A[A.y == 1]
        lam_p = threshold(Ap.fused, Ap.g_age, AGES, mix(Ap.g_age.value_counts(normalize=True).to_dict(), {k: 1 for k in AGES}, AGES))
        for k, pa in scen.items():
            pi_t, q_t = mix(pa, r_age, AGES), mix(pa, r_age, AGES, residual=False)
            pc = cell_mix(pa)
            lams = {"pooled": lam_p, "age-mix": threshold(Ap.fused, Ap.g_age, AGES, pi_t),
                    "age × subtype mix": threshold(Ap.fused, Ap.cell, [c for c in cells if (Ap.cell == c).any()],
                                                  mix({c: pc[c] for c in cells if (Ap.cell == c).any()}, r_cell, [c for c in cells if (Ap.cell == c).any()]))}
            for m, lam in lams.items():
                fnr = sum(pi_t[g] * (B[(B.y == 1) & (B.g_age == g)].fused < lam).mean() for g in AGES)
                yl = sum(q_t[g] * (B[(B.y == 0) & (B.g_age == g)].fused < lam).mean() for g in AGES)
                res[k][m].append((fnr, yl))
    L += ["## Part B: age-mix-weighted CRC (cal + train OOF pool, 500 halves; cells = mean target FNR / % pCR cleared)", "",
          "| Target age mix | pooled | age-mix weighted | age × subtype weighted |", "|---|---|---|---|"]
    for k in scen:
        cells_txt = []
        for m in ("pooled", "age-mix", "age × subtype mix"):
            a = np.array(res[k][m]).mean(0)
            cells_txt.append(f"{'**' if a[0] > ALPHA else ''}{a[0]:.3f}{'**' if a[0] > ALPHA else ''} / {100 * a[1]:.0f}%")
        L.append(f"| {k} | " + " | ".join(cells_txt) + " |")
    L += ["", "Bold = mean target FNR above α. Per-age-band residual rate in I-SPY 2: " + ", ".join(f"{k} {r_age[k]:.2f}" for k in AGES) + "."]
    (ROOT / "reports/h8_age.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
