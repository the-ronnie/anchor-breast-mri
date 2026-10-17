"""Score an external cohort's crops with the frozen deep models (saved final-seed weights), without retraining.

Uses anchor.models.deep (same input construction, flip TTA and seed ensemble as when I-SPY 1 was scored during
training). Check mode: re-score I-SPY 1 and compare with the committed preds/<model>_ext_ispy1.csv.
Usage (GPU node, from ~/anchor):
  python scripts/score_external_deep.py --crops data/derived_ispy1/crops --tag ispy1 --check
  python scripts/score_external_deep.py --crops data/derived_nact/crops --tag nact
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
from anchor.models.deep import Model, load_patient, predict  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--crops", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--models", default="anchor,b5_t3")
    ap.add_argument("--weights", default=str(ROOT / "models"))
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ids = sorted(p.stem for p in Path(a.crops).glob("*.npz"))
    print(f"{a.tag}: {len(ids)} crops on {dev}", flush=True)
    for name in a.models.split(","):
        X = [load_patient(p, name, a.crops).astype(np.float32) for p in ids]
        S = []
        for s in range(a.seeds):
            m = Model(name).to(dev)
            m.load_state_dict(torch.load(Path(a.weights) / f"{name}_seed{s}.pt", map_location=dev))
            S.append(predict(m, X, dev))
        S = np.stack(S)
        out = pd.DataFrame(S.T, columns=[f"seed{s}" for s in range(a.seeds)]).assign(patient_id=ids, score=S.mean(0))
        if a.check:
            ref = pd.read_csv(ROOT / f"preds/{name}_ext_{a.tag}.csv").set_index("patient_id").score
            d = (out.set_index("patient_id").score - ref.reindex(ids)).abs()
            print(f"{name}: re-scored vs committed {a.tag} scores: max |diff| {d.max():.2e}, mean {d.mean():.2e} (n = {d.notna().sum()})")
        else:
            out.to_csv(ROOT / f"preds/{name}_ext_{a.tag}.csv", index=False)
            print(f"{name}: wrote preds/{name}_ext_{a.tag}.csv, mean score {out.score.mean():.3f}")


if __name__ == "__main__":
    main()
