"""Make a synthetic 'hospital export' from public, already de-identified DICOM.

Adds fake identifiers in the places real exports hide them, so a de-identification
tool has something to remove: standard tags, free-text tags, a private tag, file and
folder names, and text burned into the pixels of one series. Writes the planted strings
to planted.json so the output can be scanned for leftovers.

usage: python make_fake_phi.py RAW_DIR OUT_DIR
"""
import json, sys, shutil, datetime as dt
from pathlib import Path
import numpy as np
import pydicom
from pydicom.tag import Tag
from PIL import Image, ImageDraw, ImageFont

raw, out = Path(sys.argv[1]), Path(sys.argv[2])
if out.exists():
    shutil.rmtree(out)

PEOPLE = {
    "ISPY1_1001": dict(name="SHARMA^ANITA^DEVI", pid="MNJ-2023-04417", dob="19710312", shift=14500,
                       phone="9876543210", addr="12 Banjara Hills Hyderabad", doctor="REDDY^RAJESH", tech="KUMAR^SURESH"),
    "ISPY1_1002": dict(name="KHAN^FATIMA", pid="MNJ-2023-05102", dob="19760920", shift=14610,
                       phone="9123456780", addr="45 Secunderabad Road Hyderabad", doctor="RAO^LAKSHMI", tech="SINGH^AJAY"),
}
INST = "MNJ INSTITUTE OF ONCOLOGY"
planted = {}


def shift_date(s, days):
    s = str(s)
    if len(s) < 8:
        return s
    d = dt.datetime.strptime(s[:8], "%Y%m%d") + dt.timedelta(days=days)
    return d.strftime("%Y%m%d") + s[8:]


for pdir in sorted(raw.iterdir()):
    P = PEOPLE[pdir.name]
    last = P["name"].split("^")[0]
    planted[pdir.name] = [P["name"], P["name"].replace("^", " "), last, P["pid"], P["dob"], P["phone"], P["addr"],
                          P["doctor"].split("^")[0], P["tech"].split("^")[0], INST, "Banjara", "Secunderabad"]
    acc_n = 0
    for sdir in sorted(pdir.iterdir()):
        acc_n += 1
        acc = f"MNJ{P['pid'][-5:]}{acc_n}"
        planted[pdir.name].append(acc)
        for series in sorted(sdir.iterdir()):
            files = sorted(series.glob("*.dcm"))
            if not files:
                continue
            first = pydicom.dcmread(files[0], stop_before_pixels=True)
            is_scout = "SCOUT" in str(first.get("SeriesDescription", "")).upper() or "LOC" in str(first.get("SeriesDescription", "")).upper()
            dest = out / f"{last}_{P['pid']}" / f"Study_{acc}" / series.name[-8:]
            dest.mkdir(parents=True)
            for i, f in enumerate(files):
                d = pydicom.dcmread(f)
                d.PatientName = P["name"]
                d.PatientID = P["pid"]
                d.PatientBirthDate = P["dob"]
                d.OtherPatientIDs = P["pid"] + "-OLD"
                d.PatientAddress = P["addr"]
                d.PatientTelephoneNumbers = P["phone"]
                d.InstitutionName = INST
                d.InstitutionAddress = "Red Hills, Hyderabad, Banjara"
                d.ReferringPhysicianName = P["doctor"]
                d.PerformingPhysicianName = P["doctor"]
                d.OperatorsName = P["tech"]
                d.StationName = "MNJ-MR1"
                d.AccessionNumber = acc
                d.StudyDescription = f"MRI BREAST {last} {P['pid']}"
                d.RequestedProcedureDescription = f"Post chemo MRI for {P['name'].replace('^', ' ')}"
                d.ImageComments = f"Patient {last} seen by Dr {P['doctor'].split('^')[0]}"
                d.add_new(Tag(0x0009, 0x0010), "LO", "MNJ PRIVATE")
                d.add_new(Tag(0x0009, 0x1001), "LO", f"{P['name']} {P['pid']}")
                for kw in ["StudyDate", "SeriesDate", "AcquisitionDate", "ContentDate", "InstanceCreationDate"]:
                    if kw in d:
                        d.data_element(kw).value = shift_date(d.data_element(kw).value, P["shift"])
                if is_scout and i < 3 and "PixelData" in d:
                    arr = d.pixel_array.astype(np.uint16)
                    im = Image.fromarray((arr / max(arr.max(), 1) * 255).astype(np.uint8))
                    FONT = ImageFont.load_default(size=int(sys.argv[3]) if len(sys.argv) > 3 else 16)
                    ImageDraw.Draw(im).text((4, 4), f"{P['name'].replace('^', ' ')}  {P['pid']}", fill=255, font=FONT)
                    new = np.array(im).astype(np.uint16) * max(int(arr.max()), 1) // 255
                    d.PixelData = new.astype(arr.dtype).tobytes()
                d.save_as(dest / f"{last}_{i:04d}.dcm")

json.dump(planted, open(out.parent / "planted.json", "w"), indent=1)
print("files", sum(1 for _ in out.rglob("*.dcm")))
