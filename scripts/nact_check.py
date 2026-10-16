"""NACT-Pilot pilot check (laptop or Ada): download first + last visits for a few patients, run the I-SPY 1 loader,
compare our FTV with the clinical sheet's volume, and find the index-space flip that aligns the MAMA-MIA expert T0
mask with the UCSF T0 FTV. Usage: python scripts/nact_check.py DOWNLOAD_DIR UCSF-BR-01 UCSF-BR-02 ..."""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import SimpleITK as sitk

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.io import ispy1  # noqa: E402
from anchor.io.volser import volume_ml  # noqa: E402


def dice(a, b):
    s = a.sum() + b.sum()
    return 2 * (a & b).sum() / s if s else np.nan


def main():
    from idc_index import IDCClient
    dl, pids = Path(sys.argv[1]), sys.argv[2:]
    c = IDCClient()
    tab = ispy1.series_table(c, pids, collection="breast_mri_nact_pilot")
    clin = pd.read_excel(ROOT / "data/locked/SharedClinicalAndRFS.xls", sheet_name="Clinical and DFS Data")
    for pid in pids:
        t = tab[tab.pid == pid]
        last = int(t[t.kind == "dce"].visit.max())
        sel = t[t.visit.isin([1, last])]
        uids = [u for x in sel.SeriesInstanceUID for u in str(x).split(";")]
        c.download_from_selection(seriesInstanceUID=uids, downloadDir=str(dl), dirTemplate="%SeriesInstanceUID", quiet=True,
                                  show_progress_bar=False)
        row = clin[clin["Patient ID"].astype(str).str.replace("_", "-") == pid]
        for v in (1, last):
            s = sel[sel.visit == v].set_index("kind")
            d = ispy1.load_visit(dl, s)
            ftv = sitk.GetArrayFromImage(d["ftv"]).astype(bool)
            ref_vol = row[f"volume_{min(v, 4)}"].iloc[0] if len(row) else np.nan
            print(f"{pid} visit {v}/{last}: {len(d['dce'])} phases, size {d['ref'].GetSize()}, FTV {volume_ml(d['ftv']):.2f} mL "
                  f"(sheet volume_{v}: {ref_vol}), VOI {volume_ml(d['voi']):.1f} mL")
            if v == 1:
                ep = ROOT / f"data/mamamia_share/segmentations_expert/NACT_{pid.split('-')[-1]}.nii.gz"
                if not ep.exists():
                    print("   no expert mask"); continue
                for flips in itertools.product((0, 1), repeat=3):
                    try:
                        e = sitk.GetArrayFromImage(ispy1.expert_on_grid(ep, d["ref"], flips)).astype(bool)
                    except ValueError as err:
                        print("   ", err); break
                    print(f"   expert flips (z,y,x)={flips}: {e.sum() * np.prod(d['ref'].GetSpacing()) / 1000:.2f} mL, "
                          f"Dice vs UCSF FTV {dice(e, ftv):.3f}")


if __name__ == "__main__":
    main()
