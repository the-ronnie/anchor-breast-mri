"""A3: guarantees per subtype. Mondrian (per-subtype) CRC failed because the HER2+ calibration strata are tiny
(15 / 27 residual cases in cal). Fix tried here: enlarge the calibration set with the training patients'
out-of-fold scores (517 more patients; OOF scores are from models that never saw the patient, so they are
approximately exchangeable with cal - not exactly, since the final model is refit on all of train).

Rules (ANCHOR fused, alpha = 0.10):
  pooled_cal        CRC on cal (frozen rule)
  mondrian_cal      per-subtype CRC on cal (pooled fallback < 15 positives)
  pooled_oof        CRC on cal + train OOF
  mondrian_oof      per-subtype CRC on cal + train OOF
Evaluation: per-subtype realised FNR and % of pCR cleared on
  (a) 200 random 50/50 re-splits of cal + test (thresholds from one half [+ train OOF], evaluated on the other)
  (b) I-SPY 1 external (thresholds from all of cal [+ train OOF])
Outputs: reports/a3_subgroup.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import apply_threshold, crc_threshold, mondrian_thresholds  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402

ALPHA = 0.10
SUBS = ["HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"]
MODEL = "ANCHOR_fused"


def thresholds(c):
    """c: calibration frame (score, y, subtype). Returns {rule: callable(test_frame) -> cleared mask}."""
    return {
        "pooled": lambda t, lam=crc_threshold(c.score[c.y == 1].values, ALPHA): (t.score < lam).values,
        "mondrian": lambda t, th=mondrian_thresholds(c.score.values, c.y.values, c.subtype.values, ALPHA, min_pos=15):
            apply_threshold(t.score.values, th, t.subtype.values),
    }


def per_group(cl, t):
    out = {}
    y = t.y.values.astype(int)
    for g in ["All"] + SUBS:
        m = np.ones(len(t), bool) if g == "All" else (t.subtype == g).values
        pos, neg = m & (y == 1), m & (y == 0)
        out[g] = ((cl & pos).sum(), pos.sum(), (cl & neg).sum(), neg.sum())
    return out


def main():
    d = pd.read_csv(ROOT / f"preds/{MODEL}.csv")
    tr, cal, te = d[d.split == "train"], d[d.split == "cal"], d[d.split == "test"]
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")[["patient_id", "y", "subtype", MODEL]].rename(columns={MODEL: "score"})
    rng = np.random.default_rng(2026)
    pool = pd.concat([cal, te], ignore_index=True)
    acc = {}
    for _ in range(200):
        idx = rng.permutation(len(pool)); h = len(pool) // 2
        a, b = pool.iloc[idx[:h]], pool.iloc[idx[h:]]
        for src, c in (("cal", a), ("cal+OOF", pd.concat([a, tr]))):
            for rule, f in thresholds(c).items():
                for g, (fn, npos, tn, nneg) in per_group(f(b), b).items():
                    acc.setdefault((f"{rule} ({src})", g), []).append((fn / max(npos, 1), tn / max(nneg, 1)))
    L = ["# A3: per-subtype guarantees with an enlarged calibration set (ANCHOR fused, α = 0.10)", "",
         "Calibration = I-SPY 2 cal (173; 114 residual) or cal + train out-of-fold scores (690; 456 residual). "
         "Residual-disease patients per subtype in cal + OOF: " + ", ".join(
             f"{g} {int(((pd.concat([cal, tr]).subtype == g) & (pd.concat([cal, tr]).y == 1)).sum())}" for g in SUBS) + ".", "",
         "## I-SPY 2: 200 random 50/50 re-splits of cal + test", "",
         "Mean realised FNR (share of re-splits with FNR > α) / mean % of pCR cleared.", "",
         "| Rule | " + " | ".join(["All"] + SUBS) + " |", "|---|" + "---|" * (len(SUBS) + 1)]
    rules = ["pooled (cal)", "mondrian (cal)", "pooled (cal+OOF)", "mondrian (cal+OOF)"]
    for r in rules:
        cells = []
        for g in ["All"] + SUBS:
            v = np.array(acc[(r, g)])
            cells.append(f"{v[:, 0].mean():.3f} ({(v[:, 0] > ALPHA).mean():.2f}) / {100 * v[:, 1].mean():.0f}%")
        L.append(f"| {r} | " + " | ".join(cells) + " |")
    L += ["", "## I-SPY 1 external (thresholds from all of cal [+ train OOF])", "",
          "FNR = missed / residual (95% CI); % of pCR cleared.", "", "| Rule | " + " | ".join(["All"] + SUBS) + " |",
          "|---|" + "---|" * (len(SUBS) + 1)]
    for src, c in (("cal", cal), ("cal+OOF", pd.concat([cal, tr]))):
        for rule, f in thresholds(c).items():
            cells = []
            for g, (fn, npos, tn, nneg) in per_group(f(ext), ext).items():
                lo, hi = clopper_pearson(int(fn), int(npos))
                cells.append(f"{fn}/{npos} = {fn / max(npos, 1):.2f} ({lo:.2f}–{hi:.2f}); {100 * tn / max(nneg, 1):.0f}%")
            L.append(f"| {rule} ({src}) | " + " | ".join(cells) + " |")
    (ROOT / "reports/a3_subgroup.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
