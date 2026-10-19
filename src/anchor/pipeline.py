"""Tier 1 per-patient processing (T1.1, T1.4, T2.4 nnU-Net, T3.1/T3.2 bed prior).

For every eligible I-SPY 2 patient (label-free; test patients included):
  download T0+T3 VOLSER series -> decode FTV/VOI -> expert T0 mask -> features
  -> ANTs SyN T0->T3 -> tumour-bed prior + bed features -> nnU-Net T0/T3
  -> 96^3 1-mm crop (T0 warped to T3 space + T3, masks) -> delete raw DICOM

Run as shards:  python -m anchor.pipeline --shard K --nshards N [--limit M] [--pids a,b,c]
Outputs (OUT = $ANCHOR_DERIVED or ~/anchor/data/derived):
  features/<pid>.json   crops/<pid>.npz   qc/<pid>.png (first 40)   logs/<pid>.err
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import sys
import threading
import time
import traceback
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import SimpleITK as sitk

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from anchor.io.volser import (decode_analysis_mask, load_expert_on_grid, read_mr_series,  # noqa: E402
                              read_seg, resample_to, volume_ml)

USER = os.environ["USER"]
OUT = Path(os.environ.get("ANCHOR_DERIVED", ROOT / "data" / "derived"))
SCR = Path(os.environ.get("ANCHOR_SCRATCH", f"/scratch/{USER}/anchor/pipeline"))
EXPERT = ROOT / "data" / "mamamia_share" / "segmentations_expert"
WEIGHTS = ROOT / "data" / "mamamia_share" / "nnunet_weights" / "full_image_dce_mri_tumor_segmentation.zip"
KINDS = ("original DCE", "Analysis Mask", "PE2", "SER")
CROP = 96


# ----------------------------------------------------------------- helpers
def arr(im):
    return sitk.GetArrayFromImage(im)


def like(a, ref, dtype=np.uint8):
    im = sitk.GetImageFromArray(np.ascontiguousarray(a.astype(dtype)))
    im.CopyInformation(ref)
    return im


def dice(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    s = a.sum() + b.sum()
    return float(2 * (a & b).sum() / s) if s else float("nan")


def shape_feats(mask_im, prefix):
    """FTV volume, longest (Feret) diameter, sphericity, components."""
    m = arr(mask_im).astype(bool)
    out = {f"{prefix}_ml": volume_ml(mask_im)}
    if m.sum() < 3:
        out.update({f"{prefix}_ld_mm": 0.0, f"{prefix}_sphericity": np.nan, f"{prefix}_ncomp": int(m.sum() > 0),
                    f"{prefix}_lcc_ml": 0.0, f"{prefix}_lcc_ld_mm": 0.0, f"{prefix}_lcc_sphericity": np.nan, f"{prefix}_lcc_frac": np.nan})
        return out
    lab = like(m, mask_im)
    f = sitk.LabelShapeStatisticsImageFilter(); f.ComputeFeretDiameterOn(); f.ComputePerimeterOn(); f.Execute(lab)
    V, A = f.GetPhysicalSize(1), max(f.GetPerimeter(1), 1e-6)
    out[f"{prefix}_ld_mm"] = float(f.GetFeretDiameter(1))
    out[f"{prefix}_sphericity"] = float(np.pi ** (1 / 3) * (6 * V) ** (2 / 3) / A)
    cc = sitk.RelabelComponent(sitk.ConnectedComponent(lab), sortByObjectSize=True)
    out[f"{prefix}_ncomp"] = int(sitk.GetArrayViewFromImage(cc).max())
    lcc = sitk.Cast(cc == 1, sitk.sitkUInt8)  # largest component
    g = sitk.LabelShapeStatisticsImageFilter(); g.ComputeFeretDiameterOn(); g.ComputePerimeterOn(); g.Execute(lcc)
    if g.GetNumberOfLabels():
        V1, A1 = g.GetPhysicalSize(1), max(g.GetPerimeter(1), 1e-6)
        out[f"{prefix}_lcc_ml"] = float(V1 / 1000.0)
        out[f"{prefix}_lcc_ld_mm"] = float(g.GetFeretDiameter(1))
        out[f"{prefix}_lcc_sphericity"] = float(np.pi ** (1 / 3) * (6 * V1) ** (2 / 3) / A1)
        out[f"{prefix}_lcc_frac"] = float(V1 / max(V, 1e-6))
    return out


def kinetic_feats(region, pe, ser, prefix):
    """Kinetics inside a binary region (numpy bool)."""
    out = {}
    if region.sum() == 0:
        return {f"{prefix}_{k}": np.nan for k in ("pe_mean", "pe_p95", "ser_mean", "washout", "plateau", "persistent")}
    p, s = pe[region], ser[region]
    out[f"{prefix}_pe_mean"], out[f"{prefix}_pe_p95"] = float(p.mean()), float(np.percentile(p, 95))
    out[f"{prefix}_ser_mean"] = float(s.mean())
    out[f"{prefix}_washout"] = float((s > 1.1).mean())
    out[f"{prefix}_plateau"] = float(((s >= 0.9) & (s <= 1.1)).mean())
    out[f"{prefix}_persistent"] = float((s < 0.9).mean())
    return out


def dilate_mm(mask_im, mm):
    sp = mask_im.GetSpacing()
    rad = [max(1, int(round(mm / s))) for s in sp]
    return sitk.BinaryDilate(sitk.Cast(mask_im, sitk.sitkUInt8), rad)


def to_ants(im):
    import ants
    return ants.from_numpy(arr(im).transpose(2, 1, 0).astype(np.float32), origin=im.GetOrigin(),
                           spacing=im.GetSpacing(), direction=np.array(im.GetDirection()).reshape(3, 3))


def from_ants(a, ref, dtype=np.float32):
    return like(a.numpy().transpose(2, 1, 0), ref, dtype)


def crop_iso(im, center_world, size=CROP, spacing=1.0, nearest=False):
    """size^3 crop at `spacing` mm around a world point, axis-aligned to im's direction."""
    D = np.array(im.GetDirection()).reshape(3, 3)
    origin = np.array(center_world) - D @ (np.array([size / 2] * 3) * spacing)
    return sitk.Resample(im, [size] * 3, sitk.Transform(), sitk.sitkNearestNeighbor if nearest else sitk.sitkLinear,
                         tuple(origin), (spacing,) * 3, im.GetDirection(), 0.0, im.GetPixelID())


# ------------------------------------------------------------- nnU-Net wrapper
class Segmenter:
    def __init__(self):
        import torch
        from nnunetv2.inference.predict_from_raw_data import nnUNetPredictor
        self.torch, self.cls = torch, nnUNetPredictor
        self.mdir = SCR / "nnunet" / "full_image_dce_mri_tumor_segmentation"
        if not (self.mdir / "plans.json").exists():  # unpack privately, then rename: shards may share a node
            tmp = SCR / f"nnunet.tmp{os.getpid()}"
            with zipfile.ZipFile(WEIGHTS) as zf:
                zf.extractall(tmp)
            self.mdir.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.rename(tmp / self.mdir.name, self.mdir)
            except OSError:  # another shard got there first
                pass
            shutil.rmtree(tmp, ignore_errors=True)
        self.dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.pred = {}
        folds = pd.read_csv(ROOT / "data/mamamia/nnunet_heldout_fold.csv")
        self.fold = dict(zip(folds.patient_id, folds.heldout_fold))

    def predictor(self, k):
        if k not in self.pred:
            p = self.cls(tile_step_size=0.5, use_gaussian=True, use_mirroring=False, device=self.dev,
                         verbose=False, allow_tqdm=False)
            p.initialize_from_trained_model_folder(str(self.mdir), use_folds=(k,), checkpoint_name="checkpoint_final.pth")
            self.pred[k] = p
        return self.pred[k]

    def __call__(self, phases, key):
        """First post-contrast phase, z-scored over all phases, 1 mm iso -> mask on native grid.
        key: MAMA-MIA case id (e.g. ISPY2_123456, ISPY1_1001) -> its held-out fold."""
        k = int(self.fold.get(key, 0))
        allp = np.stack([arr(x) for x in phases])
        mu, sd = float(allp.mean()), float(allp.std()) + 1e-6
        ph = phases[1] if len(phases) > 1 else phases[0]
        z = like((arr(ph) - mu) / sd, ph, np.float32)
        sp, sz = np.array(z.GetSpacing()), np.array(z.GetSize())
        zi = sitk.Resample(z, [int(round(s)) for s in sz * sp], sitk.Transform(), sitk.sitkLinear,
                           z.GetOrigin(), (1.0, 1.0, 1.0), z.GetDirection(), 0.0, sitk.sitkFloat32)
        x = arr(zi)[None].astype(np.float32)
        seg = self.predictor(k).predict_single_npy_array(x, {"spacing": [1.0, 1.0, 1.0]}, None, None, False)
        mi = like(seg.astype(np.uint8), zi)
        return resample_to(mi, ph, nearest=True), k


# ---------------------------------------------------------------- per patient
def series_table(client, pids):
    ids = ",".join(str(int(p)) for p in pids)
    d = client.sql_query(f"""
      SELECT CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) pid, StudyDescription, SeriesDescription,
             SeriesInstanceUID, series_size_MB
      FROM index WHERE collection_id IN ('ispy2','acrin_6698') AND SeriesDescription LIKE '%VOLSER%'
        AND (StudyDescription LIKE '%T0' OR StudyDescription LIKE '%T3')
        AND CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) IN ({ids})""")
    d["tp"] = d.StudyDescription.str[-2:]
    d["kind"] = d.SeriesDescription.str.extract(r"(original DCE|Analysis Mask|PE2|SER)$")[0]
    d = d.dropna(subset=["kind"])
    d["uni"] = d.SeriesDescription.str.contains("uni-lateral")
    return d.sort_values("uni", ascending=False).drop_duplicates(["pid", "tp", "kind"])


def load_tp_ispy2(dl, s, tp):
    """I-SPY 2 VOLSER series for one timepoint -> dce phases, FTV / VOI / breast masks, UCSF maps."""
    dce = read_mr_series(dl / s.loc[(tp, "original DCE"), "SeriesInstanceUID"])
    ref = dce[0]
    am = list(read_seg(dl / s.loc[(tp, "Analysis Mask"), "SeriesInstanceUID"], ref).values())[0]
    dec = decode_analysis_mask(am)
    pe_u = ser_u = None
    if (tp, "PE2") in s.index:
        pe_u = arr(resample_to(read_mr_series(dl / s.loc[(tp, "PE2"), "SeriesInstanceUID"])[0], ref))
    if (tp, "SER") in s.index:
        ser_u = arr(resample_to(read_mr_series(dl / s.loc[(tp, "SER"), "SeriesInstanceUID"])[0], ref))
        if np.nanmax(ser_u) > 10:  # stored x1000 without rescale
            ser_u = ser_u / 1000.0
    return dict(dce=dce, ref=ref, ftv=dec["ftv"], voi=dec["voi"], bg=(arr(am) & 8) == 0, pe_u=pe_u, ser_u=ser_u,
                variant="uni" if bool(s.loc[(tp, "original DCE"), "uni"]) else "bi")


def expert_ispy2(pid, ref):
    ep = EXPERT / f"ISPY2_{pid}.nii.gz"
    return load_expert_on_grid(ep, ref) if ep.exists() else None


def process_patient(pid, load_tp, seg, qc=False, expert=expert_ispy2, nn_key=lambda p: f"ISPY2_{p}", stages=None,
                    prior="expert"):
    """load_tp(tp) -> dict(dce, ref, ftv, voi, bg, pe_u, ser_u, variant) for tp in T0 / T3 (cohort-specific).
    stages: optional dict, filled with 2D views of each step (demo, --demo-stages); no effect on features or crops.
    prior: "expert" (frozen: MAMA-MIA expert T0 mask) or "nnunet" (automatic: held-out-fold nnU-Net T0 mask; H1 audit)."""
    import ants
    t_start = time.time()
    r = {"pid": pid if isinstance(pid, str) else int(pid)}
    data = {}
    for tp in ("T0", "T3"):
        L = load_tp(tp)
        dce, ref, pe_u, ser_u = L["dce"], L["ref"], L["pe_u"], L["ser_u"]
        dec = {"ftv": L["ftv"], "voi": L["voi"]}
        p0, p1, pl = arr(dce[0]), arr(dce[min(1, len(dce) - 1)]), arr(dce[-1])
        floor = max(float(np.percentile(p0, 99)) * 0.05, 1.0)        # avoid blow-up in dark voxels
        pe_ours = np.clip(100.0 * (p1 - p0) / np.maximum(p0, floor), -100, 1000).astype(np.float32)
        den = pl - p0
        ser_ours = np.clip(np.nan_to_num((p1 - p0) / np.where(np.abs(den) < floor * 0.1, np.nan, den)), 0, 3).astype(np.float32)
        del p0, p1, pl, den
        data[tp] = dict(dce=dce, ref=ref, ftv=dec["ftv"], voi=dec["voi"], pe=pe_ours, ser=ser_ours,
                        bg=L["bg"], variant=L["variant"])
        r[f"{tp}_nphases"], r[f"{tp}_variant"] = len(dce), data[tp]["variant"]
        r[f"{tp}_spacing"] = [round(x, 3) for x in ref.GetSpacing()]
        r.update(shape_feats(dec["ftv"], f"{tp}_ftv"))
        r[f"{tp}_voi_ml"] = volume_ml(dec["voi"])
        ftv_a, voi_a = arr(dec["ftv"]).astype(bool), arr(dec["voi"]).astype(bool)
        r.update(kinetic_feats(ftv_a, pe_ours, ser_ours, f"{tp}_ftv"))
        if pe_u is not None and ser_u is not None:
            r.update(kinetic_feats(ftv_a, pe_u, ser_u, f"{tp}_ftv_ucsf"))
        # BPE: enhancement of non-background breast tissue away from the tumour VOI (10 mm margin)
        far = ~arr(dilate_mm(dec["voi"], 10.0)).astype(bool)
        reg_bpe = data[tp]["bg"] & far
        vals = np.clip(pe_ours[reg_bpe], 0, 300) if reg_bpe.any() else np.array([np.nan])
        r[f"{tp}_bpe_mean"], r[f"{tp}_bpe_median"] = float(np.mean(vals)), float(np.median(vals))
        r[f"{tp}_bpe_frac_enh"] = float((vals > 20).mean()) if reg_bpe.any() else np.nan
        r[f"{tp}_pe_ucsf_p99"] = float(np.percentile(pe_u, 99)) if pe_u is not None else np.nan

    # change features
    r["feat_version"] = 2
    for k in ("ftv_ml", "ftv_ld_mm", "ftv_sphericity", "ftv_lcc_ld_mm", "ftv_lcc_sphericity", "ftv_lcc_ml", "voi_ml",
              "bpe_mean", "bpe_median", "ftv_pe_mean", "ftv_ser_mean", "ftv_washout"):
        a, b = r.get(f"T0_{k}"), r.get(f"T3_{k}")
        if a is not None and b is not None and np.isfinite(a) and np.isfinite(b):
            r[f"pch_{k}"] = float(100 * (b - a) / a) if a else np.nan

    # expert T0 mask (MAMA-MIA)
    T0, T3 = data["T0"], data["T3"]
    ex = expert(pid, T0["ref"])
    if ex is not None:
        exp, how = ex
        r["expert_method"], r["expert_ml"] = how, volume_ml(exp)
        r["expert_dice_vs_ftv_T0"] = dice(arr(exp), arr(T0["ftv"]))
        prior_src = exp
    else:
        r["expert_method"] = "missing->T0_FTV"
        prior_src = T0["ftv"]
    r["prior_method"] = "expert" if ex is not None else "T0_FTV"
    if prior == "nnunet" and seg is not None:  # fully automatic tumour outline at T0 (no expert input)
        m0, _ = seg(T0["dce"], nn_key(pid))
        r["prior_nn_ml"] = volume_ml(m0)
        r["prior_nn_dice_vs_expert"] = dice(arr(m0), arr(exp)) if ex is not None else np.nan
        r["prior_nn_dice_vs_ftv_T0"] = dice(arr(m0), arr(T0["ftv"]))
        if r["prior_nn_ml"] > 0.1:
            prior_src, r["prior_method"] = m0, "nnunet_T0"
        else:
            prior_src, r["prior_method"] = T0["ftv"], "nnunet_empty->T0_FTV"

    # registration T0 pre-contrast -> T3 pre-contrast
    t = time.time()
    e = lambda d: d["dce"][1] if len(d["dce"]) > 1 else d["dce"][0]  # noqa: E731  early post-contrast
    big = max(np.prod(e(T3).GetSize()), np.prod(e(T0).GetSize())) > 10_000_000
    from anchor.io.volser import resample_iso
    fix = to_ants(resample_iso(e(T3), 1.5) if big else e(T3))
    mov = to_ants(resample_iso(e(T0), 1.5) if big else e(T0))
    r["reg_res"] = "1.5mm" if big else "native"
    reg = ants.registration(fixed=fix, moving=mov, type_of_transform="SyNRA", aff_metric="mattes",
                            syn_metric="mattes", aff_sampling=32, syn_sampling=32)
    r["reg_sec"] = round(time.time() - t, 1)
    fix_native = to_ants(T3["dce"][0])
    warp = lambda im, interp="linear": from_ants(  # noqa: E731
        ants.apply_transforms(fixed=fix_native, moving=to_ants(im), transformlist=reg["fwdtransforms"], interpolator=interp),
        T3["ref"])
    bed0 = sitk.Cast(warp(prior_src, "nearestNeighbor") > 0.5, sitk.sitkUInt8)
    bed = dilate_mm(bed0, 5.0)
    bed_id = dilate_mm(resample_to(sitk.Cast(prior_src, sitk.sitkUInt8), T3["ref"], nearest=True), 5.0)
    b, bid = arr(bed).astype(bool), arr(bed_id).astype(bool)
    voi3 = arr(T3["voi"]).astype(bool)
    voi0w = arr(sitk.Cast(warp(T0["voi"], "nearestNeighbor") > 0.5, sitk.sitkUInt8)).astype(bool)
    r["reg_qc_voi_dice"] = dice(voi0w, voi3)            # warped T0 VOI vs T3 VOI (both reader boxes)
    r["bed_overlap_t3voi"] = float((b & voi3).sum() / b.sum()) if b.any() else 0.0
    r.update(kinetic_feats(voi3, T3["pe"], T3["ser"], "voi_T3"))
    ftv3 = arr(T3["ftv"]).astype(bool)
    vox3 = float(np.prod(T3["ref"].GetSpacing()) / 1000)
    r["bed_ml"], r["bed_identity_ml"] = float(b.sum() * vox3), float(bid.sum() * vox3)
    r["bed_resid_ftv_ml"] = float((ftv3 & b).sum() * vox3)
    r["bed_resid_frac_of_T0_ftv"] = r["bed_resid_ftv_ml"] / r["T0_ftv_ml"] if r["T0_ftv_ml"] else np.nan
    r["T3_ftv_frac_inside_bed"] = float((ftv3 & b).sum() / ftv3.sum()) if ftv3.any() else np.nan
    r["T3_ftv_frac_inside_bed_identity"] = float((ftv3 & bid).sum() / ftv3.sum()) if ftv3.any() else np.nan
    r.update(kinetic_feats(b, T3["pe"], T3["ser"], "bed_T3"))
    pe3_bed_hi = (T3["pe"] >= np.percentile(T3["pe"][T3["bg"]], 90)) if T3["bg"].any() else np.zeros_like(b)
    r["bed_T3_enh_frac"] = float((pe3_bed_hi & b).sum() / b.sum()) if b.any() else np.nan

    # nnU-Net T0 / T3
    if seg is not None:
        for tp, d in (("T0", T0), ("T3", T3)):
            t = time.time()
            m, k = seg(d["dce"], nn_key(pid))
            r[f"nn_{tp}_sec"], r["nn_fold"] = round(time.time() - t, 1), k
            ma = arr(m).astype(bool)
            r[f"nn_{tp}_ml"] = volume_ml(m)
            r[f"nn_{tp}_dice_vs_ftv"] = dice(ma, arr(d["ftv"]))
            r[f"nn_{tp}_frac_in_voi"] = float((ma & arr(d["voi"]).astype(bool)).sum() / ma.sum()) if ma.any() else np.nan
            if tp == "T0" and ex is not None:
                r["nn_T0_dice_vs_expert"] = dice(ma, arr(exp))
            if tp == "T3":
                r["nn_T3_frac_in_bed"] = float((ma & b).sum() / ma.sum()) if ma.any() else np.nan
                d["nn"] = m

    if stages is not None:  # 2D views of each step for the demo
        z3 = int(np.argwhere(b).mean(0)[0]) if b.any() else arr(T3["ref"]).shape[0] // 2
        p0 = arr(prior_src).astype(bool)
        z0 = int(np.argwhere(p0).mean(0)[0]) if p0.any() else arr(T0["ref"]).shape[0] // 2
        sl3 = lambda im: arr(im)[z3]  # noqa: E731
        stages.update({
            "t0_pre": arr(T0["dce"][0])[z0], "t0_early": arr(e(T0))[z0], "t0_late": arr(T0["dce"][-1])[z0],
            "t0_pe": T0["pe"][z0], "t0_ser": T0["ser"][z0], "t0_ftv": arr(T0["ftv"])[z0], "t0_prior": p0[z0],
            "t3_pre": sl3(T3["dce"][0]), "t3_early": sl3(e(T3)), "t3_late": sl3(T3["dce"][-1]),
            "t3_pe": T3["pe"][z3], "t3_ser": T3["ser"][z3], "t3_ftv": ftv3[z3],
            "t0_on_t3_unregistered": sl3(resample_to(e(T0), T3["ref"])), "t0_on_t3_registered": sl3(warp(e(T0))),
            "prior_unregistered": bid[z3], "bed0": arr(bed0).astype(bool)[z3], "bed": b[z3],
            "t3_nn": arr(T3["nn"]).astype(bool)[z3] if "nn" in T3 else np.zeros_like(b[z3]),
            "spacing_t0": np.array(T0["ref"].GetSpacing()), "spacing_t3": np.array(T3["ref"].GetSpacing()),
            "nphases": np.array([len(T0["dce"]), len(T3["dce"])])})

    # 96^3 crop at 1 mm around the bed centroid (fallback: T3 VOI centroid)
    reg_ok = b.any() and r["bed_overlap_t3voi"] > 0.2
    r["crop_center"] = "bed" if reg_ok else "t3_voi"
    src = b if reg_ok else voi3
    zc, yc, xc = np.argwhere(src).mean(0)
    center = T3["ref"].TransformContinuousIndexToPhysicalPoint((float(xc), float(yc), float(zc)))
    ph = lambda d, i: d["dce"][min(i, len(d["dce"]) - 1)]  # noqa: E731
    chans = {"t0_pre": warp(ph(T0, 0)), "t0_early": warp(ph(T0, 1)), "t0_late": warp(ph(T0, 99)),
             "t3_pre": ph(T3, 0), "t3_early": ph(T3, 1), "t3_late": ph(T3, 99)}
    masks = {"bed": bed, "bed_identity": bed_id, "ftv_t3": T3["ftv"], "voi_t3": T3["voi"],
             "ftv_t0w": sitk.Cast(warp(T0["ftv"], "nearestNeighbor") > 0.5, sitk.sitkUInt8)}
    if "nn" in T3:
        masks["nn_t3"] = T3["nn"]
    npz = {k: arr(crop_iso(v, center)).astype(np.float16) for k, v in chans.items()}
    npz.update({k: arr(crop_iso(sitk.Cast(v, sitk.sitkUInt8), center, nearest=True)).astype(np.uint8) for k, v in masks.items()})
    cp = OUT / "crops" / f"{pid}.npz"
    if not cp.exists() or os.environ.get("ANCHOR_OVERWRITE_CROPS") == "1":
        np.savez_compressed(cp, **npz)

    if qc:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        zs = int(np.argmax(npz["bed"].sum((1, 2)))) if npz["bed"].any() else CROP // 2
        fig, ax = plt.subplots(1, 2, figsize=(9, 4.5))
        ax[0].imshow(npz["t0_early"][zs].astype(float), cmap="gray"); ax[0].contour(npz["ftv_t0w"][zs], [0.5], colors="lime")
        ax[0].set_title(f"{pid} T0 (warped): FTV green")
        ax[1].imshow(npz["t3_early"][zs].astype(float), cmap="gray"); ax[1].contour(npz["bed"][zs], [0.5], colors="yellow")
        ax[1].contour(npz["ftv_t3"][zs], [0.5], colors="cyan")
        if "nn_t3" in npz:
            ax[1].contour(npz["nn_t3"][zs], [0.5], colors="red")
        ax[1].set_title("T3: bed yellow, FTV cyan, nnU-Net red")
        for a in ax:
            a.axis("off")
        fig.tight_layout(); fig.savefig(OUT / "qc" / f"{pid}.png", dpi=90); plt.close(fig)

    for f in list(reg["fwdtransforms"]) + list(reg["invtransforms"]):  # ANTs leaves ~85 MB of transforms in TMPDIR
        try:
            os.remove(f)
        except OSError:
            pass
    r["total_sec"] = round(time.time() - t_start, 1)
    return r


# --------------------------------------------------------------------- driver
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pids", default="")
    ap.add_argument("--chunk", type=int, default=6)
    ap.add_argument("--no-nnunet", action="store_true")
    ap.add_argument("--cohort", default="ispy2", choices=["ispy2", "ispy1", "nact"])
    ap.add_argument("--prior", default="expert", choices=["expert", "nnunet"],
                    help="tumour-bed prior: expert T0 mask (frozen) or nnU-Net T0 mask (automatic; use a separate ANCHOR_DERIVED)")
    ap.add_argument("--splits", default="", help="I-SPY 2 only: comma-separated split names to process (e.g. train,cal)")
    ap.add_argument("--demo-stages", action="store_true",
                    help="also save 2D views of each step to $ANCHOR_DERIVED/demo/<pid>.npz (use a separate ANCHOR_DERIVED)")
    a = ap.parse_args()
    if a.demo_stages:
        (OUT / "demo").mkdir(parents=True, exist_ok=True)
    for sub in ("features", "crops", "qc", "logs"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    from idc_index import IDCClient
    client = IDCClient()
    if a.cohort == "ispy2":
        split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
        if a.splits:
            split = split[split.split.isin(a.splits.split(","))]
        allp = sorted(split.patient_id.tolist())
        pids = [int(x) for x in a.pids.split(",")] if a.pids else allp[a.shard::a.nshards]
    elif a.cohort == "ispy1":  # I-SPY 1 external cohort: MRI1 (T0) + MRI4 (T3) with DCE and VOI FTV
        from anchor.io import ispy1
        tab = ispy1.series_table(client)
        tab = tab[tab.visit.isin([1, 4])].assign(tp=lambda t: t.visit.map({1: "T0", 4: "T3"}))
        ok = tab.pivot_table(index=["pid", "tp"], columns="kind", values="SeriesInstanceUID", aggfunc="first")
        ok = ok.dropna(subset=["dce", "ftv_voi"]).reset_index().groupby("pid").tp.nunique()
        allp = sorted(ok[ok == 2].index)
        pids = a.pids.split(",") if a.pids else allp[a.shard::a.nshards]
    else:  # Breast-MRI-NACT-Pilot (UCSF, same layout as I-SPY 1): first visit (T0) + last visit (pre-surgery, T3)
        from anchor.io import ispy1
        tab = ispy1.series_table(client, collection="breast_mri_nact_pilot")
        good = tab.pivot_table(index=["pid", "visit"], columns="kind", values="SeriesInstanceUID", aggfunc="first")
        good = good.dropna(subset=["dce", "ftv_voi"]).reset_index()
        last = good.groupby("pid").visit.max()
        first = good.groupby("pid").visit.min()
        keep = pd.DataFrame({"first": first, "last": last}).query("first == 1 and last > 1")
        tab = tab.merge(keep, left_on="pid", right_index=True)
        tab = tab[(tab.visit == tab["first"]) | (tab.visit == tab["last"])].assign(
            tp=lambda t: np.where(t.visit == t["first"], "T0", "T3")).drop(columns=["first", "last"])
        allp = sorted(keep.index)
        pids = a.pids.split(",") if a.pids else allp[a.shard::a.nshards]
    def done(p):
        fp = OUT / "features" / f"{p}.json"
        return fp.exists() and json.loads(fp.read_text()).get("feat_version", 1) >= 2
    pids = [p for p in pids if not done(p)]
    if a.limit:
        pids = pids[: a.limit]
    print(f"{a.cohort} shard {a.shard}/{a.nshards}: {len(pids)} patients to process", flush=True)

    if a.cohort == "ispy2":
        sel = series_table(client, pids)
        def run(pid, dl, qc, stages=None):
            s = sel[sel.pid == pid].set_index(["tp", "kind"])
            return process_patient(pid, lambda tp: load_tp_ispy2(dl, s, tp), seg, qc=qc, stages=stages, prior=a.prior)
    else:  # I-SPY 1 and NACT-Pilot share the UCSF loaders; expert masks need a y-flip in both (checked on 10 / 3 patients)
        sel = tab[tab.pid.isin(pids)]
        def load_tp_ispy1(dl, s, tp):
            return ispy1.load_visit(dl, s.loc[tp]) | {"pe_u": None, "ser_u": None}
        def expert_ispy1(pid, ref):
            ep = EXPERT / (f"NACT_{pid.split('-')[-1]}.nii.gz" if a.cohort == "nact" else f"{pid}.nii.gz")
            return (ispy1.expert_on_grid(ep, ref, flips=(0, 1, 0)), "index(fy=1)") if ep.exists() else None
        def run(pid, dl, qc, stages=None):
            s = sel[sel.pid == pid].set_index(["tp", "kind"])
            return process_patient(pid, lambda tp: load_tp_ispy1(dl, s, tp), seg, qc=qc, expert=expert_ispy1,
                                   nn_key=(lambda p: f"NACT_{p.split('-')[-1]}") if a.cohort == "nact" else (lambda p: p),
                                   stages=stages, prior=a.prior)
    seg = None if a.no_nnunet else Segmenter()
    chunks = [pids[i:i + a.chunk] for i in range(0, len(pids), a.chunk)]
    shard_scr = SCR / f"shard{a.shard}"

    def download(chunk, dst):
        shutil.rmtree(dst, ignore_errors=True)  # never reuse partial files from killed jobs
        dst.mkdir(parents=True, exist_ok=True)
        uids = [u for x in sel[sel.pid.isin(chunk)].SeriesInstanceUID for u in str(x).split(";")]
        client.download_from_selection(seriesInstanceUID=uids, downloadDir=str(dst), dirTemplate="%SeriesInstanceUID",
                                       quiet=True, show_progress_bar=False,
                                       source_bucket_location=os.environ.get("ANCHOR_IDC_BUCKET", "gcs"))  # GCS ~3x faster from Ada

    nxt = None
    for ci, chunk in enumerate(chunks):
        dl = shard_scr / f"chunk{ci}"
        if nxt is None:
            download(chunk, dl)
        else:
            nxt.join()
        if ci + 1 < len(chunks):  # prefetch next chunk while processing this one
            nd = shard_scr / f"chunk{ci + 1}"
            nxt = threading.Thread(target=download, args=(chunks[ci + 1], nd)); nxt.start()
        for pid in chunk:
            try:
                n_qc = len(list((OUT / "qc").glob("*.png")))
                st = {} if a.demo_stages else None
                r = run(pid, dl, n_qc < 40, stages=st)
                (OUT / "features" / f"{pid}.json").write_text(json.dumps(r, default=float))
                if st:
                    np.savez_compressed(OUT / "demo" / f"{pid}.npz", **st)
                print(f"ok {pid} {r['total_sec']}s", flush=True)
                del r
                gc.collect()
            except Exception as e:
                (OUT / "logs" / f"{pid}.err").write_text(traceback.format_exc())
                print(f"ERR {pid} {type(e).__name__}: {str(e)[:150]}", flush=True)
        shutil.rmtree(dl, ignore_errors=True)
    print("shard done", flush=True)


if __name__ == "__main__":
    main()
