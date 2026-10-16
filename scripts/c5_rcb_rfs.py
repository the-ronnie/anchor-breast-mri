"""C5: grade the rule-out on I-SPY 1 with residual cancer burden (RCB) and recurrence-free survival (RFS).

I-SPY 2 public data has pCR only; I-SPY 1 also records RCB class (0 = pCR, I = minimal, II, III) and RFS.
Questions:
  1. Are the residual-disease patients that ANCHOR clears mostly RCB-I (minimal residue, prognosis close to pCR)?
  2. Does ANCHOR's "cleared" group have better RFS than the not-cleared group (prognostic value of the rule)?
  3. With RCB 0-I as the "good response" endpoint, how does the rule perform (miss rate for RCB II-III)?
ANCHOR (fused), CRC alpha = 0.10 threshold from I-SPY 2 cal (frozen). Outputs: reports/c5_rcb_rfs.md, reports/fig_c5_rfs.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402

LOCKED = ROOT / "data/locked/I-SPY-1-All-Patient-Clinical-and-Outcome-Data.xlsx"
MODELS = {"ANCHOR_fused": "ANCHOR (fused)", "ANCHOR_tab_core": "ANCHOR-tab-core", "B2_multifeature_subtype": "B2"}


def km(t, e):
    """Kaplan-Meier curve: returns (times, survival)."""
    o = np.argsort(t); t, e = np.asarray(t)[o], np.asarray(e)[o]
    ts, s, n, out_t, out_s = np.unique(t[e == 1]), 1.0, len(t), [0.0], [1.0]
    for u in ts:
        at_risk = (t >= u).sum(); d = ((t == u) & (e == 1)).sum()
        s *= 1 - d / at_risk
        out_t.append(u); out_s.append(s)
    return np.array(out_t), np.array(out_s)


def logrank(t1, e1, t2, e2):
    t = np.r_[t1, t2]; e = np.r_[e1, e2]; g = np.r_[np.zeros(len(t1)), np.ones(len(t2))]
    O, E, V = 0.0, 0.0, 0.0
    for u in np.unique(t[e == 1]):
        r = t >= u; n = r.sum(); n1 = (r & (g == 0)).sum(); d = ((t == u) & (e == 1)).sum()
        d1 = ((t == u) & (e == 1) & (g == 0)).sum()
        O += d1; E += d * n1 / n
        V += d * (n1 / n) * (1 - n1 / n) * (n - d) / max(n - 1, 1)
    z2 = (O - E) ** 2 / V if V > 0 else 0.0
    return float(stats.chi2.sf(z2, 1))


def at(tk, sk, days):
    return float(sk[np.searchsorted(tk, days, side="right") - 1])


def main():
    o = pd.read_excel(LOCKED, sheet_name="TCIA Outcomes Subset")
    o = o.assign(patient_id="ISPY1_" + o.SUBJECTID.astype(int).astype(str))[["patient_id", "RCBClass", "RFS", "rfs_ind", "PCR"]]
    e = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv").merge(o, on="patient_id", how="left")
    L = ["# C5: residual cancer burden and recurrence-free survival on I-SPY 1", "",
         f"I-SPY 1 external cohort (n = {len(e)}); RCB known for {e.RCBClass.notna().sum()}, RFS for {e.RFS.notna().sum()}. "
         "Thresholds: CRC α = 0.10 on I-SPY 2 cal (frozen). RCB I = minimal residual disease (index ≤ 1.36).", ""]
    fig_data = {}
    for mod, label in MODELS.items():
        cal = pd.read_csv(ROOT / f"preds/{mod}.csv"); cal = cal[cal.split == "cal"]
        lam = crc_threshold(cal.score[cal.y == 1].values, 0.10)
        d = e.dropna(subset=[mod]).copy()
        d["cleared"] = d[mod] < lam
        L += [f"## {label} (λ = {lam:.3f})", "", "| RCB class | n | cleared | % cleared |", "|---|---|---|---|"]
        for c, name in ((0, "0 (pCR)"), (1, "I (minimal)"), (2, "II"), (3, "III")):
            g = d[d.RCBClass == c]
            L.append(f"| {name} | {len(g)} | {int(g.cleared.sum())} | {100 * g.cleared.mean():.0f}% |" if len(g) else f"| {name} | 0 | | |")
        g = d[d.RCBClass.isna()]
        L.append(f"| unknown | {len(g)} | {int(g.cleared.sum())} | |")
        res_cl = d[d.cleared & (d.y == 1)]
        k = int(res_cl.RCBClass.isin([2, 3]).sum()); n_hi = int(d.RCBClass.isin([2, 3]).sum())
        L += ["", f"- Residual-disease patients cleared: {len(res_cl)}; of these RCB I: {int((res_cl.RCBClass == 1).sum())}, "
              f"RCB II–III: {k}, unknown: {int(res_cl.RCBClass.isna().sum())}.",
              f"- Miss rate for **RCB II–III** (clinically meaningful residue): {k}/{n_hi} = {k / max(n_hi, 1):.3f} "
              f"(95% CI {clopper_pearson(k, n_hi)[0]:.3f}–{clopper_pearson(k, n_hi)[1]:.3f}), vs FNR for any residue "
              f"{int(res_cl.shape[0])}/{int((d.y == 1).sum())} = {len(res_cl) / (d.y == 1).sum():.3f}."]
        s = d.dropna(subset=["RFS", "rfs_ind"])
        a, b = s[s.cleared], s[~s.cleared]
        p = logrank(a.RFS.values, a.rfs_ind.values, b.RFS.values, b.rfs_ind.values)
        ta, sa = km(a.RFS.values, a.rfs_ind.values); tb, sb = km(b.RFS.values, b.rfs_ind.values)
        L += [f"- RFS: cleared {len(a)} patients, {int(a.rfs_ind.sum())} events, 5-year RFS {100 * at(ta, sa, 1826):.0f}%; "
              f"not cleared {len(b)}, {int(b.rfs_ind.sum())} events, 5-year RFS {100 * at(tb, sb, 1826):.0f}%; log-rank p = {p:.3f}.",
              f"- Cleared residual-disease patients: {len(res_cl)} with {int(res_cl.rfs_ind.sum())} RFS events "
              f"(pCR patients overall: {int((d.y == 0).sum())} with {int(d[d.y == 0].rfs_ind.sum())} events).", ""]
        fig_data[label] = ((ta, sa), (tb, sb), p)
    # RCB 0-I as the endpoint, ANCHOR fused only (threshold re-fitted for that endpoint is not possible: I-SPY 2 has no RCB)
    (ROOT / "reports/c5_rcb_rfs.md").write_text("\n".join(L) + "\n")
    plot(fig_data)
    print("\n".join(L))


def plot(fd):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, len(fd), figsize=(4.3 * len(fd), 3.6), sharey=True)
    for a, (label, ((ta, sa), (tb, sb), p)) in zip(np.atleast_1d(ax), fd.items()):
        a.step(ta / 365.25, sa, where="post", label="cleared", color="#2a9d8f")
        a.step(tb / 365.25, sb, where="post", label="not cleared", color="#e76f51")
        a.set_title(f"{label} (log-rank p = {p:.3f})", fontsize=9); a.set_xlabel("years since NAC start")
        a.set_ylim(0, 1.02)
    np.atleast_1d(ax)[0].set_ylabel("recurrence-free survival"); np.atleast_1d(ax)[0].legend(fontsize=8)
    fig.suptitle("I-SPY 1: RFS by rule-out decision (α = 10%)", fontsize=10)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_c5_rfs.png", dpi=120); plt.close(fig)


if __name__ == "__main__":
    main()
