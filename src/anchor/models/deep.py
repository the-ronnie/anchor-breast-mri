"""Tier 3 deep models on the 96^3 1-mm crops (B5, ANCHOR Siamese, ablations).

Inputs per patient (data/derived/crops/<pid>.npz):
  t0_pre/t0_early/t0_late  (T0 warped into T3 space)   t3_pre/t3_early/t3_late
  bed (tumour-bed prior), bed_identity, ftv_t3, voi_t3, ftv_t0w, nn_t3

Models (--model):
  b5_t3       3D ResNet-18 on T3 (pre, early, late)                     [B5]
  anchor      Siamese 3D ResNet-18: shared encoder on T0 and T3 (3 ch each)
              + bed prior as a 4th channel; head on [f3, f3 - f0]      [N2]
  anchor_nobed   ablation: no bed channel
  anchor_t3only  ablation: T3 branch + bed only (no T0 / no change)
Intensities: per-patient z-score using T0+T3 pre-contrast statistics.
Training: frozen split v1, 5 folds inside train (OOF), refit on train with
`--seeds` seeds -> cal/test scores (ensemble mean; seed spread = deferral signal).
Writes preds/<model>.csv (score = mean prob of residual disease) and
preds/<model>_seeds.csv (per-seed scores for deferral).
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

ROOT = Path(__file__).resolve().parents[3]
DER = Path(os.environ.get("ANCHOR_DERIVED", ROOT / "data" / "derived"))


def cached(pid, model):
    """float16 copy of load_patient() on node-local scratch, memory-mapped (all patients do not fit in RAM)."""
    d = Path(os.environ.get("ANCHOR_CACHE", f"/scratch/{os.environ.get('USER', 'anchor')}/anchor_cache")) / model
    f = d / f"{pid}.npy"
    if not f.exists():
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f"{pid}.tmp.npy"
        np.save(tmp, load_patient(pid, model).astype(np.float16))
        tmp.rename(f)
    return np.load(f, mmap_mode="r")


def load_patient(pid, model):
    z = np.load(DER / "crops" / f"{pid}.npz")
    pre = np.concatenate([z["t0_pre"].ravel(), z["t3_pre"].ravel()]).astype(np.float32)
    mu, sd = float(pre.mean()), float(pre.std()) + 1e-6
    n = lambda k: (z[k].astype(np.float32) - mu) / sd  # noqa: E731
    t3 = np.stack([n("t3_pre"), n("t3_early"), n("t3_late")])
    t0 = np.stack([n("t0_pre"), n("t0_early"), n("t0_late")])
    bed = z["bed"].astype(np.float32)[None]
    if model == "b5_t3":
        return t3
    if model == "anchor_nobed":
        return np.concatenate([t0, t3])
    if model == "anchor_t3only":
        return np.concatenate([t3, bed])
    return np.concatenate([t0, bed, t3, bed])  # anchor: two 4-ch branches


class Encoder(nn.Module):
    def __init__(self, in_ch):
        super().__init__()
        from monai.networks.nets import resnet18
        self.net = resnet18(spatial_dims=3, n_input_channels=in_ch, num_classes=1)
        self.net.fc = nn.Identity()

    def forward(self, x):
        return self.net(x)


class Model(nn.Module):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        ch = {"b5_t3": 3, "anchor_t3only": 4, "anchor_nobed": 3, "anchor": 4}[kind]
        self.enc = Encoder(ch)
        siamese = kind in ("anchor", "anchor_nobed")
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(512 * (2 if siamese else 1), 1))

    def forward(self, x):
        if self.kind in ("anchor", "anchor_nobed"):
            h = x.shape[1] // 2
            f0, f3 = self.enc(x[:, :h]), self.enc(x[:, h:])
            return self.head(torch.cat([f3, f3 - f0], 1)).squeeze(1)
        return self.head(self.enc(x)).squeeze(1)


def augment(x, rng):
    for ax in (1, 2, 3):
        if rng.random() < 0.5:
            x = np.flip(x, ax)
    x = np.asarray(x, dtype=np.float32) * rng.uniform(0.9, 1.1) + rng.normal(0, 0.05)
    return np.ascontiguousarray(x, dtype=np.float32)


def train_one(X, y, model_kind, epochs, seed, dev, bs=8, lr=3e-4):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    m = Model(model_kind).to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    pos_w = torch.tensor((y == 0).sum() / max((y == 1).sum(), 1), device=dev, dtype=torch.float32)
    lossf = nn.BCEWithLogitsLoss(pos_weight=pos_w)
    scaler = torch.amp.GradScaler("cuda", enabled=dev.type == "cuda")
    for ep in range(epochs):
        m.train()
        idx = rng.permutation(len(y))
        for i in range(0, len(idx), bs):
            b = idx[i:i + bs]
            xb = torch.from_numpy(np.stack([augment(X[j], rng) for j in b])).to(dev)
            yb = torch.from_numpy(y[b].astype(np.float32)).to(dev)
            with torch.autocast(dev.type, dtype=torch.float16, enabled=dev.type == "cuda"):
                loss = lossf(m(xb), yb)
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
        sched.step()
    return m


@torch.no_grad()
def predict(m, X, dev, bs=8):
    m.eval(); out = []
    for i in range(0, len(X), bs):
        xb = torch.from_numpy(np.stack(X[i:i + bs]).astype(np.float32)).to(dev)
        with torch.autocast(dev.type, dtype=torch.float16, enabled=dev.type == "cuda"):
            p = torch.sigmoid(m(xb)).float()
        # flip TTA on the left-right axis
        xf = torch.flip(xb, [4])
        with torch.autocast(dev.type, dtype=torch.float16, enabled=dev.type == "cuda"):
            p = 0.5 * (p + torch.sigmoid(m(xf)).float())
        out.append(p.cpu().numpy())
    return np.concatenate(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="anchor")
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--folds", default="0,1,2,3,4")
    ap.add_argument("--skip-oof", action="store_true")
    a = ap.parse_args()
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    have = {int(p.stem) for p in (DER / "crops").glob("*.npz")}
    split = split[split.patient_id.isin(have)].reset_index(drop=True)
    print(f"{a.model}: {len(split)} patients with crops on {dev}", flush=True)
    X = [cached(p, a.model) for p in split.patient_id]
    print(f"inputs cached {X[0].shape} {X[0].dtype}", flush=True)
    y = split.y.values.astype(int)
    tr = (split.split == "train").values
    rows, t0 = [], time.time()
    if not a.skip_oof:
        oof = np.full(len(split), np.nan)
        for k in [int(f) for f in a.folds.split(",")]:
            fit_idx = np.where(tr & (split.cv_fold != k))[0]; val_idx = np.where(tr & (split.cv_fold == k))[0]
            m = train_one([X[i] for i in fit_idx], y[fit_idx], a.model, a.epochs, seed=k, dev=dev)
            oof[val_idx] = predict(m, [X[i] for i in val_idx], dev)
            print(f"fold {k} done {time.time()-t0:.0f}s", flush=True)
        for i in np.where(tr)[0]:
            rows.append({"patient_id": split.patient_id[i], "split": "train", "fold": int(split.cv_fold[i]),
                         "y": int(y[i]), "score": float(oof[i]), "subtype": split.subtype[i]})
    rest = np.where(~tr)[0]
    tr_idx = np.where(tr)[0]
    seed_scores = []
    for s in range(a.seeds):
        m = train_one([X[i] for i in tr_idx], y[tr_idx], a.model, a.epochs, seed=100 + s, dev=dev)
        seed_scores.append(predict(m, [X[i] for i in rest], dev))
        print(f"seed {s} done {time.time()-t0:.0f}s", flush=True)
    S = np.stack(seed_scores)
    for j, i in enumerate(rest):
        rows.append({"patient_id": split.patient_id[i], "split": split.split[i], "fold": -1, "y": int(y[i]),
                     "score": float(S[:, j].mean()), "subtype": split.subtype[i]})
    (ROOT / "preds").mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(ROOT / f"preds/{a.model}.csv", index=False)
    pd.DataFrame(S.T, columns=[f"seed{s}" for s in range(a.seeds)]).assign(
        patient_id=split.patient_id.values[rest]).to_csv(ROOT / f"preds/{a.model}_seeds.csv", index=False)
    json.dump({"model": a.model, "n": len(split), "epochs": a.epochs, "seeds": a.seeds, "sec": time.time() - t0},
              open(ROOT / f"preds/{a.model}_meta.json", "w"))
    print("done", flush=True)


if __name__ == "__main__":
    main()
