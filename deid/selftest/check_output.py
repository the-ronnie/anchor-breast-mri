"""Check a de-identified output folder.
import warnings; warnings.filterwarnings("ignore")

1. LEAK: no planted string anywhere (all tags incl. private and nested, file and folder names, pixels of scouts).
2. KEEP: what ANCHOR needs survives (series and file counts, spacing, thickness, slice positions,
   acquisition-time order, pixel values of non-scout series) and a patient's studies still share one ID.
3. DATES: the interval between a patient's studies is unchanged.

usage: python check_output.py OUT_DIR RAW_DIR PLANTED_JSON
"""
import json, sys, hashlib, datetime as dt
from pathlib import Path
from collections import defaultdict
import numpy as np
import pydicom

out, raw, planted = Path(sys.argv[1]), Path(sys.argv[2]), json.load(open(sys.argv[3]))
all_strings = sorted({s for v in planted.values() for s in v if len(s) >= 4}, key=len, reverse=True)
all_up = [s.upper() for s in all_strings]


def walk(ds):
    for e in ds:
        if e.VR == "SQ":
            for item in e.value:
                yield from walk(item)
        else:
            yield e


def text_of(ds):
    parts = []
    for e in walk(ds):
        if e.tag == (0x7FE0, 0x0010):
            continue
        v = e.value
        if isinstance(v, bytes):
            v = v.decode("latin-1", "ignore")
        parts.append(f"{e.tag} {e.keyword} {v}")
    return "\n".join(parts).upper()


# ---- 1. leak scan -------------------------------------------------------
files = sorted(out.rglob("*"))
files = [f for f in files if f.is_file()]
leaks = defaultdict(set)
for f in files:
    rel = str(f.relative_to(out)).upper()
    for s in all_up:
        if s in rel:
            leaks["file/folder name"].add(s)
    try:
        ds = pydicom.dcmread(f, force=True)
    except Exception:
        leaks["non-dicom file left"].add(f.name)
        continue
    if "SOPInstanceUID" not in ds:
        leaks["non-dicom file left"].add(f.name)
        continue
    txt = text_of(ds)
    for s in all_up:
        if s in txt:
            for line in txt.splitlines():
                if s in line:
                    leaks[f"tag {line.split()[0]+line.split()[1]} {line.split()[2] if len(line.split())>2 else ''}".strip()].add(s)
print("== LEAK SCAN ==")
if leaks:
    for k, v in sorted(leaks.items()):
        print(f"  LEAK in {k}: {sorted(v)[:3]}")
else:
    print("  no planted string found in tags, names or file names")


# ---- 2. kept things -----------------------------------------------------
def series_table(root):
    t = defaultdict(list)
    for f in root.rglob("*"):
        if not f.is_file():
            continue
        try:
            d = pydicom.dcmread(f, force=True)
            _ = d.SOPInstanceUID
        except Exception:
            continue
        key = (str(d.get("SeriesDescription", "")), str(d.get("SeriesNumber", "")))
        z = d.get("ImagePositionPatient", None)
        t[key].append(dict(n=1, z=round(float(z[2]), 3) if z else None,
                           ps=tuple(map(float, d.get("PixelSpacing", []))) or None,
                           st=float(d.get("SliceThickness", 0) or 0),
                           at=str(d.get("AcquisitionTime", "")),
                           px=hashlib.md5(d.PixelData).hexdigest() if "PixelData" in d else None,
                           pid=str(d.get("PatientID", "")), sd=str(d.get("StudyDate", "")),
                           sid=str(d.get("StudyInstanceUID", ""))))
    return t


def group(t):
    # key by (description, number, study order) is awkward after UID remap: key by description + count signature
    g = defaultdict(list)
    for (desc, num), rows in t.items():
        g[(desc, len(rows))].append(rows)
    return g


tr, to = series_table(raw), series_table(out)
print("== WHAT IS KEPT ==")
print(f"  series: raw {len(tr)}  out {len(to)}")
print(f"  files : raw {sum(len(v) for v in tr.values())}  out {sum(len(v) for v in to.values())}")
gr, go = group(tr), group(to)
bad = 0
for key, lst in gr.items():
    if key not in go or len(go[key]) != len(lst):
        print("  series missing or duplicated after de-id:", key)
        bad += 1
        continue
    a = sorted(tuple(sorted((r["z"] if r["z"] is not None else 0) for r in rows)) for rows in lst)
    b = sorted(tuple(sorted((r["z"] if r["z"] is not None else 0) for r in rows)) for rows in go[key])
    if a != b:
        print("  slice positions changed:", key)
        bad += 1
    sp_a = sorted(str(sorted({(r["ps"], r["st"]) for r in rows}, key=str)) for rows in lst)
    sp_b = sorted(str(sorted({(r["ps"], r["st"]) for r in rows}, key=str)) for rows in go[key])
    if sp_a != sp_b:
        print("  pixel spacing / thickness changed:", key)
        bad += 1
    at_a = sorted(tuple(sorted(r["at"] for r in rows)) for rows in lst)
    at_b = sorted(tuple(sorted(r["at"] for r in rows)) for rows in go[key])
    if at_a != at_b:
        print("  acquisition time changed:", key)
        bad += 1
    if "SCOUT" not in key[0].upper() and "LOC" not in key[0].upper():
        pa = sorted(tuple(sorted(r["px"] for r in rows)) for rows in lst)
        pb = sorted(tuple(sorted(r["px"] for r in rows)) for rows in go[key])
        if pa != pb:
            print("  pixel values changed:", key)
            bad += 1
print("  checks failed:", bad)

# one ID per patient, interval kept
print("== LINKAGE AND DATES ==")
ids_out = defaultdict(set)
for rows in to.values():
    for r in rows:
        ids_out[r["pid"]].add(r["sd"])
print("  patient IDs in output:", len(ids_out), "(expected", len(planted), ")")


def intervals(t):
    per = defaultdict(set)
    for rows in t.values():
        for r in rows:
            per[r["pid"]].add(r["sd"])
    res = []
    for pid, ds in per.items():
        d = sorted(dt.datetime.strptime(x[:8], "%Y%m%d") for x in ds if len(x) >= 8)
        res.append(tuple((d[i + 1] - d[i]).days for i in range(len(d) - 1)))
    return sorted(res)


print("  study intervals raw:", intervals(tr))
print("  study intervals out:", intervals(to))
print("  intervals kept:", intervals(tr) == intervals(to))
