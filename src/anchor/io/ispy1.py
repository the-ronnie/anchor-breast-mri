"""I-SPY 1 (TCIA / IDC `ispy1`) loaders for the external test (Tier 4).

Per visit (MRI1 = T0, MRI4 = T3, ordered by StudyDate) the collection has:
  'Dynamic-...' DCE (3 phases: pre, early, late; slices interleaved, per-slice timing tags)
  '<DCE name>: PE1', '<DCE name>: SER'   UCSF maps (series number = DCE number * 10000 + 1000/1001)
  'PE Segmentation thresh=70'            FTV over the whole breast            (positive FRACTIONAL SEG)
  'VOI PE Segmentation thresh=70'        FTV inside the reader's VOI box      (= I-SPY 2 analysis-mask FTV)
  'Breast Tissue Segmentation'           breast tissue (non-background)
  'VOI Breast Tissue Segmentation'       breast tissue inside the VOI box -> VOI = its bounding box
Masks are positive (non-zero = in mask), unlike the I-SPY 2 inverse bit mask.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import SimpleITK as sitk

from anchor.io.volser import read_mr_series, read_seg

KINDS = {
    "pe1": re.compile(r":\s*PE1$"),
    "ser": re.compile(r":\s*SER$"),
    "ftv_voi": re.compile(r"^VOI PE Segmentation"),
    "ftv_all": re.compile(r"^PE Segmentation"),
    "breast_voi": re.compile(r"^VOI Breast Tissue Segmentation"),
    "breast": re.compile(r"^Breast Tissue Segmentation"),
}


def series_table(client, pids=None):
    """One row per (patient, visit, kind) with the chosen SeriesInstanceUID. Visits 1..4 by StudyDate."""
    d = client.index[client.index.collection_id == "ispy1"]
    d = d[d.Modality.isin(["MR", "SEG"])].copy()
    if pids is not None:
        d = d[d.PatientID.isin(pids)]
    st = d.groupby(["PatientID", "StudyInstanceUID"]).StudyDate.first().dropna().reset_index()
    st["visit"] = st.groupby("PatientID").StudyDate.rank(method="first").astype(int)
    d = d.merge(st[["StudyInstanceUID", "visit"]], on="StudyInstanceUID")  # studies without a date are dropped
    rows = []
    for (pid, v), g in d.groupby(["PatientID", "visit"]):
        sel = {}
        for kind, rx in KINDS.items():
            m = g[g.SeriesDescription.str.contains(rx)]
            if len(m):
                sel[kind] = m.sort_values("SeriesNumber").iloc[-1]
        # DCE = the MR series whose number matches the maps (map number // 10000), else the largest MR series
        dce = None
        if "pe1" in sel:
            base = int(sel["pe1"].SeriesNumber) // 10000
            m = g[(g.Modality == "MR") & (g.SeriesNumber.astype(int) == base)]
            if len(m):
                dce = m.iloc[0]
        if dce is None:
            m = g[(g.Modality == "MR") & ~g.SeriesDescription.str.contains(":")]
            if len(m):
                dce = m.sort_values("instanceCount").iloc[-1]
        if dce is not None:
            sel["dce"] = dce
        for kind, r in sel.items():
            rows.append({"pid": pid, "visit": int(v), "kind": kind, "SeriesInstanceUID": r.SeriesInstanceUID,
                         "SeriesDescription": r.SeriesDescription, "series_size_MB": r.series_size_MB})
    import pandas as pd
    return pd.DataFrame(rows)


def _bin(im):
    a = sitk.GetArrayFromImage(im) > 0
    out = sitk.GetImageFromArray(a.astype(np.uint8)); out.CopyInformation(im)
    return out


def load_visit(dl: Path, s) -> dict:
    """s: rows of series_table for one (pid, visit), indexed by kind. Returns arrays/images like the I-SPY 2 loader."""
    dce = read_mr_series(dl / s.loc["dce", "SeriesInstanceUID"])
    ref = dce[0]
    seg = lambda k: _bin(list(read_seg(dl / s.loc[k, "SeriesInstanceUID"], ref, fill=0).values())[0])  # noqa: E731
    ftv = seg("ftv_voi") if "ftv_voi" in s.index else seg("ftv_all")
    breast = seg("breast") if "breast" in s.index else None
    voi = None
    if "breast_voi" in s.index:
        bv = sitk.GetArrayFromImage(seg("breast_voi")).astype(bool)
        if bv.any():
            lo, hi = np.argwhere(bv).min(0), np.argwhere(bv).max(0) + 1
            box = np.zeros_like(bv)
            box[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]] = True
            voi = sitk.GetImageFromArray(box.astype(np.uint8)); voi.CopyInformation(ref)
    if voi is None:  # fallback: FTV bounding box + 10 mm
        voi = sitk.BinaryDilate(ftv, [13, 13, 5])
    return {"dce": dce, "ref": ref, "ftv": ftv, "voi": voi,
            "bg": sitk.GetArrayFromImage(breast).astype(bool) if breast is not None else np.ones(sitk.GetArrayFromImage(ref).shape, bool),
            "variant": "uni"}


def expert_on_grid(path, ref: sitk.Image, flips=(0, 0, 0)):
    """MAMA-MIA I-SPY 1 expert mask: same array shape as the DCE grid, different (permuted) header.
    Map in index space with the given (z, y, x) flips (fixed after checking against the UCSF FTV)."""
    a = sitk.GetArrayFromImage(sitk.ReadImage(str(path))) > 0
    if a.shape != sitk.GetArrayFromImage(ref).shape:
        raise ValueError(f"expert shape {a.shape} != ref {sitk.GetArrayFromImage(ref).shape}")
    sl = tuple(slice(None, None, -1) if f else slice(None) for f in flips)
    im = sitk.GetImageFromArray(np.ascontiguousarray(a[sl]).astype(np.uint8)); im.CopyInformation(ref)
    return im
