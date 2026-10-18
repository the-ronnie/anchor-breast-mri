"""X5 (deep part): where does the frozen ANCHOR Siamese look? Grad-CAM and occlusion on I-SPY 2 cal and I-SPY 1.

For each patient and each of the 5 saved seeds (models/anchor_seed*.pt), on the 96^3 crops:
  Grad-CAM  at encoder layer4 for the residual-disease logit, separately for the T0 and T3 branches (both pass the
            shared encoder), upsampled to 96^3; share of positive CAM mass inside the tumour bed (bed prior > 0.5)
            and the bed's share of the volume (the chance level).
  Occlusion image channels (pre / early / late, both visits) set to 0 (= the patient's pre-contrast mean after
            z-scoring) inside the bed, vs inside a same-size control region (the bed mask mirrored left-right,
            minus any bed overlap); change in predicted probability.
Seed-mean per patient. No test-split data (cal + I-SPY 1 only). Runs on a GPU node from ~/anchor:
  python scripts/x5_deep_attention.py
Outputs: preds/x5_attention.csv, preds/x5_examples.npz (largest-bed slice: T3 early, bed, T3 CAM)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.models.deep import Model, load_patient  # noqa: E402


def cam_and_prob(m, x):
    acts, grads = [], []
    h1 = m.enc.net.layer4.register_forward_hook(lambda mod, i, o: acts.append(o))
    h2 = m.enc.net.layer4.register_full_backward_hook(lambda mod, gi, go: grads.insert(0, go[0]))
    logit = m(x)
    m.zero_grad(); logit.sum().backward()
    h1.remove(); h2.remove()
    cams = []
    for a, g in zip(acts, grads):  # forward order: T0 branch, then T3 branch
        w = g.mean(dim=(2, 3, 4), keepdim=True)
        c = F.relu((w * a).sum(1, keepdim=True))
        cams.append(F.interpolate(c, size=x.shape[2:], mode="trilinear", align_corners=False)[0, 0].detach().cpu().numpy())
    return cams, torch.sigmoid(logit).item()


@torch.no_grad()
def prob(m, x):
    return torch.sigmoid(m(x)).item()


def main():
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ms = []
    for s in range(5):
        m = Model("anchor").to(dev).eval()
        m.load_state_dict(torch.load(ROOT / f"models/anchor_seed{s}.pt", map_location=dev))
        ms.append(m)
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    cohorts = [("ispy2_cal", ROOT / "data/derived/crops", [str(p) for p in sp[sp.split == "cal"].patient_id]),
               ("ispy1", ROOT / "data/derived_ispy1/crops", sorted(p.stem for p in (ROOT / "data/derived_ispy1/crops").glob("*.npz")))]
    rows, examples = [], {}
    for coh, crops, ids in cohorts:
        for pid in ids:
            if not (crops / f"{pid}.npz").exists():
                continue
            x = torch.from_numpy(load_patient(pid, "anchor", crops)).float()[None].to(dev)
            bed = x[0, 3].cpu().numpy() > 0.5
            ctrl = np.flip(bed, 2) & ~bed  # bed mirrored left-right within the crop, minus the bed itself
            r = {"cohort": coh, "patient_id": pid, "bed_frac_volume": bed.mean(), "ctrl_frac_volume": ctrl.mean()}
            cam_in = {"t0": [], "t3": []}; p0, pb, pc = [], [], []
            xb, xc = x.clone(), x.clone()
            for k, msk in ((xb, bed), (xc, ctrl)):
                mt = torch.from_numpy(msk).to(dev)
                for ch in (0, 1, 2, 4, 5, 6):  # image channels of both branches; 3 and 7 are the bed prior
                    k[0, ch][mt] = 0.0
            for m in ms:
                with torch.enable_grad():
                    cams, p = cam_and_prob(m, x.clone().requires_grad_(False))
                for b, c in zip(("t0", "t3"), cams):
                    tot = c.sum()
                    cam_in[b].append(c[bed].sum() / tot if tot > 0 and bed.any() else np.nan)
                p0.append(p); pb.append(prob(m, xb)); pc.append(prob(m, xc))
                if m is ms[0] and coh == "ispy2_cal":  # keep the slice with the largest bed area for figures
                    z = int(np.argmax(bed.sum((1, 2)))) if bed.any() else bed.shape[0] // 2
                    examples[pid] = (x[0, 5, z].cpu().numpy(), bed[z], cams[1][z])
            r.update(cam_t0_in_bed=np.nanmean(cam_in["t0"]), cam_t3_in_bed=np.nanmean(cam_in["t3"]), p=np.mean(p0),
                     p_occl_bed=np.mean(pb), p_occl_ctrl=np.mean(pc) if ctrl.any() else np.nan)
            rows.append(r)
        print(f"{coh}: {sum(r['cohort'] == coh for r in rows)} patients", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "preds/x5_attention.csv", index=False)
    np.savez_compressed(ROOT / "preds/x5_examples.npz", **{f"{k}__{n}": v for k, (a, b, c) in examples.items()
                                                           for n, v in (("img", a.astype(np.float16)), ("bed", b), ("cam", c.astype(np.float16)))})
    print("done", flush=True)


if __name__ == "__main__":
    main()
