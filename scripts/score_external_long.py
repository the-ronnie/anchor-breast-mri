"""Score four-visit 64^3 crops with the B5 models (saved train-refit seed weights from anchor.models.deep_long), no retraining.

Same input construction, left-right flip TTA and seed-ensemble mean as in training. Check mode re-scores the I-SPY 2
cal / test crops and compares with preds/<model>_seeds.csv.
Usage (GPU node, from ~/anchor):
  python scripts/score_external_long.py --crops data/derived/long/crops --check
  python scripts/score_external_long.py --crops data/derived_ispy1/long/crops --tag ispy1
Writes preds/<model>_ext_<tag>.csv (seed columns + score) unless --check.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import anchor.models.deep_long as dl  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crops", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--models", default="anchor_t0t3_64,anchor_seq")
    ap.add_argument("--weights", default=str(ROOT / "models"))
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not a.check and not a.tag:
        sys.exit("--tag required unless --check")
    dl.CROPS = Path(a.crops)  # load_patient reads the module-level crop folder
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ids = sorted(p.stem for p in dl.CROPS.glob("*.npz"))
    if a.check:
        ref_ids = set()
        for name in a.models.split(","):
            ref_ids |= set(pd.read_csv(ROOT / f"preds/{name}_seeds.csv").patient_id.astype(str))
        ids = [p for p in ids if p in ref_ids]
    print(f"{a.tag or 'check'}: {len(ids)} crops on {dev}", flush=True)
    XH = [dl.load_patient(p) for p in ids]
    X, H = [x for x, _ in XH], [h for _, h in XH]
    for name in a.models.split(","):
        S = []
        for s in range(a.seeds):
            m = dl.SeqModel(name).to(dev)
            m.load_state_dict(torch.load(Path(a.weights) / f"{name}_seed{s}.pt", map_location=dev))
            S.append(dl.predict(m, X, H, dev))
        out = pd.DataFrame(np.stack(S, 1), columns=[f"seed{s}" for s in range(a.seeds)]).assign(patient_id=ids)
        out["score"] = out[[f"seed{s}" for s in range(a.seeds)]].mean(axis=1)
        if a.check:
            ref = pd.read_csv(ROOT / f"preds/{name}_seeds.csv").assign(patient_id=lambda x: x.patient_id.astype(str))
            j = out.merge(ref, on="patient_id", suffixes=("", "_ref"))
            dmax = max(float(np.abs(j[f"seed{s}"] - j[f"seed{s}_ref"]).max()) for s in range(a.seeds))
            print(f"{name}: {len(j)} patients, max |seed score - training run| = {dmax:.2e}", flush=True)
        else:
            out.to_csv(ROOT / f"preds/{name}_ext_{a.tag}.csv", index=False)
            print(f"{name}: wrote preds/{name}_ext_{a.tag}.csv", flush=True)


if __name__ == "__main__":
    main()
