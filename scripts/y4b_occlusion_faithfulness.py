"""Y4b: quantitative faithfulness test of the CNN occlusion maps (FUTURE-AI Explainability 2). Run on a GPU node (frozen weights needed).

For each patient (calibration split only; no test look): the 24 mm occlusion map of the frozen 5-seed Siamese (as in X5b) gives a ranked list of cubes in the slab around the tumour bed.
  deletion   blank the top-k cubes (T3 image channels, as in X5b) for k = 1, 2, 3, 4, 6, 8, 12, 16, 24, 32 and record P(residual)
  insertion  start with the whole slab blanked and restore the top-k cubes
  orders     top (most P-lowering first), bottom (reverse), and 8 random orders of the same cubes (control)
A faithful map lowers P faster than random when its top cubes are deleted, and restores it faster when they are inserted.
Also per patient: share of the positive importance that falls inside the tumour bed vs the bed's share of the occluded slab (enrichment).
Usage: python scripts/y4b_occlusion_faithfulness.py MODELS_DIR CROPS_DIR IDS_FILE OUT_PREFIX [--shard K --nshards N] [--limit N]
Outputs: OUT_PREFIX.csv (one row per patient and order and step), OUT_PREFIX_patients.csv (one row per patient)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
from anchor.models.deep import Model, load_patient  # noqa: E402
from x5b_occlusion import P, T3_IMG, share_inside  # noqa: E402

STEPS = (1, 2, 4, 8, 12, 16, 24, 32)
N_RANDOM = 6
BS = 4


@torch.no_grad()
def prob_batch(ms, X):
    """Ensemble mean P(residual) for each row of X (batched, same maths as the one-at-a-time version in x5b)."""
    out = np.zeros(len(X))
    for i in range(0, len(X), BS):
        xb = torch.cat(X[i:i + BS], 0)
        out[i:i + BS] = np.mean([torch.sigmoid(m(xb)).cpu().numpy() for m in ms], axis=0)
    return out


def blanked(x, mask):
    """Copy of x with the T3 image channels set to 0 inside `mask`. (xo[0, c] is a view, so the boolean assignment edits xo; indexing with a channel LIST first would edit a copy.)"""
    xo = x.clone(); mt = torch.from_numpy(mask).to(x.device)
    for c in T3_IMG:
        xo[0, c][mt] = 0.0
    return xo


def occlusion_batched(ms, x, bed):
    """Same definition as x5b.occlusion (24 mm cubes, stride 12, slab around the bed, importance = drop in P) but batched."""
    starts = list(range(0, 96 - P + 1, 12))
    zb = np.where(bed.any((1, 2)))[0] if bed.any() else np.arange(36, 60)
    zstarts = [z for z in starts if z + P > zb.min() - 12 and z < zb.max() + 12]
    base = float(prob_batch(ms, [x])[0])
    where = [(z, y, x0) for z in zstarts for y in starts for x0 in starts]
    imp = np.zeros((96, 96, 96)); cnt = np.zeros((96, 96, 96)); grid = []
    for i in range(0, len(where), BS):
        chunk = where[i:i + BS]; X = []
        for (z, y, x0) in chunk:
            xo = x.clone(); xo[0, list(T3_IMG), z:z + P, y:y + P, x0:x0 + P] = 0.0; X.append(xo)
        d = base - prob_batch(ms, X)
        if (i // BS) % 20 == 0:
            print(f"  occlusion {i}/{len(where)}", flush=True)
        for (z, y, x0), dv in zip(chunk, d):
            imp[z:z + P, y:y + P, x0:x0 + P] += dv; cnt[z:z + P, y:y + P, x0:x0 + P] += 1; grid.append(((z, y, x0), float(dv)))
    return base, np.where(cnt > 0, imp / np.maximum(cnt, 1), np.nan), grid


def cube_mask(cubes):
    m = np.zeros((96, 96, 96), bool)
    for (z, y, x0) in cubes:
        m[z:z + P, y:y + P, x0:x0 + P] = True
    return m


def main():
    a = [x for x in sys.argv[1:5]]
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    mdir, cdir, ids, out = Path(a[0]), Path(a[1]), [l.strip() for l in open(a[2]) if l.strip()], a[3]
    if "--shard" in sys.argv:  # patients are split over parallel jobs (one GPU each): shard K of N takes every N-th patient
        k_, n_ = int(sys.argv[sys.argv.index("--shard") + 1]), int(sys.argv[sys.argv.index("--nshards") + 1])
        ids = ids[k_::n_]; out = f"{out}_s{k_}"
    if limit:
        ids = ids[:limit]
    torch.set_num_threads(4); torch.backends.cudnn.benchmark = True
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ms = []
    for f in sorted(mdir.glob("anchor_seed*.pt")):
        m = Model("anchor").eval().to(dev); m.load_state_dict(torch.load(f, map_location=dev)); ms.append(m)
    print(f"{len(ms)} seeds on {dev}; {len(ids)} patients", flush=True)
    import pandas as _pd
    split = _pd.read_csv(ROOT / "splits/ispy2_split_v1.csv").set_index("patient_id")
    rows, pat = [], []
    rng = np.random.default_rng(2026)
    for n, pid in enumerate(ids):
        z = np.load(cdir / f"{pid}.npz")
        assert int(pid) in split.index and split.loc[int(pid), "split"] == "cal", f"{pid} is not a calibration patient"
        x = torch.from_numpy(load_patient(pid, "anchor", cdir)).float()[None].to(dev)
        bed, ftv = z["bed"].astype(bool), z["ftv_t3"].astype(bool)
        base, imp, grid = occlusion_batched(ms, x, bed)
        cubes = [c for c, _ in grid]; d = np.array([v for _, v in grid]); slab = np.isfinite(imp)
        pat.append(dict(patient_id=int(pid), y=int(split.loc[int(pid), "y"]), base_p=base, n_cubes=len(cubes), bed_vol_share=float(bed[slab].mean()),
                        bed_importance_share=float(share_inside(imp, bed)), ftv_vol_share=float(ftv[slab].mean()), ftv_importance_share=float(share_inside(imp, ftv))))
        order_top = list(np.argsort(-d)); orders = {"top": order_top, "bottom": order_top[::-1]}
        for r in range(N_RANDOM):
            orders[f"random{r}"] = list(rng.permutation(len(cubes)))
        allmask = cube_mask(cubes); jobs, X = [], []
        assert bool((blanked(x, allmask) != x).any()), "blanking changed nothing: check the masking code"
        for oname, order in orders.items():
            for k in STEPS:
                if k > len(cubes):
                    continue
                m_del = cube_mask([cubes[i] for i in order[:k]])
                jobs.append((oname, k, "delete")); X.append(blanked(x, m_del))
                jobs.append((oname, k, "insert")); X.append(blanked(x, allmask & ~m_del))
        pr = prob_batch(ms, X)
        tmp = {}
        for (oname, k, kind), pv in zip(jobs, pr):
            tmp.setdefault((oname, k), {})[kind] = float(pv)
        for (oname, k), dct in tmp.items():
            rows.append(dict(patient_id=int(pid), order=oname, k=k, p_delete=dct["delete"], p_insert=dct["insert"]))
        p_all = float(prob_batch(ms, [blanked(x, allmask)])[0]); pat[-1]["p_all_blank"] = p_all
        print(f"[{n + 1}/{len(ids)}] {pid}: P={base:.3f}, all blanked {p_all:.3f}, bed importance {100 * pat[-1]['bed_importance_share']:.0f}% of slab importance (bed {100 * pat[-1]['bed_vol_share']:.1f}% of volume)", flush=True)
        pd.DataFrame(rows).to_csv(out + ".csv", index=False); pd.DataFrame(pat).to_csv(out + "_patients.csv", index=False)
    print("done", flush=True)


if __name__ == "__main__":
    main()
