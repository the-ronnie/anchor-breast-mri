"""Readers for the I-SPY 2 UCSF "VOLSER" derived series.

read_mr_series(folder)  -> list of SimpleITK images (one per DCE phase) or a single map
read_seg(path, ref)     -> {segment label: SimpleITK uint8 image on ref's grid}
Geometry is rebuilt from ImagePositionPatient / ImageOrientationPatient, so
every output shares scanner (world) coordinates and can be resampled across
visits without registration.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import numpy as np
import pydicom
import SimpleITK as sitk


def _files(folder: Path):
    folder = Path(folder)
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.name.startswith("."))


def _normal(iop):
    r, c = np.array(iop[:3], float), np.array(iop[3:], float)
    return r, c, np.cross(r, c)


def _to_image(slices, iop, spacing_rc):
    """slices: list of (position, 2D array) sorted along the normal."""
    r, c, n = _normal(iop)
    pos = np.array([p for p, _ in slices])
    arr = np.stack([a for _, a in slices]).astype(np.float32)
    dz = float(np.median(np.diff(pos @ n))) if len(pos) > 1 else 1.0
    img = sitk.GetImageFromArray(arr)
    img.SetOrigin(tuple(float(x) for x in pos[0]))
    img.SetSpacing((float(spacing_rc[1]), float(spacing_rc[0]), abs(dz)))
    img.SetDirection(tuple(np.column_stack([r, c, n * np.sign(dz)]).ravel()))
    return img


def read_mr_series(folder) -> list[sitk.Image]:
    """Return one image per temporal phase (a single-element list for maps)."""
    dss = [pydicom.dcmread(str(f)) for f in _files(folder)]
    dss = [d for d in dss if hasattr(d, "ImagePositionPatient")]
    iop = [float(x) for x in dss[0].ImageOrientationPatient]
    _, _, n = _normal(iop)
    # group into phases
    keys = [getattr(d, "TemporalPositionIdentifier", None) for d in dss]
    if len({k for k in keys if k is not None}) <= 1:
        keys = [getattr(d, "TriggerTime", None) or getattr(d, "AcquisitionTime", None) for d in dss]
    if len({k for k in keys if k is not None}) <= 1:
        # infer from repeated positions, ordered by InstanceNumber
        dss.sort(key=lambda d: int(getattr(d, "InstanceNumber", 0)))
        seen = defaultdict(int)
        keys = []
        for d in dss:
            p = tuple(np.round(np.array(d.ImagePositionPatient, float), 2))
            keys.append(seen[p]); seen[p] += 1
    groups = defaultdict(list)
    for k, d in zip(keys, dss):
        groups[k].append(d)
    npos = len({tuple(np.round(np.array(d.ImagePositionPatient, float), 2)) for d in dss})
    if any(len(g) != npos for g in groups.values()) and len(dss) % npos == 0:
        # per-slice timing tags (e.g. I-SPY 1): phase = InstanceNumber order among instances at the same position
        bypos = defaultdict(list)
        for d in dss:
            bypos[tuple(np.round(np.array(d.ImagePositionPatient, float), 2))].append(d)
        groups = defaultdict(list)
        for lst in bypos.values():
            for i, d in enumerate(sorted(lst, key=lambda d: int(getattr(d, "InstanceNumber", 0)))):
                groups[i].append(d)
    phases = []
    for k in sorted(groups, key=lambda x: (x is None, float(x) if isinstance(x, (int, float)) else str(x))):
        g = sorted(groups[k], key=lambda d: float(np.array(d.ImagePositionPatient, float) @ n))
        sl = []
        for d in g:
            a = d.pixel_array.astype(np.float32) * float(getattr(d, "RescaleSlope", 1) or 1) \
                + float(getattr(d, "RescaleIntercept", 0) or 0)
            sl.append((np.array(d.ImagePositionPatient, float), a))
        phases.append(_to_image(sl, iop, [float(x) for x in g[0].PixelSpacing]))
    return phases


def read_seg(path, ref: sitk.Image, fill=None) -> dict[str, sitk.Image]:
    """Rasterise each segment of a DICOM SEG onto `ref`'s voxel grid.

    BINARY segments give 0/1. FRACTIONAL segments keep their raw stored values:
    the I-SPY 2 'VOLSER Analysis Mask' is an INVERSE bit mask (0 = voxel counted
    in FTV; bits 1 PE threshold, 2 connectivity, 8 background, 32 outside the
    manual VOI, 64 OMIT region) - decode with decode_analysis_mask().
    """
    path = Path(path)
    f = path if path.is_file() else _files(path)[0]
    ds = pydicom.dcmread(str(f))
    px = ds.pixel_array
    px = px[None] if px.ndim == 2 else px
    labels = {int(s.SegmentNumber): str(s.SegmentLabel) for s in ds.SegmentSequence}
    shp = sitk.GetArrayFromImage(ref).shape  # z, y, x
    if fill is None:  # I-SPY 2 inverse bit mask: outside frames = excluded (255)
        fill = 255 if str(getattr(ds, "SegmentationType", "")) == "FRACTIONAL" else 0
    out = {lab: np.full(shp, fill, np.uint8) for lab in labels.values()}  # outside frames = excluded
    for i, fg in enumerate(ds.PerFrameFunctionalGroupsSequence):
        seg_num = int(fg.SegmentIdentificationSequence[0].ReferencedSegmentNumber)
        pos = [float(x) for x in fg.PlanePositionSequence[0].ImagePositionPatient]
        idx = ref.TransformPhysicalPointToIndex(pos)
        z = idx[2]
        if 0 <= z < shp[0]:
            fr = px[i]
            y0, x0 = max(idx[1], 0), max(idx[0], 0)
            h, w = min(fr.shape[0], shp[1] - y0), min(fr.shape[1], shp[2] - x0)
            out[labels[seg_num]][z, y0:y0 + h, x0:x0 + w] = fr[:h, :w].astype(np.uint8)
    res = {}
    for lab, arr in out.items():
        im = sitk.GetImageFromArray(arr)
        im.CopyInformation(ref)
        res[lab] = im
    return res


def decode_analysis_mask(mask: sitk.Image) -> dict[str, sitk.Image]:
    """Split the I-SPY inverse bit mask into binary images: ftv (value 0) and voi (bit 32 clear)."""
    a = sitk.GetArrayFromImage(mask).astype(np.uint8)
    out = {"ftv": (a == 0), "voi": (a & 32) == 0, "omit": (a & 64) > 0}
    res = {}
    for k, v in out.items():
        im = sitk.GetImageFromArray(v.astype(np.uint8)); im.CopyInformation(mask); res[k] = im
    return res


def volume_ml(mask: sitk.Image) -> float:
    sp = mask.GetSpacing()
    return float(sitk.GetArrayViewFromImage(mask).astype(bool).sum() * sp[0] * sp[1] * sp[2] / 1000.0)


def resample_to(img: sitk.Image, ref: sitk.Image, nearest: bool = False) -> sitk.Image:
    return sitk.Resample(img, ref, sitk.Transform(), sitk.sitkNearestNeighbor if nearest else sitk.sitkLinear,
                         0.0, img.GetPixelID())


def resample_iso(img: sitk.Image, spacing: float = 1.0, nearest: bool = False) -> sitk.Image:
    sp, sz = np.array(img.GetSpacing()), np.array(img.GetSize())
    new_sz = [int(round(s)) for s in sz * sp / spacing]
    return sitk.Resample(img, new_sz, sitk.Transform(), sitk.sitkNearestNeighbor if nearest else sitk.sitkLinear,
                         img.GetOrigin(), (spacing,) * 3, img.GetDirection(), 0.0, img.GetPixelID())


def load_expert_on_grid(path, ref: sitk.Image):
    """MAMA-MIA expert masks are stored on the same voxel grid as the I-SPY 2
    VOLSER crop but with different header geometry. Map them in index space:
    flip x / y where the in-plane axis directions disagree, never flip z
    (verified on 6 pilot patients against the UCSF FTV). Returns (mask, method)."""
    exp = sitk.ReadImage(str(path))
    a = sitk.GetArrayFromImage(exp).astype(np.uint8)
    if a.shape == sitk.GetArrayFromImage(ref).shape[:3]:
        de = np.array(exp.GetDirection()).reshape(3, 3)
        dr = np.array(ref.GetDirection()).reshape(3, 3)
        flip_x = np.sign(de[0, 0]) != np.sign(dr[0, 0])
        flip_y = np.sign(de[1, 1]) != np.sign(dr[1, 1])
        a = a[:, ::-1 if flip_y else 1, ::-1 if flip_x else 1]
        im = sitk.GetImageFromArray(np.ascontiguousarray(a)); im.CopyInformation(ref)
        return im, f"index(fx={int(flip_x)},fy={int(flip_y)})"
    return resample_to(sitk.Cast(exp, sitk.sitkUInt8), ref, nearest=True), "world_resample"
