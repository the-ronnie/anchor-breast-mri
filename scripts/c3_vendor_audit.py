"""C3: does the miss-rate guarantee hold per scanner vendor? (ANCHOR fused and B2, alpha = 0.10)

Vendor = Manufacturer of the pre-surgery (T3) DCE series (data/derived/scanner_table.csv, from the IDC index).
Every patient was scanned on the same vendor at T0 and T3 (apart from "Philips Healthcare" vs "Philips Medical
Systems" naming), so a vendor-change group is not needed.
Evaluations: I-SPY 2 cal + test, 200 random 50/50 re-splits (threshold from one half); I-SPY 2 test and I-SPY 1
one-shot with the frozen I-SPY 2 cal threshold. Output: reports/c3_vendor_audit.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.conformal.crc import crc_threshold  # noqa: E402
from anchor.eval.metrics import clopper_pearson  # noqa: E402

ALPHA = 0.10
MODELS = {"ANCHOR_fused": "ANCHOR (fused)", "B2_multifeature_subtype": "B2 published-style"}
SHORT = {"GE MEDICAL SYSTEMS": "GE", "SIEMENS": "Siemens", "Philips Medical Systems": "Philips"}


def vendors():
    s = pd.read_csv(ROOT / "data/derived/scanner_table.csv")
    s["vendor"] = s.Manufacturer_T3.map(SHORT).fillna("other")
    s["patient_id"] = s.patient_id.astype(str)
    return s[["patient_id", "vendor"]]


def groups(d):
    out = {"All": np.ones(len(d), bool)}
    for v in ("GE", "Siemens", "Philips"):
        out[v] = (d.vendor == v).values
    return out


def main():
    V = vendors()
    ext = pd.read_csv(ROOT / "preds/ext_ispy1_scores.csv")
    L = ["# C3: miss rate and yield by scanner vendor (α = 0.10)", "",
         "Vendor of the pre-surgery DCE series. Counts (I-SPY 2 eligible / I-SPY 1 labelled): " + "; ".join(
             f"{v} {int((V[V.patient_id.str.isdigit()].vendor == v).sum())} / "
             f"{int(V[V.patient_id.isin(ext.patient_id)].vendor.eq(v).sum())}" for v in ("GE", "Siemens", "Philips")) +
         ". All patients had the same vendor at T0 and T3.", ""]
    rng = np.random.default_rng(2026)
    for mod, label in MODELS.items():
        d = pd.read_csv(ROOT / f"preds/{mod}.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).merge(V, on="patient_id")
        cal, te = d[d.split == "cal"], d[d.split == "test"]
        pool = pd.concat([cal, te], ignore_index=True)
        acc = {}
        for _ in range(200):
            idx = rng.permutation(len(pool)); h = len(pool) // 2
            a, b = pool.iloc[idx[:h]], pool.iloc[idx[h:]]
            cl = (b.score < crc_threshold(a.score[a.y == 1].values, ALPHA)).values
            y = b.y.values
            for g, m in groups(b).items():
                pos, neg = m & (y == 1), m & (y == 0)
                if pos.sum():
                    acc.setdefault(g, []).append(((cl & pos).sum() / pos.sum(), (cl & neg).sum() / max(neg.sum(), 1)))
        lam = crc_threshold(cal.score[cal.y == 1].values, ALPHA)
        e = ext[["patient_id", "y", mod]].rename(columns={mod: "score"}).merge(V, on="patient_id")
        L += [f"## {label}", "", "| Group | I-SPY 2 re-splits: mean FNR (share > α) / % pCR cleared | I-SPY 2 test: missed / residual = FNR (95% CI) | "
              "I-SPY 1: missed / residual = FNR (95% CI) | I-SPY 1 % pCR cleared |", "|---|---|---|---|---|"]
        for g in ["All", "GE", "Siemens", "Philips"]:
            v = np.array(acc.get(g, [(np.nan, np.nan)]))
            cells = [f"{np.nanmean(v[:, 0]):.3f} ({np.nanmean(v[:, 0] > ALPHA):.2f}) / {100 * np.nanmean(v[:, 1]):.0f}%"]
            for x in (te, e):
                m = groups(x)[g]; y = x.y.values.astype(int); cl = (x.score < lam).values
                fn, npos = int((cl & m & (y == 1)).sum()), int((m & (y == 1)).sum())
                lo, hi = clopper_pearson(fn, npos) if npos else (np.nan, np.nan)
                cells.append(f"{fn}/{npos} = {fn / max(npos, 1):.2f} ({lo:.2f}–{hi:.2f})" if npos else "–")
            m = groups(e)[g]; y = e.y.values.astype(int); cl = (e.score < lam).values
            cells.append(f"{100 * (cl & m & (y == 0)).sum() / max((m & (y == 0)).sum(), 1):.0f}% (of {int((m & (y == 0)).sum())})")
            L.append(f"| {g} | " + " | ".join(cells) + " |")
        L.append("")
    (ROOT / "reports/c3_vendor_audit.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
