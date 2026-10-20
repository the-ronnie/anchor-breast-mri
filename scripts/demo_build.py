"""Build the demo case files (app/demo_cases/<id>.anchor.npz) from the demo export (scripts/ada/ada_demo_export.sbatch).

Each case file holds: the pipeline's stage views (data/demo_run/<cohort>/demo/<pid>.npz), the Grad-CAM crop slice
(data/demo_run/cam/<pid>.npz), the frozen scores (tab-core, Siamese, fused; v2 where available), key features,
pathology (y, RCB where known) and cohort / subtype. These are the files the demo app "uploads".
Run on the laptop after copying data/demo_run from Ada:  python scripts/demo_build.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "data/demo_run"
OUT = ROOT / "app/demo_cases"
COH = {"ispy2": ("I-SPY 2 (test split)", "ISPY2"), "ispy1": ("I-SPY 1 (external)", "ISPY1"), "nact": ("NACT-Pilot (external)", "NACT")}
FEATS = ["T0_ftv_ml", "T3_ftv_ml", "pch_ftv_ml", "bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean",
         "bed_T3_ser_mean", "T3_ftv_frac_inside_bed", "reg_qc_voi_dice"]


def scores():
    out = {}
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    tab = pd.read_csv(ROOT / "preds/ANCHOR_tab_core.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    dp = pd.read_csv(ROOT / "preds/anchor.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    v2 = pd.read_csv(ROOT / "preds/ANCHOR_v2.csv").assign(patient_id=lambda x: x.patient_id.astype(str)).set_index("patient_id")
    for pid in fz.index:
        out[pid] = dict(y=fz.y[pid], subtype=fz.subtype[pid], fused=fz.score[pid], tab=tab.score.get(pid), deep=dp.score.get(pid),
                        v2=v2.score.get(pid))
    for f, v2f in (("ext_ispy1_scores", "ANCHOR_v2_ext_ispy1"), ("ext_nact_scores", None)):
        e = pd.read_csv(ROOT / f"preds/{f}.csv").set_index("patient_id")
        v = pd.read_csv(ROOT / f"preds/{v2f}.csv").set_index("patient_id").score if v2f else pd.Series(dtype=float)
        for pid in e.index:
            out[pid] = dict(y=e.y[pid], subtype=e.subtype[pid], fused=e.ANCHOR_fused[pid], tab=e.ANCHOR_tab_core[pid],
                            deep=e.anchor[pid], v2=v.get(pid))
    return out


def rcb():
    o = pd.read_excel(ROOT / "data/locked/I-SPY-1-All-Patient-Clinical-and-Outcome-Data.xlsx", sheet_name="TCIA Outcomes Subset")
    return {f"ISPY1_{int(s)}": r for s, r in zip(o.SUBJECTID, o.RCBClass) if pd.notna(r)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    S, R = scores(), rcb()
    n = 0
    for coh, (label, tag) in COH.items():
        for f in sorted((RUN / coh / "demo").glob("*.npz")):
            pid = f.stem
            st = dict(np.load(f))
            cam = dict(np.load(RUN / "cam" / f"{pid}.npz"))
            of = RUN / "occl" / f"x5b_occlusion_{pid}.npz"  # occlusion map (X5b; replaces Grad-CAM in the app)
            if of.exists():
                o = np.load(of)
                kidx = json.loads((RUN / "occl" / "k.json").read_text()) if (RUN / "occl" / "k.json").exists() else {}
                k = int(o["k"]) if "k" in o.files else int(kidx[pid])
                cam["occl"] = np.nan_to_num(o["occlusion"][k].astype(np.float32)).astype(np.float16)
            feats = json.loads((RUN / coh / "features" / f"{pid}.json").read_text())
            frozen = ROOT / ("data/derived" if coh == "ispy2" else f"data/derived_{coh}")
            ft = frozen / "features_table.csv"
            ref = pd.read_csv(ft).assign(pid=lambda x: x.pid.astype(str)).set_index("pid").loc[pid].to_dict() if ft.exists() \
                else json.loads((frozen / "features" / f"{pid}.json").read_text())
            s = S[pid]
            meta = {"pid": pid, "cohort": label, "subtype": s["subtype"], "y": None if pd.isna(s["y"]) else int(s["y"]),
                    "rcb": R.get(pid), "scores": {k: (None if v is None or pd.isna(v) else float(v)) for k, v in s.items() if k not in ("y", "subtype")},
                    "features": {k: float(ref[k]) if k in ref and pd.notna(ref[k]) else None for k in FEATS},
                    "rerun_check": {k: [float(ref.get(k, np.nan)), float(feats.get(k, np.nan))] for k in ("T0_ftv_ml", "T3_ftv_ml", "bed_resid_ftv_ml")},
                    "nphases": [int(x) for x in st["nphases"]], "pipeline_sec": feats.get("total_sec")}
            np.savez_compressed(OUT / f"{tag}-{pid.replace('ISPY1_', '')}.anchor.npz", meta=json.dumps(meta),
                                **{k: v for k, v in st.items() if k not in ("nphases",)}, **cam)
            n += 1
            print(pid, meta["rerun_check"])
    # reference distributions (I-SPY 2 train) for the feature panel and the calibration positives for lambda(alpha)
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    f2 = pd.read_csv(ROOT / "data/derived/features_table.csv").rename(columns={"pid": "patient_id"}).merge(sp, on="patient_id")
    tr = f2[f2.split == "train"]
    refd = {k: {"pCR": float(tr[tr.y == 0][k].median()), "residual": float(tr[tr.y == 1][k].median())} for k in FEATS}
    fz = pd.read_csv(ROOT / "preds/ANCHOR_fused.csv")
    calpos = fz[(fz.split == "cal") & (fz.y == 1)].score.values
    (OUT / "reference.json").write_text(json.dumps({"feature_medians_train": refd, "cal_pos_fused": calpos.tolist()}))
    print(f"{n} cases -> {OUT}")


if __name__ == "__main__":
    main()
