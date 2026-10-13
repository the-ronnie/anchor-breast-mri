"""Dependency-light radiomics from the 96^3 1-mm crops (B3, T3.2).

Maps: PE_early = 100 * (early - pre) / pre,  SER = (early - pre) / (late - pre).
Regions: tumour bed (T3), T3 VOI, warped T0 FTV (on the warped T0 images).
Features per (time, map, region): first-order (mean, sd, p10/p50/p90, skew,
kurtosis, entropy) + 3D GLCM (contrast, homogeneity, energy, correlation,
averaged over 13 directions, 32 grey levels, fixed bin edges per map).

Run: python -m anchor.features.radiomics_lite  (writes data/derived/radiomics.csv)
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DER = Path(os.environ.get("ANCHOR_DERIVED", ROOT / "data" / "derived"))
LEVELS = 32
BINS = {"pe": (0.0, 300.0), "ser": (0.0, 2.0)}
DIRS = [(0, 0, 1), (0, 1, 0), (1, 0, 0), (0, 1, 1), (0, 1, -1), (1, 0, 1), (1, 0, -1), (1, 1, 0), (1, -1, 0),
        (1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1)]


def maps(pre, early, late, eps=1.0):
    pre, early, late = (x.astype(np.float32) for x in (pre, early, late))
    pe = 100.0 * (early - pre) / np.maximum(pre, eps)
    ser = (early - pre) / np.where(np.abs(late - pre) < eps, np.nan, late - pre)
    return {"pe": np.clip(pe, -100, 1000), "ser": np.clip(np.nan_to_num(ser, nan=0.0), 0, 3)}


def first_order(v):
    if v.size < 5:
        return {}
    m, sd = float(v.mean()), float(v.std())
    z = (v - m) / (sd + 1e-9)
    v = v.astype(np.float64)
    if np.ptp(v) > 1e-6 * (abs(v.mean()) + 1.0):
        h, _ = np.histogram(v, bins=32)
        p = h[h > 0] / h.sum()
    else:
        p = np.array([1.0])
    return {"mean": m, "sd": sd, "p10": float(np.percentile(v, 10)), "p50": float(np.median(v)),
            "p90": float(np.percentile(v, 90)), "skew": float((z ** 3).mean()), "kurt": float((z ** 4).mean() - 3),
            "entropy": float(-(p * np.log2(p)).sum())}


def glcm(img, mask, lo, hi):
    if mask.sum() < 20:
        return {}
    q = np.clip(((img - lo) / (hi - lo) * LEVELS).astype(int), 0, LEVELS - 1)
    feats = []
    zz, yy, xx = np.nonzero(mask)
    for dz, dy, dx in DIRS:
        z2, y2, x2 = zz + dz, yy + dy, xx + dx
        ok = (z2 >= 0) & (z2 < img.shape[0]) & (y2 >= 0) & (y2 < img.shape[1]) & (x2 >= 0) & (x2 < img.shape[2])
        ok[ok] = mask[z2[ok], y2[ok], x2[ok]]
        if ok.sum() < 10:
            continue
        a, b = q[zz[ok], yy[ok], xx[ok]], q[z2[ok], y2[ok], x2[ok]]
        P = np.zeros((LEVELS, LEVELS)); np.add.at(P, (a, b), 1); P = P + P.T; P /= P.sum()
        i, j = np.indices(P.shape)
        mu_i, mu_j = (i * P).sum(), (j * P).sum()
        si, sj = np.sqrt(((i - mu_i) ** 2 * P).sum()), np.sqrt(((j - mu_j) ** 2 * P).sum())
        feats.append([((i - j) ** 2 * P).sum(), (P / (1 + np.abs(i - j))).sum(), (P ** 2).sum(),
                      ((i - mu_i) * (j - mu_j) * P).sum() / (si * sj + 1e-9)])
    if not feats:
        return {}
    f = np.mean(feats, 0)
    return {"glcm_contrast": f[0], "glcm_homog": f[1], "glcm_energy": f[2], "glcm_corr": f[3]}


def patient(npz_path):
    z = np.load(npz_path)
    stem = Path(npz_path).stem
    out = {"pid": int(stem) if stem.isdigit() else stem}
    mp = {"t0": maps(z["t0_pre"], z["t0_early"], z["t0_late"]), "t3": maps(z["t3_pre"], z["t3_early"], z["t3_late"])}
    regions = {"bed": z["bed"].astype(bool), "voi3": z["voi_t3"].astype(bool), "ftv0w": z["ftv_t0w"].astype(bool)}
    for t in ("t0", "t3"):
        for mname, img in mp[t].items():
            for rname, reg in regions.items():
                if t == "t0" and rname == "voi3":
                    continue
                v = img[reg]
                for k, val in {**first_order(v), **glcm(img, reg, *BINS[mname])}.items():
                    out[f"rad_{t}_{mname}_{rname}_{k}"] = float(val)
    return out


def _safe(p):
    try:
        return patient(p)
    except Exception as e:  # keep going
        print("ERR", p.name, e, flush=True)
        return None


def main():
    files = sorted((DER / "crops").glob("*.npz"))
    nproc = int(os.environ.get("ANCHOR_NPROC", "1"))
    if nproc > 1:
        from multiprocessing import Pool
        with Pool(nproc) as pool:
            rows = pool.map(_safe, files, chunksize=4)
    else:
        rows = [_safe(p) for p in files]
    df = pd.DataFrame([r for r in rows if r is not None])
    df.to_csv(DER / "radiomics.csv", index=False)
    print(df.shape, flush=True)


if __name__ == "__main__":
    main()
