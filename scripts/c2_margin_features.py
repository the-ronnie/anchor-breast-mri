"""C2: tumour-bed features for different bed margins, recomputed from the frozen 96^3 x 1 mm crops (CPU).

The frozen bed is the warped expert T0 mask dilated 5 mm. In the 1 mm crop it is shrunk / grown with exact Euclidean
distance transforms: margin m < 5 -> keep voxels deeper than (5 - m) mm inside the bed (approximates the m-mm bed;
m = 0 is the morphological closing of the warped mask), m > 5 -> add voxels within (m - 5) mm outside it.
Per margin: bed volume, residual T3 FTV in the bed (mL and fraction of T0 FTV), PE mean / p95, SER mean, washout
fraction in the bed, share of T3 FTV (inside the crop) that lies in the bed. Same PE / SER definitions as the crops'
radiomics (anchor.features.radiomics_lite.maps).
Run on Ada (CPU job, from ~/anchor):  python scripts/c2_margin_features.py  -> data/derived*/margin_features.csv
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.features.radiomics_lite import maps  # noqa: E402

MARGINS = (0, 3, 5, 10)
COHORTS = ("derived", "derived_ispy1", "derived_nact")


def bed_at(bed, m):
    if m == 5:
        return bed
    if m < 5:
        return ndimage.distance_transform_edt(bed) > (5 - m)
    return ndimage.distance_transform_edt(~bed) <= (m - 5)


def patient(args):
    cohort, path = args
    try:
        z = np.load(path)
        stem = Path(path).stem
        pid = int(stem) if stem.isdigit() else stem
        t0_ftv = json.loads((ROOT / "data" / cohort / "features" / f"{stem}.json").read_text())["T0_ftv_ml"]
        mp = maps(z["t3_pre"], z["t3_early"], z["t3_late"])
        bed0 = z["bed"].astype(bool)
        ftv = z["ftv_t3"].astype(bool)
        out = {"patient_id": pid}
        for m in MARGINS:
            b = bed_at(bed0, m)
            r = (ftv & b).sum() / 1000.0
            pe, ser = mp["pe"][b], mp["ser"][b]
            out |= {f"m{m}_bed_ml": b.sum() / 1000.0, f"m{m}_bed_resid_ftv_ml": r,
                    f"m{m}_bed_resid_frac_of_T0_ftv": r / t0_ftv if t0_ftv else np.nan,
                    f"m{m}_bed_T3_pe_mean": float(pe.mean()) if b.any() else np.nan,
                    f"m{m}_bed_T3_pe_p95": float(np.percentile(pe, 95)) if b.any() else np.nan,
                    f"m{m}_bed_T3_ser_mean": float(ser.mean()) if b.any() else np.nan,
                    f"m{m}_bed_T3_washout": float((ser > 1.1).mean()) if b.any() else np.nan,
                    f"m{m}_T3_ftv_frac_inside_bed": float((ftv & b).sum() / ftv.sum()) if ftv.any() else np.nan}
        return out
    except Exception as e:  # keep going
        print("ERR", path, e, flush=True)
        return None


def main():
    jobs = [(c, p) for c in COHORTS for p in sorted((ROOT / "data" / c / "crops").glob("*.npz"))]
    with Pool(int(os.environ.get("ANCHOR_NPROC", "4"))) as pool:
        res = pool.map(patient, jobs, chunksize=4)
    for c in COHORTS:
        rows = [r for (cc, _), r in zip(jobs, res) if cc == c and r is not None]
        pd.DataFrame(rows).to_csv(ROOT / "data" / c / "margin_features.csv", index=False)
        print(c, len(rows), flush=True)


if __name__ == "__main__":
    main()
