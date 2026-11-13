"""Periodic audit of a deployed ANCHOR log (FUTURE-AI Traceability 4): usage, decisions, QC flags, score drift (PSI against the I-SPY 2 reference), and, where outcomes have been logged,
the anytime-valid miss-rate monitor. Usage: python scripts/audit_report.py LOG.jsonl [--reference preds/ANCHOR_fused.csv] [--out reports/audit.md]"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.audit_log import read_log  # noqa: E402
from anchor.monitor import eprocess_alarm, psi  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("log"); ap.add_argument("--reference", default=str(ROOT / "preds/ANCHOR_fused.csv")); ap.add_argument("--out", default="")
    a = ap.parse_args()
    d = read_log(a.log)
    if d.empty:
        print("empty log"); return
    pr = d[d.event == "prediction"]; oc = d[d.event == "outcome"]; ov = d[d.event == "override"]
    ref = pd.read_csv(a.reference); ref = ref[ref.split.isin(["cal", "test"])].score.values
    L = ["# ANCHOR audit report", "", f"Period: {d.t.min()} to {d.t.max()}; site(s): {', '.join(sorted(d.site.astype(str).unique()))}; model(s): {', '.join(sorted(d.model.astype(str).unique()))}.", "",
         "## Usage and decisions", "", f"- Predictions: {len(pr)}; distinct cases: {pr.case.nunique()}; clinician overrides: {len(ov)}; logged issues: {int((d.event == 'issue').sum())}.",
         "- Decisions: " + ", ".join(f"{k} {v} ({100 * v / len(pr):.0f}%)" for k, v in pr.decision.value_counts().items()) + "."]
    codes = pd.Series([c for q in pr.qc for c in (q if isinstance(q, list) else [])]).value_counts()
    L.append("- QC flags: " + (", ".join(f"{k} x{v}" for k, v in codes.items()) if len(codes) else "none") + ".")
    if len(pr) >= 20:
        v = psi(ref, pr.score.values)
        L += ["", "## Score drift", "", f"PSI of the logged scores against the I-SPY 2 hold-out reference: {v:.3f} (below 0.10 stable, 0.10 to 0.25 moderate shift, above 0.25 large shift). "
              "A large shift means the case mix or the images have changed: check the QC flags, then re-certify the threshold."]
    if len(oc):
        m = pr.merge(oc[["case", "residual"]], on="case", how="inner").sort_values("t")
        res = m[m.residual]
        if len(res):
            misses = (res.decision == "CLEAR").astype(int).values
            idx, le = eprocess_alarm(misses)
            L += ["", "## Miss-rate monitor (anytime-valid e-process, H0: miss rate at most 10%)", "",
                  f"- Residual-disease patients with logged outcome: {len(res)}; cleared among them (misses): {int(misses.sum())}.",
                  f"- Alarm: {'YES, at residual case ' + str(idx) + '. Stop clearing and re-certify the threshold (A1).' if idx else 'no (log E = ' + format(le, '.2f') + ').'}"]
        pcr = m[~m.residual]
        if len(pcr):
            L.append(f"- pCR patients with logged outcome: {len(pcr)}; cleared: {int((pcr.decision == 'CLEAR').sum())} ({100 * (pcr.decision == 'CLEAR').mean():.0f}%).")
    out = "\n".join(L) + "\n"
    if a.out:
        Path(a.out).write_text(out)
    print(out)


if __name__ == "__main__":
    main()
