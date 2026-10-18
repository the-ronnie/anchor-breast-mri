"""Four-visit (T0 -> T1 -> T2 -> T3) longitudinal pipeline (FUTURE_WORK_REVIEW B1-B3).

Per I-SPY 2 patient, for every visit that has a VOLSER DCE + analysis mask (label-free; test patients included):
  per-visit features   T{k}_*            the frozen pipeline's FTV shape / kinetics / BPE / VOI features, same code
  change vs T0         pch{k}_*          percent change of the same keys (pch3_* = frozen pch_*)
  registration         reg{a}{b}_*       ANTs SyNRA, early phase, Mattes (frozen settings) between successive
                                         visits, plus each earlier visit directly to T3; warped-VOI Dice as QC
  tumour bed per visit bed{k}_*          expert T0 mask carried forward along the chain (0->1->2->3), dilated
                                         5 mm; bed3d_* = direct T0->T3 bed (the frozen definition)
  consecutive change   chg{a}{b}_*       after registering visit a onto b: FTV Dice, persistence, new enhancement
                                         outside the old FTV, centroid shift, PE parametric response in the bed
  shrinkage pattern    pat{k}_*          FTV voxels relative to the original tumour (carried forward): radial
                                         position / original radius, convex-hull ratio, dispersion
  segmentation shift   nn_T1_*, nn_T2_*  MAMA-MIA nnU-Net (held-out fold) at the mid-treatment visits
  crop                 long/crops/<pid>.npz   64^3 at 1.5 mm in T3 space around the direct bed (same rule as the
                                         frozen 96^3 crop): v{k}_pre / v{k}_early / v{k}_late (fp16) for each visit,
                                         ftv_v{k} warped, bed (direct), bed_chain, voi_t3
Outputs go to $ANCHOR_DERIVED/long/{features,crops,qc,logs}; finished patients are skipped on rerun.

Run as shards:  python -m anchor.longitudinal --shard K --nshards N [--limit M] [--pids a,b,c] [--no-nnunet]
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import threading
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
import SimpleITK as sitk

from anchor.pipeline import (EXPERT, OUT, ROOT, SCR, Segmenter, arr, crop_iso, dice, dilate_mm, expert_ispy2,
                             from_ants, kinetic_feats, load_tp_ispy2, shape_feats, to_ants)
from anchor.io.volser import resample_iso, resample_to, volume_ml

VISITS = ("T0", "T1", "T2", "T3")
LONG = OUT / "long"
LCROP, LSP = 64, 1.5  # same 96 mm field of view as the frozen 96^3 x 1 mm crop
FEAT_VERSION = "long1"
PCH_KEYS = ("ftv_ml", "ftv_ld_mm", "ftv_sphericity", "ftv_lcc_ld_mm", "ftv_lcc_ml", "ftv_ncomp", "voi_ml",
            "bpe_mean", "ftv_pe_mean", "ftv_ser_mean", "ftv_washout")


# ------------------------------------------------------------------ per visit
def visit_maps(dce):
    """PE / SER exactly as in the frozen pipeline (first post-contrast vs pre; last phase for SER)."""
    p0, p1, pl = arr(dce[0]), arr(dce[min(1, len(dce) - 1)]), arr(dce[-1])
    floor = max(float(np.percentile(p0, 99)) * 0.05, 1.0)
    pe = np.clip(100.0 * (p1 - p0) / np.maximum(p0, floor), -100, 1000).astype(np.float32)
    den = pl - p0
    ser = np.clip(np.nan_to_num((p1 - p0) / np.where(np.abs(den) < floor * 0.1, np.nan, den)), 0, 3).astype(np.float32)
    return pe, ser


def visit_features(tp, L, r):
    """Frozen per-timepoint features for one visit; returns the compact visit record kept in memory."""
    dce = L["dce"]
    pe, ser = visit_maps(dce)
    r[f"{tp}_nphases"], r[f"{tp}_variant"] = len(dce), L["variant"]
    r[f"{tp}_spacing"] = [round(x, 3) for x in L["ref"].GetSpacing()]
    r.update(shape_feats(L["ftv"], f"{tp}_ftv"))
    r[f"{tp}_voi_ml"] = volume_ml(L["voi"])
    ftv_a, voi_a = arr(L["ftv"]).astype(bool), arr(L["voi"]).astype(bool)
    r.update(kinetic_feats(ftv_a, pe, ser, f"{tp}_ftv"))
    r.update(kinetic_feats(voi_a, pe, ser, f"voi_{tp}"))
    far = ~arr(dilate_mm(L["voi"], 10.0)).astype(bool)
    reg_bpe = L["bg"] & far
    vals = np.clip(pe[reg_bpe], 0, 300) if reg_bpe.any() else np.array([np.nan])
    r[f"{tp}_bpe_mean"], r[f"{tp}_bpe_median"] = float(np.mean(vals)), float(np.median(vals))
    r[f"{tp}_bpe_frac_enh"] = float((vals > 20).mean()) if reg_bpe.any() else np.nan
    ph = lambda i: dce[min(i, len(dce) - 1)]  # noqa: E731
    return {"pre": ph(0), "early": ph(1), "late": ph(99), "ref": L["ref"], "ftv": L["ftv"], "voi": L["voi"],
            "pe": pe, "ser": ser, "bg": L["bg"]}


# ---------------------------------------------------------------- geometry
def phys(mask_im, max_pts=None, rng=None):
    """World coordinates (mm) of the voxels in a binary image; optionally a random subsample."""
    idx = np.argwhere(arr(mask_im).astype(bool))[:, ::-1].astype(float)  # (x, y, z) index order
    if max_pts and len(idx) > max_pts:
        idx = idx[(rng or np.random.default_rng(0)).choice(len(idx), max_pts, replace=False)]
    D = np.array(mask_im.GetDirection()).reshape(3, 3)
    return np.asarray(mask_im.GetOrigin()) + (idx * np.asarray(mask_im.GetSpacing())) @ D.T


def eq_radius_mm(mask_im):
    return float((3 * volume_ml(mask_im) * 1000 / (4 * np.pi)) ** (1 / 3))


def pattern_feats(ftv_im, prior_im, prefix):
    """Where the enhancing tissue sits relative to the original tumour (prior, carried into this visit's space)."""
    out = {f"{prefix}_{k}": np.nan for k in ("radial_mean", "radial_p90", "inside_r0", "hull_ratio", "disp")}
    pts, pri = phys(ftv_im, 20000), phys(prior_im, 20000)
    if len(pts) < 3 or len(pri) < 3:
        return out
    c0, r0 = pri.mean(0), max(eq_radius_mm(prior_im), 1e-3)
    d = np.linalg.norm(pts - c0, axis=1) / r0
    out[f"{prefix}_radial_mean"], out[f"{prefix}_radial_p90"] = float(d.mean()), float(np.percentile(d, 90))
    out[f"{prefix}_inside_r0"] = float((d <= 1).mean())
    out[f"{prefix}_disp"] = float(np.linalg.norm(pts - pts.mean(0), axis=1).mean() / max(eq_radius_mm(ftv_im), 1e-3))
    if len(pts) >= 10:
        try:
            from scipy.spatial import ConvexHull
            out[f"{prefix}_hull_ratio"] = float(volume_ml(ftv_im) * 1000 / ConvexHull(pts).volume)
        except Exception:  # coplanar / degenerate
            pass
    return out


# ------------------------------------------------------------ registration
class Reg:
    """ANTs SyNRA between two visits with the frozen settings; remembers its transform files for chaining."""

    def __init__(self, mov, fix):
        import ants
        t = time.time()
        big = max(np.prod(fix["early"].GetSize()), np.prod(mov["early"].GetSize())) > 10_000_000
        f = to_ants(resample_iso(fix["early"], 1.5) if big else fix["early"])
        m = to_ants(resample_iso(mov["early"], 1.5) if big else mov["early"])
        self.out = ants.registration(fixed=f, moving=m, type_of_transform="SyNRA", aff_metric="mattes",
                                     syn_metric="mattes", aff_sampling=32, syn_sampling=32)
        self.fwd, self.sec, self.res = list(self.out["fwdtransforms"]), round(time.time() - t, 1), "1.5mm" if big else "native"

    def files(self):
        return [p for k in ("fwdtransforms", "invtransforms") for p in self.out[k]]


def warp(im, chain, fix_ref, nearest=False):
    """Apply a list of Reg objects (first applied first) to `im`, resampled onto fix_ref's grid."""
    import ants
    tl = [p for g in reversed(chain) for p in g.fwd]  # ANTs applies the list from the end
    w = ants.apply_transforms(fixed=to_ants(fix_ref), moving=to_ants(sitk.Cast(im, sitk.sitkFloat32)),
                              transformlist=tl, interpolator="nearestNeighbor" if nearest else "linear")
    out = from_ants(w, fix_ref)
    return sitk.Cast(out > 0.5, sitk.sitkUInt8) if nearest else out


def centroid(mask_im):
    p = phys(mask_im, 50000)
    return p.mean(0) if len(p) else None


# ---------------------------------------------------------------- per patient
def process_patient(pid, load_tp, visits, seg, qc=False, expert=expert_ispy2, nn_key=lambda p: f"ISPY2_{p}"):
    t_start = time.time()
    r = {"pid": int(pid) if str(pid).isdigit() else pid, "feat_version": FEAT_VERSION, "visits": list(visits)}
    V, nn = {}, {}
    for tp in visits:
        L = load_tp(tp)
        if seg is not None and tp in ("T1", "T2"):
            t = time.time()
            m, k = seg(L["dce"], nn_key(pid))
            nn[tp] = m
            ma = arr(m).astype(bool)
            r[f"nn_{tp}_ml"], r[f"nn_{tp}_sec"], r["nn_fold"] = volume_ml(m), round(time.time() - t, 1), k
            r[f"nn_{tp}_dice_vs_ftv"] = dice(ma, arr(L["ftv"]))
            r[f"nn_{tp}_frac_in_voi"] = float((ma & arr(L["voi"]).astype(bool)).sum() / ma.sum()) if ma.any() else np.nan
        V[tp] = visit_features(tp, L, r)
        del L
        gc.collect()
    for tp in visits[1:]:
        for k in PCH_KEYS:
            a, b = r.get(f"T0_{k}"), r.get(f"{tp}_{k}")
            if a is not None and b is not None and np.isfinite(a) and np.isfinite(b):
                r[f"pch{tp[1]}_{k}"] = float(100 * (b - a) / a) if a else np.nan

    # prior = expert T0 mask (fallback T0 FTV), as in the frozen pipeline
    ex = expert(pid, V["T0"]["ref"])
    prior = ex[0] if ex is not None else V["T0"]["ftv"]
    r["expert_method"] = ex[1] if ex is not None else "missing->T0_FTV"
    r["prior_ml"], r["prior_eq_radius_mm"] = volume_ml(prior), eq_radius_mm(prior)
    r.update(pattern_feats(V["T0"]["ftv"], prior, "pat0"))

    # registrations: successive visits, plus every earlier visit directly to T3
    regs = []
    succ = {}
    for a, b in zip(visits[:-1], visits[1:]):
        g = Reg(V[a], V[b]); regs.append(g); succ[(a, b)] = g
    direct = {visits[-2]: succ[(visits[-2], "T3")]}
    for a in visits[:-2]:
        direct[a] = Reg(V[a], V["T3"]); regs.append(direct[a])
    pairs = list(succ.items()) + [((a, "T3"), g) for a, g in direct.items() if (a, "T3") not in succ]
    for (a, b), g in pairs:
        key = f"reg{a[1]}{b[1]}"
        r[f"{key}_sec"], r[f"{key}_res"] = g.sec, g.res
        r[f"{key}_voi_dice"] = dice(arr(warp(V[a]["voi"], [g], V[b]["pre"], True)), arr(V[b]["voi"]))

    # chain transforms from T0 to each visit
    chain = {"T0": []}
    for a, b in zip(visits[:-1], visits[1:]):
        chain[b] = chain[a] + [succ[(a, b)]]
    T0_ftv_ml = r["T0_ftv_ml"]
    beds = {}
    for tp in visits:
        v = V[tp]
        prior_k = prior if tp == "T0" else warp(prior, chain[tp], v["pre"], True)
        bed = dilate_mm(prior_k, 5.0)
        beds[tp] = bed
        b = arr(bed).astype(bool)
        ftv = arr(v["ftv"]).astype(bool)
        vox = float(np.prod(v["ref"].GetSpacing()) / 1000)
        n = tp[1]
        r[f"bed{n}_ml"] = float(b.sum() * vox)
        r[f"bed{n}_resid_ftv_ml"] = float((ftv & b).sum() * vox)
        r[f"bed{n}_resid_frac_of_T0_ftv"] = r[f"bed{n}_resid_ftv_ml"] / T0_ftv_ml if T0_ftv_ml else np.nan
        r[f"T{n}_ftv_frac_inside_bed{n}"] = float((ftv & b).sum() / ftv.sum()) if ftv.any() else np.nan
        r[f"bed{n}_overlap_voi"] = float((b & arr(v["voi"]).astype(bool)).sum() / b.sum()) if b.any() else 0.0
        r.update(kinetic_feats(b, v["pe"], v["ser"], f"bed{n}"))
        if tp != "T0":
            r.update(pattern_feats(v["ftv"], prior_k, f"pat{n}"))
        if tp in nn:
            ma = arr(nn[tp]).astype(bool)
            r[f"nn_{tp}_frac_in_bed"] = float((ma & b).sum() / ma.sum()) if ma.any() else np.nan

    # direct T0 -> T3 bed (frozen definition) when the chain has intermediate visits
    bed3d = beds["T3"] if len(chain["T3"]) == 1 else dilate_mm(warp(prior, [direct["T0"]], V["T3"]["pre"], True), 5.0)
    b3d, ftv3 = arr(bed3d).astype(bool), arr(V["T3"]["ftv"]).astype(bool)
    vox3 = float(np.prod(V["T3"]["ref"].GetSpacing()) / 1000)
    r["bed3d_ml"], r["bed3d_resid_ftv_ml"] = float(b3d.sum() * vox3), float((ftv3 & b3d).sum() * vox3)
    r["bed3d_dice_vs_chain"] = dice(b3d, arr(beds["T3"]))

    # consecutive change between successive visits (registered a -> b)
    for (a, b), g in succ.items():
        key = f"chg{a[1]}{b[1]}"
        fa = warp(V[a]["ftv"], [g], V[b]["pre"], True)
        fa_a, fb_a = arr(fa).astype(bool), arr(V[b]["ftv"]).astype(bool)
        r[f"{key}_dice"] = dice(fa_a, fb_a)
        r[f"{key}_persist"] = float((fa_a & fb_a).sum() / fb_a.sum()) if fb_a.any() else np.nan
        near = arr(dilate_mm(fa, 5.0)).astype(bool)
        r[f"{key}_new_frac"] = float((fb_a & ~near).sum() / fb_a.sum()) if fb_a.any() else np.nan
        ca, cb = centroid(fa), centroid(V[b]["ftv"])
        r[f"{key}_centroid_mm"] = float(np.linalg.norm(ca - cb)) if ca is not None and cb is not None else np.nan
        pe_a = arr(warp(like_float(V[a]["pe"], V[a]["ref"]), [g], V[b]["pre"]))
        bb = arr(beds[b]).astype(bool)
        if bb.any():
            dpe = V[b]["pe"][bb] - pe_a[bb]
            r[f"{key}_prm_up"], r[f"{key}_prm_down"] = float((dpe > 30).mean()), float((dpe < -30).mean())
            r[f"{key}_dpe_mean"] = float(dpe.mean())

    # 64^3 x 1.5 mm crop in T3 space around the direct bed (fallback: T3 VOI), as in the frozen pipeline
    voi3 = arr(V["T3"]["voi"]).astype(bool)
    reg_ok = b3d.any() and float((b3d & voi3).sum() / b3d.sum()) > 0.2
    r["crop_center"] = "bed" if reg_ok else "t3_voi"
    zc, yc, xc = np.argwhere(b3d if reg_ok else voi3).mean(0)
    center = V["T3"]["ref"].TransformContinuousIndexToPhysicalPoint((float(xc), float(yc), float(zc)))
    ref3 = V["T3"]["pre"]
    npz = {}
    for tp in visits:
        tl = [] if tp == "T3" else [direct[tp]]
        for ch in ("pre", "early", "late"):
            im = V[tp][ch] if tp == "T3" else warp(V[tp][ch], tl, ref3)
            npz[f"v{tp[1]}_{ch}"] = arr(crop_iso(im, center, LCROP, LSP)).astype(np.float16)
        fm = V[tp]["ftv"] if tp == "T3" else warp(V[tp]["ftv"], tl, ref3, True)
        npz[f"ftv_v{tp[1]}"] = arr(crop_iso(sitk.Cast(fm, sitk.sitkUInt8), center, LCROP, LSP, nearest=True)).astype(np.uint8)
    for k, m in (("bed", bed3d), ("bed_chain", beds["T3"]), ("voi_t3", V["T3"]["voi"])):
        npz[k] = arr(crop_iso(sitk.Cast(m, sitk.sitkUInt8), center, LCROP, LSP, nearest=True)).astype(np.uint8)
    np.savez_compressed(LONG / "crops" / f"{pid}.npz", **npz)

    if qc:
        save_qc(pid, npz, visits)
    for g in regs:  # ANTs leaves its transforms in /tmp
        for p in g.files():
            try:
                os.remove(p)
            except OSError:
                pass
    r["total_sec"] = round(time.time() - t_start, 1)
    return r


def like_float(a, ref):
    im = sitk.GetImageFromArray(np.ascontiguousarray(a.astype(np.float32)))
    im.CopyInformation(ref)
    return im


def save_qc(pid, npz, visits):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    zs = int(np.argmax(npz["bed"].sum((1, 2)))) if npz["bed"].any() else LCROP // 2
    fig, ax = plt.subplots(1, len(visits), figsize=(3.2 * len(visits), 3.4))
    for a, tp in zip(np.atleast_1d(ax), visits):
        n = tp[1]
        a.imshow(npz[f"v{n}_early"][zs].astype(float), cmap="gray")
        a.contour(npz["bed"][zs], [0.5], colors="yellow", linewidths=0.8)
        if npz[f"ftv_v{n}"][zs].any():
            a.contour(npz[f"ftv_v{n}"][zs], [0.5], colors="cyan", linewidths=0.8)
        a.set_title(f"{pid} {tp} (in T3 space)", fontsize=8); a.axis("off")
    fig.suptitle("early phase; FTV cyan, direct T0->T3 bed yellow", fontsize=8)
    fig.tight_layout(); fig.savefig(LONG / "qc" / f"{pid}.png", dpi=90); plt.close(fig)


# --------------------------------------------------------------------- driver
def series_table(client, pids):
    ids = ",".join(str(int(p)) for p in pids)
    d = client.sql_query(f"""
      SELECT CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) pid, StudyDescription, SeriesDescription,
             SeriesInstanceUID, series_size_MB
      FROM index WHERE collection_id IN ('ispy2','acrin_6698') AND SeriesDescription LIKE '%VOLSER%'
        AND CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) IN ({ids})""")
    d["tp"] = d.StudyDescription.str[-2:]
    d["kind"] = d.SeriesDescription.str.extract(r"(original DCE|Analysis Mask)$")[0]
    d["uni"] = d.SeriesDescription.str.contains("uni-lateral")
    d = d[d.tp.isin(VISITS)].dropna(subset=["kind"])
    return d.sort_values("uni", ascending=False).drop_duplicates(["pid", "tp", "kind"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pids", default="")
    ap.add_argument("--chunk", type=int, default=4)
    ap.add_argument("--no-nnunet", action="store_true")
    ap.add_argument("--cohort", default="ispy2", choices=["ispy2", "ispy1", "nact"])
    a = ap.parse_args()
    for sub in ("features", "crops", "qc", "logs"):
        (LONG / sub).mkdir(parents=True, exist_ok=True)
    from idc_index import IDCClient
    client = IDCClient()
    if a.cohort == "ispy2":
        split = pd.read_csv(ROOT / "splits/ispy2_split_v1.csv")
        allp = sorted(split.patient_id.tolist())
        pids = [int(x) for x in a.pids.split(",")] if a.pids else allp[a.shard::a.nshards]
    elif a.cohort == "ispy1":  # MRI visits 1..4 by StudyDate -> T0..T3, same eligibility as the frozen pipeline (T0 and T3)
        from anchor.io import ispy1
        tab = ispy1.series_table(client)
        tab = tab[tab.visit.isin([1, 2, 3, 4])].assign(tp=lambda t: t.visit.map({1: "T0", 2: "T1", 3: "T2", 4: "T3"}))
        ok = tab[tab.kind.isin(["dce", "ftv_voi"])].pivot_table(index=["pid", "tp"], columns="kind",
                                                                 values="SeriesInstanceUID", aggfunc="first")
        ok = ok.dropna(subset=["dce", "ftv_voi"]).reset_index()
        allp = sorted(set(ok[ok.tp == "T0"].pid) & set(ok[ok.tp == "T3"].pid))
        pids = a.pids.split(",") if a.pids else allp[a.shard::a.nshards]
    if a.cohort == "nact":  # NACT-Pilot (UCSF, I-SPY 1 layout): 2-4 visits; T0 = visit 1, T3 = last visit (frozen definition)
        from anchor.io import ispy1
        tab = ispy1.series_table(client, collection="breast_mri_nact_pilot")
        good = tab[tab.kind.isin(["dce", "ftv_voi"])].pivot_table(index=["pid", "visit"], columns="kind",
                                                                 values="SeriesInstanceUID", aggfunc="first")
        good = good.dropna(subset=["dce", "ftv_voi"]).reset_index()
        d = client.index[client.index.collection_id == "breast_mri_nact_pilot"]
        st = d.groupby(["PatientID", "StudyInstanceUID"]).StudyDate.first().dropna().reset_index()
        st["visit"] = st.groupby("PatientID").StudyDate.rank(method="first").astype(int)  # as in series_table
        st["date"] = pd.to_datetime(st.StudyDate)
        date = st.set_index(["PatientID", "visit"]).date
        tpmap = {}
        for pid, g in good.groupby("pid"):
            v = sorted(g.visit)
            if v[0] != 1 or len(v) < 2:
                continue
            d0, d3 = date[(pid, v[0])], date[(pid, v[-1])]
            tpmap[(pid, v[0])], tpmap[(pid, v[-1])] = "T0", "T3"
            # middle visits by timing (I-SPY schedule: T1 ~ 0.1-0.15, T2 ~ 0.5-0.6 of the T0 -> T3 interval)
            slot = {}
            for x in v[1:-1]:
                f = (date[(pid, x)] - d0) / (d3 - d0) if d3 > d0 else 0.5
                k, target = ("T1", 0.12) if f < 1 / 3 else ("T2", 0.55)
                if k not in slot or abs(f - target) < abs(slot[k][1] - target):
                    slot[k] = (x, f)
            for k, (x, _) in slot.items():
                tpmap[(pid, x)] = k
        tab = tab.assign(tp=[tpmap.get((p, v)) for p, v in zip(tab.pid, tab.visit)]).dropna(subset=["tp"])
        allp = sorted({p for p, _ in tpmap})
        pids = a.pids.split(",") if a.pids else allp[a.shard::a.nshards]
    pids = [p for p in pids if not (LONG / "features" / f"{p}.json").exists()]
    if a.limit:
        pids = pids[: a.limit]
    print(f"longitudinal shard {a.shard}/{a.nshards}: {len(pids)} patients to process", flush=True)
    sel = series_table(client, pids) if a.cohort == "ispy2" else tab[tab.pid.isin(pids)]
    seg = None if a.no_nnunet else Segmenter()
    chunks = [pids[i:i + a.chunk] for i in range(0, len(pids), a.chunk)]
    shard_scr = SCR / f"long{a.shard}"

    def download(chunk, dst):
        shutil.rmtree(dst, ignore_errors=True)  # never reuse partial files from killed jobs
        dst.mkdir(parents=True, exist_ok=True)
        uids = [u for x in sel[sel.pid.isin(chunk)].SeriesInstanceUID for u in str(x).split(";")]
        client.download_from_selection(seriesInstanceUID=uids, downloadDir=str(dst), dirTemplate="%SeriesInstanceUID",
                                       quiet=True, show_progress_bar=False,
                                       source_bucket_location=os.environ.get("ANCHOR_IDC_BUCKET", "gcs"))

    nxt = None
    for ci, chunk in enumerate(chunks):
        dl = shard_scr / f"chunk{ci}"
        if nxt is None:
            download(chunk, dl)
        else:
            nxt.join()
        if ci + 1 < len(chunks):  # prefetch the next chunk while processing this one
            nxt = threading.Thread(target=download, args=(chunks[ci + 1], shard_scr / f"chunk{ci + 1}")); nxt.start()
        for pid in chunk:
            try:
                s = sel[sel.pid == pid].set_index(["tp", "kind"])
                n_qc = len(list((LONG / "qc").glob("*.png")))
                if a.cohort == "ispy2":
                    visits = [tp for tp in VISITS if (tp, "original DCE") in s.index and (tp, "Analysis Mask") in s.index]
                    if visits[0] != "T0" or visits[-1] != "T3":
                        raise ValueError(f"needs T0 and T3, has {visits}")
                    r = process_patient(pid, lambda tp: load_tp_ispy2(dl, s, tp), visits, seg, qc=n_qc < 30)
                else:
                    from anchor.io import ispy1
                    visits = [tp for tp in VISITS if (tp, "dce") in s.index and (tp, "ftv_voi") in s.index]
                    if visits[0] != "T0" or visits[-1] != "T3":
                        raise ValueError(f"needs T0 and T3, has {visits}")

                    nact = a.cohort == "nact"
                    key = (lambda p: f"NACT_{p.split('-')[-1]}") if nact else (lambda p: p)

                    def expert_i1(p, ref):  # same y-flip as the frozen I-SPY 1 / NACT runs (checked on 10 / 3 patients)
                        ep = EXPERT / f"{key(p)}.nii.gz"
                        return (ispy1.expert_on_grid(ep, ref, flips=(0, 1, 0)), "index(fy=1)") if ep.exists() else None
                    r = process_patient(pid, lambda tp: ispy1.load_visit(dl, s.loc[tp]), visits, seg, qc=n_qc < 30,
                                        expert=expert_i1, nn_key=key)
                (LONG / "features" / f"{pid}.json").write_text(json.dumps(r, default=float))
                print(f"ok {pid} {''.join(v[1] for v in visits)} {r['total_sec']}s", flush=True)
                del r
            except Exception as e:
                (LONG / "logs" / f"{pid}.err").write_text(traceback.format_exc())
                print(f"ERR {pid} {type(e).__name__}: {str(e)[:150]}", flush=True)
            gc.collect()
        shutil.rmtree(dl, ignore_errors=True)
    print("shard done", flush=True)


if __name__ == "__main__":
    main()
