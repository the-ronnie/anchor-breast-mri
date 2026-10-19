"""X5b: is the frozen Siamese's Grad-CAM trustworthy, and does the network use the tumour? (follow-up to X5)

Grad-CAM at layer4 lives on a 6 x 6 x 6 grid (16 mm cells for the 96 mm crop), too coarse to localise a 1-2 cm residual.
For each case (frozen weights, 5 seeds, no TTA):
  occlusion   3D cubes (24 voxels = 24 mm, stride 12) of the T3 image channels set to 0 (= the patient's pre-contrast mean
              after z-scoring); importance = drop in P(residual) when the cube is blanked
  Grad-CAM    layer4 (6^3) and layer3 (12^3), T3 branch
  checks      flip test (CAM of the left-right flipped input, flipped back, vs CAM); randomisation test (CAM with the
              encoder's layer4 re-initialised vs trained CAM; Adebayo et al. 2018)
Per case: importance inside the tumour bed / T3 FTV vs their volume share; distance from the most important cube to the
T3 enhancement; Spearman correlation of CAMs with occlusion. Figure for one case.
Run where torch + MONAI are available:  python scripts/x5b_occlusion.py <models_dir> <crops_dir> [case ...]
Outputs: reports/x5b_occlusion.md, reports/fig_x5b_occlusion.png
"""
import copy
import sys
from pathlib import Path

import matplotlib
import numpy as np
import torch
import torch.nn.functional as F
from scipy.stats import spearmanr

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.models.deep import Model, load_patient  # noqa: E402

P, S = 24, 12  # occlusion cube and stride (voxels = mm)
T3_IMG = (4, 5, 6)


def cam(m, x, layer):
    acts, grads = [], []
    mod = getattr(m.enc.net, layer)
    h1 = mod.register_forward_hook(lambda md, i, o: acts.append(o))
    h2 = mod.register_full_backward_hook(lambda md, gi, go: grads.insert(0, go[0]))
    m.zero_grad(); m(x).sum().backward(); h1.remove(); h2.remove()
    a, g = acts[1], grads[1]  # T3 branch
    c = F.relu((g.mean(dim=(2, 3, 4), keepdim=True) * a).sum(1, keepdim=True))
    return F.interpolate(c, size=x.shape[2:], mode="trilinear", align_corners=False)[0, 0].detach().cpu().numpy()


@torch.no_grad()
def occlusion(ms, x, bed):
    starts = list(range(0, 96 - P + 1, S))
    zb = np.where(bed.any((1, 2)))[0] if bed.any() else np.arange(36, 60)
    zstarts = [z for z in starts if z + P > zb.min() - S and z < zb.max() + S]  # cubes in the slab around the tumour bed
    base = np.mean([torch.sigmoid(m(x)).item() for m in ms])
    imp = np.zeros((96, 96, 96)); cnt = np.zeros((96, 96, 96)); grid = []
    where = [(z, y, x0) for z in zstarts for y in starts for x0 in starts]
    for i, (z, y, x0) in enumerate(where):  # one occluded copy at a time (each is 28 MB; all of them would not fit)
        xo = x.clone(); xo[0, list(T3_IMG), z:z + P, y:y + P, x0:x0 + P] = 0.0
        d = base - float(np.mean([torch.sigmoid(m(xo)).item() for m in ms]))
        imp[z:z + P, y:y + P, x0:x0 + P] += d; cnt[z:z + P, y:y + P, x0:x0 + P] += 1; grid.append(((z, y, x0), d))
        if i % 50 == 0:
            print(f"  occlusion {i}/{len(where)}", flush=True)
    return base, np.where(cnt > 0, imp / np.maximum(cnt, 1), np.nan), grid


def share_inside(mp, mask):
    ok = np.isfinite(mp); mp, mask = np.where(ok, mp, 0), mask & ok
    pos = np.clip(mp, 0, None)
    return pos[mask].sum() / pos.sum() if pos.sum() > 0 else np.nan


def main():
    mdir, cdir = Path(sys.argv[1]), Path(sys.argv[2])
    cases = sys.argv[3:] or sorted(p.stem for p in cdir.glob("*.npz"))
    torch.set_num_threads(8)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ms = []
    for f in sorted(mdir.glob("anchor_seed*.pt")):
        m = Model("anchor").eval().to(dev); m.load_state_dict(torch.load(f, map_location=dev)); ms.append(m)
    L = ["# X5b: occlusion and Grad-CAM checks for the frozen Siamese", "",
         f"Frozen weights ({len(ms)} of 5 seeds), T3 image channels occluded with {P} mm cubes (stride {S} mm). Importance = drop in P(residual).", "",
         "| Case | P(residual) | Bed share of occluded slab | Occlusion importance in bed | in T3 FTV (FTV share of volume) | Most important cube → nearest T3 enhancement (mm) "
         "| ρ(CAM layer4, occlusion) | ρ(CAM layer3, occlusion) | Flip test ρ | Randomised-layer4 ρ |", "|---|---|---|---|---|---|---|---|---|---|"]
    keep = {}
    for pid in cases:
        z = np.load(cdir / f"{pid}.npz")
        x = torch.from_numpy(load_patient(pid, "anchor", cdir)).float()[None].to(dev)
        bed, ftv = z["bed"].astype(bool), z["ftv_t3"].astype(bool)
        base, imp, grid = occlusion(ms, x, bed)
        c4 = np.mean([cam(m, x.clone(), "layer4") for m in ms], 0)
        c3 = np.mean([cam(m, x.clone(), "layer3") for m in ms], 0)
        cf = np.flip(np.mean([cam(m, torch.flip(x, [4]).clone(), "layer4") for m in ms], 0), 2)
        rnd = copy.deepcopy(ms[0]).to(dev)
        for mod in rnd.enc.net.layer4.modules():
            if hasattr(mod, "reset_parameters"):
                mod.reset_parameters()
        cr = cam(rnd, x.clone(), "layer4")
        centres = [(zz + P // 2, yy + P // 2, xx + P // 2) for (zz, yy, xx), _ in grid]
        vals = np.array([d for _, d in grid])
        sample = lambda a: np.array([a[c] for c in centres])  # noqa: E731
        top = centres[int(np.argmax(vals))]
        if ftv.any():
            dist = float(np.min(np.linalg.norm(np.argwhere(ftv) - np.array(top), axis=1)))
        else:
            dist = np.nan
        r4, r3 = spearmanr(sample(c4), vals).statistic, spearmanr(sample(c3), vals).statistic
        rf, rr = spearmanr(c4.ravel()[::97], cf.ravel()[::97]).statistic, spearmanr(c4.ravel()[::97], cr.ravel()[::97]).statistic
        slab = np.isfinite(imp)
        L.append(f"| {pid} | {base:.3f} | {100 * bed[slab].mean():.1f}% | {100 * share_inside(imp, bed):.0f}% | {100 * share_inside(imp, ftv):.0f}% "
                 f"({100 * ftv[slab].mean():.2f}%) | {dist:.0f} | {r4:.2f} | {r3:.2f} | {rf:.2f} | {rr:.2f} |")
        keep[pid] = (z, imp, c4, c3)
        np.savez_compressed(ROOT / f"preds/x5b_occlusion_{pid}.npz", occlusion=imp.astype(np.float16), cam4=c4.astype(np.float16), p=np.float32(base),
                            k=np.int32(np.argmax(bed.sum((1, 2)))))
        print(L[-1], flush=True)
    L += ["", "Reading: occlusion importance measures what the score depends on; Grad-CAM is only a gradient approximation. "
          "A flip-test ρ near 1 means the CAM follows the anatomy; a randomised-layer ρ near 0 means it depends on the trained weights."]
    (ROOT / "reports/x5b_occlusion.md").write_text("\n".join(L) + "\n")
    pid = cases[0]; z, imp, c4, c3 = keep[pid]
    bed = z["bed"].astype(bool); k = int(np.argmax(bed.sum((1, 2))))
    img = z["t3_early"][k].astype(float); img = np.clip((img - np.percentile(img, 1)) / (np.percentile(img, 99.5) - np.percentile(img, 1)), 0, 1)
    fig, ax = plt.subplots(1, 4, figsize=(15, 4.2))
    panels = [(None, "T3: tumour bed (yellow), enhancing tissue (cyan)"), (imp[k], "Occlusion: drop in P(residual)"),
              (c4[k], "Grad-CAM layer4 (16 mm cells)"), (c3[k], "Grad-CAM layer3 (8 mm cells)")]
    for a, (mp, t) in zip(ax, panels):
        a.imshow(img, cmap="gray"); a.axis("off"); a.set_title(t, fontsize=10)
        if mp is not None:
            v = np.clip(np.nan_to_num(mp), 0, None); a.imshow(np.ma.masked_less(v / (v.max() + 1e-9), 0.2), cmap="jet", alpha=0.45, vmin=0, vmax=1)
        a.contour(bed[k], [0.5], colors="#ffd400", linewidths=1.2); a.contour(z["ftv_t3"][k], [0.5], colors="#00e5ff", linewidths=0.9)
    fig.suptitle(f"Frozen Siamese, I-SPY 2 {pid}, largest-bed slice", fontsize=11)
    fig.tight_layout(); fig.savefig(ROOT / "reports/fig_x5b_occlusion.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
