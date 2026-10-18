"""S2: subtype mix and the certified threshold (pre-registered: reports/s2_preregistration.md).

  mix-weighted CRC   label-free: target residual mix pi_g ~ p_t(g) P(residual | g), weights pi_g / p_hat_g on the
                     calibration positives, test weight max_g weight (weighted CRC as in A1)
  mix-robust CRC     largest lambda whose worst-case weighted miss bound over residual mixes with pi_g <= rho p_hat_g
                     stays <= alpha (worst case filled greedily by the subtypes with the highest empirical FNR)
Calibration pool: I-SPY 2 cal + train out-of-fold scores (no test data). Simulation on random halves of the pool
under target subtype mixes; external rows on I-SPY 1 and NACT-Pilot (labels already unlocked; logged, gate "s2").
Outputs: reports/s2_subtype_mix.md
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
from anchor.eval.metrics import clopper_pearson  # noqa: E402

ALPHA = 0.10
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
RHOS = (1.5, 2.0, 3.0)
INDIA = {"HR+/HER2-": 0.42, "HR+/HER2+": 0.13, "HR-/HER2+": 0.15, "TN": 0.30}


def threshold(s, g, pi_fn, wmax_fn, alpha=ALPHA):
    """Largest lambda (a positive score; cleared iff score < lambda) with (N sum_g pi_g F_g + w) / (N + w) <= alpha,
    F_g = share of group-g positives below lambda, pi = pi_fn(F) (fixed or worst case), w = wmax_fn(pi)."""
    s, g = np.asarray(s, float), np.asarray(g)
    N = len(s)
    n = {k: (g == k).sum() for k in SUBS}
    p_hat = {k: n[k] / N for k in SUBS}
    best = -np.inf
    for lam in np.sort(s):
        F = {k: ((s < lam) & (g == k)).sum() / n[k] if n[k] else 0.0 for k in SUBS}
        pi = pi_fn(F, p_hat)
        w = wmax_fn(pi, p_hat)
        if (N * sum(pi[k] * F[k] for k in SUBS) + w) / (N + w) <= alpha:
            best = lam
        else:
            break  # the bound is non-decreasing in lambda
    return best


def worst_case(rho):
    def pi_fn(F, p_hat):
        pi, left = {k: 0.0 for k in SUBS}, 1.0
        for k in sorted(SUBS, key=lambda k: -F[k]):
            pi[k] = min(rho * p_hat[k], left); left -= pi[k]
        return pi
    return pi_fn


def wmax(pi, p_hat):
    return max(pi[k] / p_hat[k] for k in SUBS if p_hat[k] > 0)


def lam_pooled(s, g):
    return threshold(s, g, lambda F, p: p, lambda pi, p: 1.0)


def lam_robust(s, g, rho):
    return threshold(s, g, worst_case(rho), wmax)


def lam_mix(s, g, pi_target):
    return threshold(s, g, lambda F, p: pi_target, wmax)


def residual_mix(p_all, r):
    z = {k: p_all[k] * r[k] for k in SUBS}
    t = sum(z.values())
    return {k: z[k] / t for k in SUBS}


def pcr_mix(p_all, r):
    z = {k: p_all[k] * (1 - r[k]) for k in SUBS}
    t = sum(z.values())
    return {k: z[k] / t for k in SUBS}


def scale(p, mult):
    z = {k: p[k] * mult.get(k, 1.0) for k in SUBS}
    t = sum(z.values())
    return {k: z[k] / t for k in SUBS}


def ext_row(name, lam, d):
    y, c = d.y.values.astype(int), d.score.values < lam
    fn, n1, n0 = int((c & (y == 1)).sum()), int((y == 1).sum()), int((y == 0).sum())
    lo, hi = clopper_pearson(fn, n1)
    sub = []
    for k in SUBS:
        m = (d.subtype == k).values
        sub.append(f"{int((c & (y == 1) & m).sum())}/{int(((y == 1) & m).sum())}")
    yl = f"{100 * (c & (y == 0)).sum() / n0:.0f}%" if n0 else "–"
    return f"| {name} | {lam:.3f} | {fn}/{n1} = {fn / n1:.3f} ({lo:.3f}–{hi:.3f}) | {yl} | " + " | ".join(sub) + " |"


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "s2",
                                 "I-SPY 1 + NACT-Pilot labels (fused / v2 scores)", "S2 subtype mix, per reports/s2_preregistration.md"])
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    r = sp.groupby("subtype").y.mean().to_dict()  # P(residual | subtype), development cohort
    p2 = (sp.subtype.value_counts(normalize=True)).to_dict()
    scen = {"I-SPY 2 mix": p2, "TN ×2": scale(p2, {"TN": 2}), "HER2+ ×2": scale(p2, {"HR+/HER2+": 2, "HR-/HER2+": 2}),
            "TN and HER2+ ×1.5": scale(p2, {"TN": 1.5, "HR+/HER2+": 1.5, "HR-/HER2+": 1.5}),
            "HR+/HER2− ×1.5": scale(p2, {"HR+/HER2-": 1.5}), "Indian mix (illustrative)": INDIA}
    L = ["# S2: subtype mix and the certified threshold", "", "Pre-registration: [s2_preregistration.md](s2_preregistration.md). "
         "Calibration pool: I-SPY 2 cal + train out-of-fold scores (no test data). α = 0.10.", "",
         "P(residual | subtype) in I-SPY 2: " + ", ".join(f"{k} {r[k]:.2f}" for k in SUBS) + ".", ""]
    for model in ("ANCHOR_fused", "ANCHOR_v2"):
        d = pd.read_csv(ROOT / f"preds/{model}.csv")
        pool = d[d.split.isin(["cal", "train"])].reset_index(drop=True)
        pos = pool[pool.y == 1]
        p_hat = pos.subtype.value_counts(normalize=True).to_dict()
        req = {k: max(residual_mix(v, r)[g] / p_hat[g] for g in SUBS) for k, v in scen.items()}
        rng = np.random.default_rng(0)
        res = {k: {m: [] for m in ["pooled", "mix-weighted"] + [f"robust ρ={x}" for x in RHOS]} for k in scen}
        for _ in range(500):
            idx = rng.permutation(len(pool)); h = len(pool) // 2
            A, B = pool.iloc[idx[:h]], pool.iloc[idx[h:]]
            Ap = A[A.y == 1]
            lams = {"pooled": lam_pooled(Ap.score, Ap.subtype)}
            for x in RHOS:
                lams[f"robust ρ={x}"] = lam_robust(Ap.score, Ap.subtype, x)
            for k, pall in scen.items():
                pi_t, q_t = residual_mix(pall, r), pcr_mix(pall, r)
                lk = dict(lams, **{"mix-weighted": lam_mix(Ap.score, Ap.subtype, pi_t)})
                for m, lam in lk.items():
                    fnr = sum(pi_t[g] * (B[(B.y == 1) & (B.subtype == g)].score < lam).mean() for g in SUBS)
                    yl = sum(q_t[g] * (B[(B.y == 0) & (B.subtype == g)].score < lam).mean() for g in SUBS)
                    res[k][m].append((fnr, yl))
        L += [f"## {model}: simulation (500 halves of the pool; cells = mean target FNR / % pCR cleared)", "",
              "| Target mix | ρ needed | " + " | ".join(res["I-SPY 2 mix"]) + " |", "|---|---|" + "---|" * len(res["I-SPY 2 mix"])]
        for k in scen:
            cells = []
            for m, v in res[k].items():
                a = np.array(v).mean(0)
                cells.append(f"{'**' if a[0] > ALPHA else ''}{a[0]:.3f}{'**' if a[0] > ALPHA else ''} / {100 * a[1]:.0f}%")
            L.append(f"| {k} | {req[k]:.2f} | " + " | ".join(cells) + " |")
        L += ["", "Bold = mean target FNR above α. ρ needed = largest ratio of the target residual-subtype share to the pool's.", ""]
        # external
        lam_p = lam_pooled(pos.score, pos.subtype)
        exts = [("I-SPY 1", f"preds/{'ext_ispy1_scores' if model == 'ANCHOR_fused' else 'ANCHOR_v2_ext_ispy1'}.csv")]
        if model == "ANCHOR_fused":
            exts.append(("NACT-Pilot", "preds/ext_nact_scores.csv"))
        for coh, f in exts:
            e = pd.read_csv(ROOT / f)
            e = e.rename(columns={"ANCHOR_fused": "score"}) if "ANCHOR_fused" in e else e
            e = e.dropna(subset=["score", "y"])
            pt = e.subtype.value_counts(normalize=True).reindex(SUBS, fill_value=0).to_dict()
            pi_t = residual_mix(pt, r)
            true_pi = e[e.y == 1].subtype.value_counts(normalize=True).reindex(SUBS, fill_value=0).to_dict()
            L += [f"### {model} on {coh} (n = {len(e)})", "",
                  "Residual-subtype share, pool vs label-free estimate vs actual: " + "; ".join(
                      f"{k} {p_hat[k]:.2f} / {pi_t[k]:.2f} / {true_pi[k]:.2f}" for k in SUBS) + ".", "",
                  "| Threshold | λ | Missed / residual = FNR (95% CI) | % pCR cleared | " + " | ".join(f"{k} missed" for k in SUBS) + " |",
                  "|---|---|---|---|" + "---|" * len(SUBS),
                  ext_row("pooled CRC (cal + OOF)", lam_p, e), ext_row("mix-weighted (label-free)", lam_mix(pos.score, pos.subtype, pi_t), e)]
            for x in RHOS:
                L.append(ext_row(f"mix-robust ρ = {x}", lam_robust(pos.score, pos.subtype, x), e))
            L.append("")
    (ROOT / "reports/s2_subtype_mix.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
