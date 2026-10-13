"""Print DICOM timing tags of the I-SPY 1 DCE series (MRI1) for given patients, to fix phase grouping."""
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pydicom
from idc_index import IDCClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from anchor.io import ispy1  # noqa: E402

c = IDCClient()
tab = ispy1.series_table(c, sys.argv[1:])
for pid in sys.argv[1:]:
    for v in (1, 4):
        r = tab[(tab.pid == pid) & (tab.visit == v) & (tab.kind == "dce")].iloc[0]
        dl = Path(f"/scratch/{os.environ['USER']}/anchor/tags/{pid}_v{v}")
        c.download_from_selection(seriesInstanceUID=[r.SeriesInstanceUID], downloadDir=str(dl), dirTemplate="%SeriesInstanceUID",
                                  quiet=True, show_progress_bar=False, source_bucket_location="gcs")
        ds = [pydicom.dcmread(str(f), stop_before_pixels=True) for f in sorted((dl / r.SeriesInstanceUID).glob("*"))]
        pos = Counter(tuple(np.round(np.array(d.ImagePositionPatient, float), 1)) for d in ds)
        g = lambda t: Counter(str(getattr(d, t, None)) for d in ds)  # noqa: E731
        print(f"{pid} v{v} '{r.SeriesDescription}' n={len(ds)} unique_pos={len(pos)} per_pos={sorted(set(pos.values()))}")
        for t in ("TemporalPositionIdentifier", "NumberOfTemporalPositions", "TriggerTime", "AcquisitionTime",
                  "ContentTime", "AcquisitionNumber", "TemporalPositionIndex", "SliceLocation", "EchoNumbers", "ImageType"):
            cnt = g(t)
            print(f"   {t}: n_unique={len(cnt)} {list(cnt.items())[:4]}")
        ins = sorted(int(d.InstanceNumber) for d in ds)
        print(f"   InstanceNumber {ins[0]}..{ins[-1]}  Rows/Cols {ds[0].Rows}x{ds[0].Columns}  orient={[round(float(x),2) for x in ds[0].ImageOrientationPatient]}", flush=True)
