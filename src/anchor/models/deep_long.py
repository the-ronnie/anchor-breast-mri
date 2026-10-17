"""B5: trajectory-aware deep model on the four-visit 64^3 x 1.5 mm crops (data/derived/long/crops, T3 space).

Per visit v in T0..T3 the input is (pre, early, late, bed) -> a shared 3D ResNet-18 encoder -> f_v (512).
Head (anchor_seq):  [f3, f3 - f0, m1 * (f1 - f0), m2 * (f2 - f0), m1, m2] -> dropout -> linear
                    m_v = 1 if visit v exists (T1 / T2 can be missing; their features are zeroed)
Ablation (anchor_t0t3_64): [f3, f3 - f0] only = the Tier 3 Siamese design on the same 64^3 crops, so the effect of
the mid-treatment visits is isolated from the crop change.
Intensities: per-patient z-score over all available pre-contrast phases. Training / evaluation protocol as in
anchor.models.deep: frozen split, 5 folds inside train (OOF), refit on train with --seeds seeds -> cal / test
(ensemble mean), class-balanced BCE, AdamW + cosine, flips + intensity jitter, left-right flip TTA.
Writes preds/<model>.csv and preds/<model>_seeds.csv.
Run (GPU, from ~/anchor): python -m anchor.models.deep_long --model anchor_seq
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

from anchor.models.deep import Encoder

ROOT = Path(__file__).resolve().parents[3]
DER = Path(os.environ.get("ANCHOR_DERIVED", ROOT / "data" / "derived"))
CROPS = DER / "long" / "crops"
V = ("0", "1", "2", "3")


def load_patient(pid):
    """-> (4 visits, 4 channels, 64, 64, 64) float16 and presence flags (4,)."""
    z = np.load(CROPS / f"{pid}.npz")
    have = np.array([f"v{v}_pre" in z.files for v in V], bool)
    pre = np.concatenate([z[f"v{v}_pre"].ravel() for v in V if f"v{v}_pre" in z.files]).astype(np.float32)
    mu, sd = float(pre.mean()), float(pre.std()) + 1e-6
    bed = z["bed"].astype(np.float32)
    x = np.zeros((4, 4) + bed.shape, np.float32)
    for i, v in enumerate(V):
        if have[i]:
            for c, ch in enumerate(("pre", "early", "late")):
                x[i, c] = (z[f"v{v}_{ch}"].astype(np.float32) - mu) / sd
            x[i, 3] = bed
    return x.astype(np.float16), have.astype(np.float32)


def cached(pid):
    d = Path(os.environ.get("ANCHOR_CACHE", f"/scratch/{os.environ.get('USER', 'anchor')}/anchor_cache")) / "long64"
    f, g = d / f"{pid}.npy", d / f"{pid}.have.npy"
    if not f.exists():
        d.mkdir(parents=True, exist_ok=True)
        x, h = load_patient(pid)
        np.save(d / f"{pid}.tmp.npy", x); (d / f"{pid}.tmp.npy").rename(f)
        np.save(g, h)
    return np.load(f, mmap_mode="r"), np.load(g)


class SeqModel(nn.Module):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.enc = Encoder(4)
        n = 512 * (4 if kind == "anchor_seq" else 2) + (2 if kind == "anchor_seq" else 0)
        self.head = nn.Sequential(nn.Dropout(0.3), nn.Linear(n, 1))

    def forward(self, x, have):
        b = x.shape[0]
        if self.kind == "anchor_seq":
            f = self.enc(x.reshape(b * 4, *x.shape[2:])).reshape(b, 4, -1)
            f = f * have[:, :, None]
            f0, f1, f2, f3 = f[:, 0], f[:, 1], f[:, 2], f[:, 3]
            m1, m2 = have[:, 1:2], have[:, 2:3]
            z = torch.cat([f3, f3 - f0, m1 * (f1 - f0), m2 * (f2 - f0), m1, m2], 1)
        else:  # T0 + T3 only
            f = self.enc(x[:, [0, 3]].reshape(b * 2, *x.shape[2:])).reshape(b, 2, -1)
            z = torch.cat([f[:, 1], f[:, 1] - f[:, 0]], 1)
        return self.head(z).squeeze(1)


def augment(x, rng):
    for ax in (2, 3, 4):
        if rng.random() < 0.5:
            x = np.flip(x, ax)
    x = np.asarray(x, dtype=np.float32).copy()
    x[:, :3] = x[:, :3] * rng.uniform(0.9, 1.1) + rng.normal(0, 0.05)  # intensity jitter, not on the bed mask
    return np.ascontiguousarray(x)


def train_one(X, H, y, kind, epochs, seed, dev, bs=6, lr=3e-4):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    m = SeqModel(kind).to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.BCEWithLogitsLoss(pos_weight=torch.tensor((y == 0).sum() / max((y == 1).sum(), 1), device=dev, dtype=torch.float32))
    scaler = torch.amp.GradScaler("cuda", enabled=dev.type == "cuda")
    for _ in range(epochs):
        m.train()
        idx = rng.permutation(len(y))
        for i in range(0, len(idx), bs):
            b = idx[i:i + bs]
            xb = torch.from_numpy(np.stack([augment(X[j], rng) for j in b])).to(dev)
            hb = torch.from_numpy(np.stack([H[j] for j in b])).to(dev)
            yb = torch.from_numpy(y[b].astype(np.float32)).to(dev)
            with torch.autocast(dev.type, dtype=torch.float16, enabled=dev.type == "cuda"):
                loss = lossf(m(xb, hb), yb)
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
        sched.step()
    return m


@torch.no_grad()
def predict(m, X, H, dev, bs=6):
    m.eval(); out = []
    for i in range(0, len(X), bs):
        xb = torch.from_numpy(np.stack(X[i:i + bs]).astype(np.float32)).to(dev)
        hb = torch.from_numpy(np.stack(H[i:i + bs])).to(dev)
        with torch.autocast(dev.type, dtype=torch.float16, enabled=dev.type == "cuda"):
            p = torch.sigmoid(m(xb, hb)).float()
            p = 0.5 * (p + torch.sigmoid(m(torch.flip(xb, [5]), hb)).float())  # left-right flip TTA
        out.append(p.cpu().numpy())
    return np.concatenate(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="anchor_seq", choices=["anchor_seq", "anchor_t0t3_64"])
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--folds", default="0,1,2,3,4")
    ap.add_argument("--save-dir", default="")
    a = ap.parse_args()
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    have = {int(p.stem) for p in CROPS.glob("*.npz")}
    split = split[split.patient_id.isin(have)].reset_index(drop=True)
    t0 = time.time()
    XH = [cached(p) for p in split.patient_id]
    X, H = [x for x, _ in XH], [h for _, h in XH]
    print(f"{a.model}: {len(split)} patients cached in {time.time() - t0:.0f}s on {dev}", flush=True)
    y = split.y.values.astype(int)
    tr = (split.split == "train").values
    rows = []
    oof = np.full(len(split), np.nan)
    for k in [int(f) for f in a.folds.split(",")]:
        fit_idx = np.where(tr & (split.cv_fold != k))[0]; val_idx = np.where(tr & (split.cv_fold == k))[0]
        m = train_one([X[i] for i in fit_idx], [H[i] for i in fit_idx], y[fit_idx], a.model, a.epochs, seed=k, dev=dev)
        oof[val_idx] = predict(m, [X[i] for i in val_idx], [H[i] for i in val_idx], dev)
        print(f"fold {k} done {time.time() - t0:.0f}s", flush=True)
    for i in np.where(tr)[0]:
        rows.append({"patient_id": split.patient_id[i], "split": "train", "fold": int(split.cv_fold[i]), "y": int(y[i]),
                     "score": float(oof[i]), "subtype": split.subtype[i]})
    rest, tr_idx = np.where(~tr)[0], np.where(tr)[0]
    S = []
    for s in range(a.seeds):
        m = train_one([X[i] for i in tr_idx], [H[i] for i in tr_idx], y[tr_idx], a.model, a.epochs, seed=100 + s, dev=dev)
        S.append(predict(m, [X[i] for i in rest], [H[i] for i in rest], dev))
        if a.save_dir:
            Path(a.save_dir).mkdir(parents=True, exist_ok=True)
            torch.save(m.state_dict(), Path(a.save_dir) / f"{a.model}_seed{s}.pt")
        print(f"seed {s} done {time.time() - t0:.0f}s", flush=True)
    S = np.stack(S)
    for j, i in enumerate(rest):
        rows.append({"patient_id": split.patient_id[i], "split": split.split[i], "fold": -1, "y": int(y[i]),
                     "score": float(S[:, j].mean()), "subtype": split.subtype[i]})
    pd.DataFrame(rows).to_csv(ROOT / f"preds/{a.model}.csv", index=False)
    pd.DataFrame(S.T, columns=[f"seed{s}" for s in range(a.seeds)]).assign(
        patient_id=split.patient_id.values[rest]).to_csv(ROOT / f"preds/{a.model}_seeds.csv", index=False)
    json.dump({"model": a.model, "n": len(split), "epochs": a.epochs, "seeds": a.seeds, "sec": time.time() - t0},
              open(ROOT / f"preds/{a.model}_meta.json", "w"))
    print("done", flush=True)


if __name__ == "__main__":
    main()
