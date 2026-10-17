"""D3: ADC features from the ACRIN-6698 DWI derived series (IDC `acrin_6698`), per visit T0..T3.

Per study the collection has 'ACRIN-6698: ADC: from S<k>: bVals=...' (ADC map, 1e-6 mm^2/s) and
'ACRIN-6698: DWI SEG: from S<k>: Whole Tumor Manual' (readers' whole-tumour ROI drawn on the DWI of series k).
ADC and SEG are paired by the source series k. Features inside the manual ROI: volume, ADC mean / median / p10 /
p25 / p75, and the share of ROI voxels with ADC < 1.0e-3 mm^2/s (restricted diffusion); change vs T0 in %.
Label-free. Run on Ada (CPU job, from ~/anchor):  python -m anchor.dwi [--limit N]  -> data/derived/dwi_features.csv
"""
from __future__ import annotations

import argparse
import os
import shutil
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
import SimpleITK as sitk

from anchor.io.volser import read_mr_series, read_seg

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("ANCHOR_DERIVED", ROOT / "data" / "derived"))
SCR = Path(os.environ.get("ANCHOR_SCRATCH", f"/scratch/{os.environ.get('USER', 'anchor')}/anchor/dwi"))


def series_table(client, pids):
    d = client.index[client.index.collection_id == "acrin_6698"].copy()
    d["pid"] = d.PatientID.str.extract(r"(\d+)$")[0].astype(int)
    d = d[d.pid.isin(pids)]
    d["tp"] = d.StudyDescription.str[-2:]
    d["src"] = d.SeriesDescription.str.extract(r"from S(\d+)")[0]
    adc = d[d.SeriesDescription.str.contains(r"ACRIN-6698: ADC: from S", na=False)]
    seg = d[d.SeriesDescription.str.contains(r"DWI SEG: from S\d+: Whole Tumor Manual", na=False)]
    m = adc.merge(seg, on=["pid", "tp", "StudyInstanceUID", "src"], suffixes=("_adc", "_seg"))
    m = m.sort_values("src").drop_duplicates(["pid", "tp"])  # one pair per visit
    return m[["pid", "tp", "SeriesInstanceUID_adc", "SeriesInstanceUID_seg"]]


def roi_feats(adc, roi, prefix):
    a = sitk.GetArrayFromImage(adc).astype(np.float32)
    r = sitk.GetArrayFromImage(roi).astype(bool)
    v = a[r]
    v = v[np.isfinite(v) & (v > 0)]
    out = {f"{prefix}_roi_ml": float(r.sum() * np.prod(adc.GetSpacing()) / 1000)}
    if v.size < 5:
        return out
    scale = 1e-6 if np.median(v) > 10 else 1e-3  # stored as 1e-6 mm^2/s (typical) or 1e-3
    v = v * scale * 1e3  # -> 1e-3 mm^2/s
    out |= {f"{prefix}_adc_mean": float(v.mean()), f"{prefix}_adc_median": float(np.median(v)),
            f"{prefix}_adc_p10": float(np.percentile(v, 10)), f"{prefix}_adc_p25": float(np.percentile(v, 25)),
            f"{prefix}_adc_p75": float(np.percentile(v, 75)), f"{prefix}_adc_low_frac": float((v < 1.0).mean())}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    from idc_index import IDCClient
    client = IDCClient()
    split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
    tab = series_table(client, split.patient_id)
    pids = sorted(tab.pid.unique())[: a.limit or None]
    print(f"DWI: {len(pids)} patients, {len(tab[tab.pid.isin(pids)])} visit pairs", flush=True)
    rows = []
    for pid in pids:
        t = tab[tab.pid == pid]
        dl = SCR / str(pid)
        shutil.rmtree(dl, ignore_errors=True)
        try:
            uids = list(t.SeriesInstanceUID_adc) + list(t.SeriesInstanceUID_seg)
            client.download_from_selection(seriesInstanceUID=uids, downloadDir=str(dl), dirTemplate="%SeriesInstanceUID",
                                           quiet=True, show_progress_bar=False,
                                           source_bucket_location=os.environ.get("ANCHOR_IDC_BUCKET", "gcs"))
            r = {"patient_id": int(pid)}
            for _, s in t.iterrows():
                adc = read_mr_series(dl / s.SeriesInstanceUID_adc)[0]
                segs = read_seg(dl / s.SeriesInstanceUID_seg, adc, fill=0)
                roi = list(segs.values())[0]
                roi = sitk.Cast(sitk.GetImageFromArray((sitk.GetArrayFromImage(roi) > 0).astype(np.uint8)), sitk.sitkUInt8)
                roi.CopyInformation(adc)
                r |= roi_feats(adc, roi, f"dwi_{s.tp}")
            for tp in ("T1", "T2", "T3"):
                for k in ("adc_mean", "adc_median", "roi_ml"):
                    a0, b = r.get(f"dwi_T0_{k}"), r.get(f"dwi_{tp}_{k}")
                    if a0 is not None and b is not None and a0:
                        r[f"dwi_pch_{tp}_{k}"] = 100 * (b - a0) / a0
            rows.append(r)
            print(f"ok {pid} {sorted(t.tp)}", flush=True)
        except Exception as e:
            print(f"ERR {pid} {type(e).__name__}: {str(e)[:150]}", flush=True)
            (OUT / "dwi_errors.log").open("a").write(f"{pid}\n{traceback.format_exc()}\n")
        shutil.rmtree(dl, ignore_errors=True)
    pd.DataFrame(rows).to_csv(OUT / ("dwi_features_pilot.csv" if a.limit else "dwi_features.csv"), index=False)
    print("done", len(rows), flush=True)


if __name__ == "__main__":
    main()
