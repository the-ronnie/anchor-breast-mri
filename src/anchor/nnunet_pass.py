"""Add MAMA-MIA nnU-Net outputs to already-processed patients without re-running registration.

Writes nn_T0_* / nn_T3_* keys into the existing features JSON (all other keys untouched), so the frozen
features and crops stay exactly as they are. Used for I-SPY 1 (pipeline was run with --no-nnunet).

Run: ANCHOR_DERIVED=.../derived_ispy1 python -m anchor.nnunet_pass --cohort ispy1 [--shard K --nshards N]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil

import numpy as np

from anchor.pipeline import OUT, SCR, Segmenter, arr, dice, volume_ml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", default="ispy1", choices=["ispy1"])
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    from idc_index import IDCClient
    from anchor.io import ispy1
    client = IDCClient()
    feats = sorted((OUT / "features").glob("*.json"))[a.shard::a.nshards]
    todo = [f for f in feats if "nn_T3_ml" not in json.loads(f.read_text())]
    print(f"nnU-Net pass: {len(todo)} patients", flush=True)
    tab = ispy1.series_table(client, [f.stem for f in todo])
    tab = tab[tab.visit.isin([1, 4])].assign(tp=lambda t: t.visit.map({1: "T0", 4: "T3"}))
    seg = Segmenter()
    for f in todo:
        pid = f.stem
        r = json.loads(f.read_text())
        dl = SCR / f"nnpass{a.shard}" / pid
        try:
            s = tab[tab.pid == pid].set_index(["tp", "kind"])
            uids = [u for x in s.SeriesInstanceUID for u in str(x).split(";")]
            client.download_from_selection(seriesInstanceUID=uids, downloadDir=str(dl), dirTemplate="%SeriesInstanceUID",
                                           quiet=True, show_progress_bar=False,
                                           source_bucket_location=os.environ.get("ANCHOR_IDC_BUCKET", "gcs"))
            for tp in ("T0", "T3"):
                d = ispy1.load_visit(dl, s.loc[tp])
                m, k = seg(d["dce"], pid)
                ma = arr(m).astype(bool)
                r[f"nn_{tp}_ml"] = volume_ml(m)
                r[f"nn_{tp}_dice_vs_ftv"] = dice(ma, arr(d["ftv"]))
                r[f"nn_{tp}_frac_in_voi"] = float((ma & arr(d["voi"]).astype(bool)).sum() / ma.sum()) if ma.any() else np.nan
                r["nn_fold"] = k
            f.write_text(json.dumps(r, default=float))
            print(f"ok {pid} T0 {r['nn_T0_ml']:.2f} mL, T3 {r['nn_T3_ml']:.2f} mL", flush=True)
        except Exception as e:  # keep going
            print(f"ERR {pid} {type(e).__name__}: {str(e)[:150]}", flush=True)
        shutil.rmtree(dl, ignore_errors=True)


if __name__ == "__main__":
    main()
