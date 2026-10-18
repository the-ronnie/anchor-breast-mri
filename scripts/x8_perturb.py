"""X8 (GPU part): synthetic acquisition shifts on the I-SPY 2 cal crops; frozen Siamese scores + crop bed kinetics.

Each perturbation is applied to the raw 96^3 crop phases of both visits (t0_* and t3_*) before the model's own
z-scoring; masks (bed, FTV) are unchanged (in I-SPY they come from the trial / the expert mask, not the image):
  noise_k        additive Gaussian noise, sd = k x sd(pre-contrast intensities in the crop)
  zblur_s        slice-thickness blur: Gaussian sd = s mm along the slice axis (axis 0)
  lowres_f       in-plane resolution loss: zoom by f then back (linear)
  enh_k          contrast-enhancement strength: post = pre + k (post - pre), early and late
  late_t         late-phase timing: late = early + t (late - early)  (t < 1: earlier late phase; t > 1: later)
  bias_a         smooth multiplicative bias field 1 + a x (linear ramp across the crop, left-right)
Per patient and perturbation: seed-mean Siamese probability (models/anchor_seed*.pt, flip TTA as in training) and
the crop-based bed kinetics of scripts/c2_margin_features.py (5 mm bed): PE mean / p95, SER mean, washout fraction.
Run on a GPU node from ~/anchor:  python scripts/x8_perturb.py   -> preds/x8_perturb.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.features.radiomics_lite import maps  # noqa: E402
from anchor.models.deep import Model, predict  # noqa: E402

PHASES = ("pre", "early", "late")
PERTS = [("none", 0)] + [("noise", k) for k in (0.05, 0.10, 0.20)] + [("zblur", s) for s in (1.5, 3.0)] + \
        [("lowres", f) for f in (0.5, 0.33)] + [("enh", k) for k in (0.7, 1.3)] + [("late", t) for t in (0.5, 2.0)] + \
        [("bias", a) for a in (0.1, 0.2)]


def perturb(z, kind, v, rng):
    out = {}
    sd_pre = float(np.concatenate([z["t0_pre"].ravel(), z["t3_pre"].ravel()]).astype(np.float32).std())
    for vis in ("t0", "t3"):
        ph = {p: z[f"{vis}_{p}"].astype(np.float32) for p in PHASES}
        if kind == "noise":
            ph = {p: x + rng.normal(0, v * sd_pre, x.shape).astype(np.float32) for p, x in ph.items()}
        elif kind == "zblur":
            ph = {p: ndimage.gaussian_filter1d(x, v, axis=0) for p, x in ph.items()}
        elif kind == "lowres":
            ph = {p: ndimage.zoom(ndimage.zoom(x, (1, v, v), order=1), (1, x.shape[1] / round(x.shape[1] * v),
                                                                         x.shape[2] / round(x.shape[2] * v)), order=1)[:, :x.shape[1], :x.shape[2]]
                  for p, x in ph.items()}
        elif kind == "enh":
            ph = {"pre": ph["pre"], "early": ph["pre"] + v * (ph["early"] - ph["pre"]), "late": ph["pre"] + v * (ph["late"] - ph["pre"])}
        elif kind == "late":
            ph = dict(ph, late=ph["early"] + v * (ph["late"] - ph["early"]))
        elif kind == "bias":
            ramp = np.linspace(-1, 1, ph["pre"].shape[2], dtype=np.float32)[None, None, :]
            ph = {p: x * (1 + v * ramp) for p, x in ph.items()}
        for p, x in ph.items():
            out[f"{vis}_{p}"] = x
    out["bed"] = z["bed"]
    return out


def model_input(z):
    pre = np.concatenate([z["t0_pre"].ravel(), z["t3_pre"].ravel()]).astype(np.float32)
    mu, sd = float(pre.mean()), float(pre.std()) + 1e-6
    n = lambda k: (z[k].astype(np.float32) - mu) / sd  # noqa: E731
    bed = z["bed"].astype(np.float32)[None]
    return np.concatenate([np.stack([n("t0_pre"), n("t0_early"), n("t0_late")]), bed,
                           np.stack([n("t3_pre"), n("t3_early"), n("t3_late")]), bed]).astype(np.float32)


def kinetics(z):
    mp = maps(z["t3_pre"], z["t3_early"], z["t3_late"])
    b = z["bed"].astype(bool)
    if not b.any():
        return {k: np.nan for k in ("crop_pe_mean", "crop_pe_p95", "crop_ser_mean", "crop_washout")}
    pe, ser = mp["pe"][b], mp["ser"][b]
    return {"crop_pe_mean": float(pe.mean()), "crop_pe_p95": float(np.percentile(pe, 95)), "crop_ser_mean": float(ser.mean()),
            "crop_washout": float((ser > 1.1).mean())}


def main():
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ms = []
    for s in range(5):
        m = Model("anchor").to(dev)
        m.load_state_dict(torch.load(ROOT / f"models/anchor_seed{s}.pt", map_location=dev)); ms.append(m)
    sp = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    ids = [p for p in sp[sp.split == "cal"].patient_id if (ROOT / f"data/derived/crops/{p}.npz").exists()]
    rows = []
    for i, pid in enumerate(ids):
        z0 = dict(np.load(ROOT / f"data/derived/crops/{pid}.npz"))
        for kind, v in PERTS:
            rng = np.random.default_rng(1000 + int(pid) % 100000)
            z = z0 if kind == "none" else perturb(z0, kind, v, rng)
            x = model_input(z)
            p = np.mean([predict(m, [x], dev)[0] for m in ms])
            rows.append({"patient_id": pid, "pert": f"{kind}_{v}" if kind != "none" else "none", "deep": float(p)} | kinetics(z))
        if i % 20 == 0:
            print(f"{i + 1}/{len(ids)}", flush=True)
    pd.DataFrame(rows).to_csv(ROOT / "preds/x8_perturb.csv", index=False)
    print("done", flush=True)


if __name__ == "__main__":
    main()
