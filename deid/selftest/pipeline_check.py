import sys, hashlib, warnings, glob
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np, pydicom, SimpleITK as sitk
sys.path.insert(0, "src")
from anchor.io.volser import read_mr_series
raw, out = Path(sys.argv[1]), Path(sys.argv[2])
def dce_dirs(root):
    d = {}
    for f in root.rglob("*.dcm"):
        d.setdefault(f.parent, None)
    res = []
    for p in d:
        ds = pydicom.dcmread(next(p.glob("*.dcm")), stop_before_pixels=True)
        if str(ds.SeriesDescription) == "Dynamic-3dfgre":
            res.append(p)
    return res
def sig(imgs):
    return [(hashlib.md5(sitk.GetArrayFromImage(i).tobytes()).hexdigest(), i.GetSize(), tuple(round(x, 4) for x in i.GetSpacing()), tuple(round(x, 3) for x in i.GetOrigin()), tuple(round(x, 4) for x in i.GetDirection())) for i in imgs]
R = {tuple(map(str, [len(s), s[0][0]])): s for s in (sig(read_mr_series(p)) for p in dce_dirs(raw))}
O = {tuple(map(str, [len(s), s[0][0]])): s for s in (sig(read_mr_series(p)) for p in dce_dirs(out))}
print("DCE series raw:", len(R), "anonymized:", len(O))
same = sum(1 for k, s in R.items() if k in O and O[k] == s)
print("DCE series whose phases, voxel values, size, spacing, origin and orientation are identical after de-identification:", same, "/", len(R))
print("phases per series:", sorted(len(s) for s in R.values()))
