"""Demo export, GPU step: Grad-CAM of the frozen ANCHOR Siamese (5 seeds) for the demo cases, on their frozen crops.

Same Grad-CAM as scripts/x5_deep_attention.py. Saves, per case, the largest-bed slice of the crop (T0 aligned early,
T3 early, bed, T3 FTV, T0 FTV aligned) and the T3-branch Grad-CAM, plus the seed-mean probability.
Run on a GPU node from ~/anchor:  python scripts/demo_cam.py  -> data/demo_run/cam/<pid>.npz
"""
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from anchor.models.deep import Model, load_patient  # noqa: E402
from x5_deep_attention import cam_and_prob  # noqa: E402

CASES = {"derived": ["767081", "755914", "157270", "313243", "920479", "299840"],
         "derived_ispy1": ["ISPY1_1073"], "derived_nact": ["UCSF-BR-62", "UCSF-BR-49"]}


def main():
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ms = []
    for s in range(5):
        m = Model("anchor").to(dev).eval()
        m.load_state_dict(torch.load(ROOT / f"models/anchor_seed{s}.pt", map_location=dev)); ms.append(m)
    out = ROOT / "data/demo_run/cam"; out.mkdir(parents=True, exist_ok=True)
    for der, pids in CASES.items():
        for pid in pids:
            crops = ROOT / "data" / der / "crops"
            z = np.load(crops / f"{pid}.npz")
            x = torch.from_numpy(load_patient(pid, "anchor", crops)).float()[None].to(dev)
            cams, ps = [], []
            for m in ms:
                with torch.enable_grad():
                    c, p = cam_and_prob(m, x.clone())
                cams.append(c[1]); ps.append(p)
            cam = np.mean(cams, 0)
            bed = z["bed"].astype(bool)
            k = int(np.argmax(bed.sum((1, 2)))) if bed.any() else bed.shape[0] // 2
            np.savez_compressed(out / f"{pid}.npz", crop_t0=z["t0_early"][k], crop_t3=z["t3_early"][k], crop_bed=bed[k],
                                crop_ftv3=z["ftv_t3"][k], crop_ftv0w=z["ftv_t0w"][k], cam=cam[k].astype(np.float16),
                                p_deep=np.float32(np.mean(ps)))
            print(pid, round(float(np.mean(ps)), 3), flush=True)


if __name__ == "__main__":
    main()
