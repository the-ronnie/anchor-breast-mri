"""N10 (pre-registered: reports/round4_preregistration.md): defer cleared patients with strong early shrinkage
(pch1_ftv_ml <= -50) and mostly new enhancement at T3 (chg23_new_frac >= 0.5).

Cohorts: I-SPY 2 train + cal (primary; frozen fused scores out-of-fold for train), NACT-Pilot (fresh for the flag),
I-SPY 1 (descriptive: the flag was suggested by 3 I-SPY 1 cases). Scores: frozen ANCHOR (fused) and ANCHOR v2;
CRC alpha = 0.10 on I-SPY 2 cal. Logged as gate "n10".
Outputs: reports/n10_new_enhancement.md
"""
import csv
import datetime as dt
import getpass
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402

SHRINK, NEW = -50.0, 0.5


def long_feats(folder):
    L = pd.DataFrame([json.loads(p.read_text()) for p in (ROOT / folder).glob("*.json")]).rename(columns={"pid": "patient_id"})
    L["patient_id"] = L.patient_id.astype(str)
    return L[["patient_id", "pch1_ftv_ml", "chg23_new_frac"]]


def flag(d):
    return ((d.pch1_ftv_ml <= SHRINK) & (d.chg23_new_frac >= NEW)).fillna(False).values


def summarise(name, d, lam):
    y, cl, f = d.y.values.astype(int), d.score.values < lam, flag(d)
    cf, cu = cl & f, cl & ~f
    rate = lambda m: f"{int((m & (y == 1)).sum())}/{int(m.sum())}" + (f" = {(m & (y == 1)).sum() / m.sum():.2f}" if m.sum() else "")  # noqa: E731
    return (f"| {name} | {len(d)} | {int(f.sum())} | {int(cl.sum())} | {rate(cf)} | {rate(cu)} | "
            f"{int((cf & (y == 1)).sum())} / {int((cf & (y == 0)).sum())} | "
            f"{int((cl & (y == 1)).sum())} → {int((cu & (y == 1)).sum())} of {int((y == 1).sum())} |")


def main():
    with (ROOT / "reports/test_access_log.csv").open("a", newline="") as fh:
        csv.writer(fh).writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), getpass.getuser(), "n10",
                                 "I-SPY 2 train+cal, NACT, I-SPY 1 labels", "N10 per reports/round4_preregistration.md"])
    L2, L1, LN = long_feats("data/derived/long/features"), long_feats("data/derived_ispy1/long/features"), long_feats("data/derived_nact/long/features")
    lines = ["# N10: deferral flag for new enhancement after a strong early response", "",
             f"Flag: early shrinkage T0→T1 ≥ 50% and ≥ {NEW:.0%} of T3 enhancement new since T2 (fixed in advance). "
             "Rule: defer flagged patients among those cleared at CRC α = 0.10 (I-SPY 2 cal).", "",
             "| Cohort / score | n | Flagged | Cleared | Cleared + flagged: residual / n | Cleared, not flagged: residual / n | "
             "Deferring the flag removes residual / pCR | Misses before → after |", "|---|---|---|---|---|---|---|---|"]
    for model, f2, ext in (("frozen ANCHOR (fused)", "ANCHOR_fused", {"I-SPY 1": ("ext_ispy1_scores", "ANCHOR_fused", L1),
                                                                      "NACT-Pilot": ("ext_nact_scores", "ANCHOR_fused", LN)}),
                           ("ANCHOR v2", "ANCHOR_v2", {"I-SPY 1": ("ANCHOR_v2_ext_ispy1", "score", L1),
                                                       "NACT-Pilot": ("ANCHOR_v2_ext_nact", "score", LN)})):
        p = pd.read_csv(ROOT / f"preds/{f2}.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
        lam = crc_threshold(p[(p.split == "cal") & (p.y == 1)].score.values, 0.10)
        d2 = p[p.split.isin(["train", "cal"])][["patient_id", "y", "score"]].merge(L2, on="patient_id", how="left")
        lines.append(summarise(f"I-SPY 2 train + cal · {model}", d2, lam))
        for coh in ("NACT-Pilot", "I-SPY 1"):
            fn, col, L = ext[coh]
            e = pd.read_csv(ROOT / f"preds/{fn}.csv")[["patient_id", "y", col]].rename(columns={col: "score"}).dropna()
            e["patient_id"] = e.patient_id.astype(str)
            lines.append(summarise(f"{coh}{' (descriptive)' if coh == 'I-SPY 1' else ''} · {model}", e.merge(L, on="patient_id", how="left"), lam))
    (ROOT / "reports/n10_new_enhancement.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
