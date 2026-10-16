"""A1 extension: post-deployment monitoring of the miss-rate guarantee with an anytime-valid test.

A site deploys a model with the I-SPY 2 threshold (alpha = 0.10) and learns each patient's pathology after
surgery / biopsy, one patient at a time. For residual-disease patients, X = 1 if the rule had cleared them (a miss).
H0: FNR <= alpha. Test statistic: Beta-mixture likelihood ratio (uniform prior on FNR in [alpha, 1])
    E_n = [ int_alpha^1 p^k (1-p)^(n-k) dp / (1 - alpha) ] / [ alpha^k (1-alpha)^(n-k) ]
which is a non-negative supermartingale under any FNR <= alpha, so "alarm when E_n >= 1/delta" has
P(false alarm ever) <= delta (Ville), however often it is checked. Compared with naive repeated testing
(one-sided exact binomial test at level delta after every residual case), which inflates false alarms.

Simulations: (a) I-SPY 1 patients in 2,000 random orders for ANCHOR (held), ANCHOR-tab and B2 (broken);
(b) synthetic streams with true FNR = 0.05 / 0.10 / 0.15 / 0.22 for calibration of the procedure.
Outputs: reports/a1_monitoring.md, reports/fig_a1_monitoring.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import special, stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402

ALPHA, DELTA = 0.10, 0.05
MODELS = {"ANCHOR_fused": "ANCHOR (fused)", "ANCHOR_tab_bed": "ANCHOR-tab (with BPE)", "B2_multifeature_subtype": "B2 (with BPE)"}


def log_e(k, n, a=ALPHA):
    """log of the Beta-mixture e-value after n residual cases with k misses."""
    num = special.betaln(k + 1, n - k + 1) + np.log(special.betaincc(k + 1, n - k + 1, a)) - np.log(1 - a)
    den = k * np.log(a) + (n - k) * np.log(1 - a)
    return num - den


def alarm_index(x, rule):
    """First residual-case index (1-based) at which the rule alarms, or 0 if never."""
    k = np.cumsum(x); n = np.arange(1, len(x) + 1)
    if rule == "e-process":
        hit = log_e(k, n) >= np.log(1 / DELTA)
    else:  # naive: one-sided exact binomial test at level delta after every case
        hit = stats.binom.sf(k - 1, n, ALPHA) <= DELTA
    return int(np.argmax(hit) + 1) if hit.any() else 0


def main():
    rng = np.random.default_rng(2026)
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")
    L = ["# A1 extension: monitoring the miss-rate guarantee after deployment", "",
         f"Anytime-valid Beta-mixture e-process for H0: FNR ≤ {ALPHA} (alarm when E ≥ 1/δ, δ = {DELTA}), compared with naive "
         "repeated exact binomial tests at level δ after every residual-disease case. Patients arrive in random order; "
         "only residual-disease patients carry information about the FNR.", "",
         "## Synthetic streams (10,000 per row; up to 200 residual-disease cases)", "",
         "| True FNR | e-process: P(alarm by 50 / 100 / 200 cases) | e-process: median cases to alarm | naive: P(alarm by 50 / 100 / 200) |",
         "|---|---|---|---|"]
    syn = {}
    for p in (0.05, 0.10, 0.15, 0.22, 0.30):
        res = {r: [] for r in ("e-process", "naive")}
        for _ in range(10000):
            x = rng.random(200) < p
            for r in res:
                res[r].append(alarm_index(x, r))
        syn[p] = res
        cell = lambda a: " / ".join(f"{np.mean((a > 0) & (a <= m)):.2f}" for m in (50, 100, 200))  # noqa: E731
        e, nv = np.array(res["e-process"]), np.array(res["naive"])
        med = np.median(e[e > 0]) if (e > 0).mean() > 0.5 else np.nan
        L.append(f"| {p:.2f} | {cell(e)} | {'–' if np.isnan(med) else int(med)} | {cell(nv)} |")
    L += ["", "## I-SPY 1 as the deployment site (2,000 random patient orders)", "",
          "| Model | Realised I-SPY 1 FNR | e-process: P(alarm by 25 / 50 / 75 / 112 patients) | median patients to alarm | naive: P(alarm by 112) |",
          "|---|---|---|---|---|"]
    curves = {}
    for mod, label in MODELS.items():
        cal = pd.read_csv(ROOT / f"preds/{mod}.csv"); cal = cal[cal.split == "cal"]
        lam = crc_threshold(cal.score[cal.y == 1].values, ALPHA)
        e = ext.dropna(subset=[mod])
        y, miss = e.y.values.astype(int), (e[mod].values < lam) & (e.y.values == 1)
        alarms = {"e-process": [], "naive": []}
        for _ in range(2000):
            o = rng.permutation(len(e))
            pos_order = o[y[o] == 1]                     # residual cases in arrival order
            patient_at = np.where(y[o] == 1)[0] + 1      # patient count when each residual case arrives
            for r in alarms:
                i = alarm_index(miss[pos_order], r)
                alarms[r].append(patient_at[i - 1] if i else 0)
        a, nv = np.array(alarms["e-process"]), np.array(alarms["naive"])
        curves[label] = a
        med = np.median(a[a > 0]) if (a > 0).mean() > 0.5 else np.nan
        L.append(f"| {label} | {miss.sum() / (y == 1).sum():.3f} | " + " / ".join(f"{np.mean((a > 0) & (a <= m)):.2f}" for m in (25, 50, 75, 112))
                 + f" | {'–' if np.isnan(med) else int(med)} | {np.mean(nv > 0):.2f} |")
    (ROOT / "reports/a1_monitoring.md").write_text("\n".join(L) + "\n")
    plot(syn, curves)
    print("\n".join(L))


def plot(syn, curves):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    m = np.arange(1, 201)
    for p, res in syn.items():
        a = np.array(res["e-process"])
        ax[0].plot(m, [np.mean((a > 0) & (a <= k)) for k in m], label=f"true FNR {p:.2f}")
    ax[0].axhline(DELTA, color="k", lw=0.7, ls=":")
    ax[0].set_xlabel("residual-disease cases observed"); ax[0].set_ylabel("P(alarm so far)"); ax[0].legend(fontsize=7)
    ax[0].set_title("Synthetic streams (e-process, δ = 0.05)", fontsize=9)
    m = np.arange(1, 113)
    for label, a in curves.items():
        ax[1].plot(m, [np.mean((a > 0) & (a <= k)) for k in m], label=label)
    ax[1].set_xlabel("patients observed at the new site (I-SPY 1)"); ax[1].legend(fontsize=7)
    ax[1].set_title("I-SPY 1 as the deployment site", fontsize=9)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_a1_monitoring.png", dpi=120); plt.close(fig)


if __name__ == "__main__":
    main()
