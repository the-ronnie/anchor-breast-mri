"""ANCHOR de-identification helper: DICOM folder in, safe zip out.

Runs on the hospital computer. Nothing is uploaded anywhere.

    python anchor_deid.py  [INPUT_FOLDER]  [--out OUTPUT_FOLDER]

It uses the RSNA DICOM Anonymizer rules (DICOM PS3.15 basic profile) and adds the guards that
the plain tool lacks: it leaves out scouts, localisers and screenshots, clears the study description,
scans every output file for the original identifiers, and builds the zip from the safe images only.

Output folder:
  SEND_THIS/    the zip, a blank patient sheet, a report and preview pictures  (safe to share)
  KEEP_PRIVATE/ the key that maps new IDs back to real patients (never share)
"""
import argparse, csv, datetime as dt, re, shutil, sys, warnings, zipfile
from collections import Counter, defaultdict
from pathlib import Path

warnings.filterwarnings("ignore")
import numpy as np
import pydicom
from PIL import Image, ImageDraw

SKIP_DESC = re.compile(r"scout|locali[sz]er|locator|survey|screen|phoenix|dose|report|\bloc\b|protocol", re.I)
SECONDARY_CAPTURE = "1.2.840.10008.5.1.4.1.1.7"
ID_TAGS = ["PatientName", "PatientID", "OtherPatientIDs", "PatientBirthDate", "PatientAddress",
           "PatientTelephoneNumbers", "InstitutionName", "InstitutionAddress", "ReferringPhysicianName",
           "PerformingPhysicianName", "OperatorsName", "PhysiciansOfRecord", "RequestingPhysician",
           "AccessionNumber", "StationName", "StudyID"]


def say(msg=""):
    print(msg, flush=True)


def skip_reason(ds):
    """Why a series is left out, or None to keep it."""
    if str(ds.get("Modality", "")) != "MR":
        return "not an MR image"
    if str(ds.get("SOPClassUID", "")).startswith(SECONDARY_CAPTURE):
        return "screenshot (secondary capture)"
    if "SECONDARY" in [str(x).upper() for x in ds.get("ImageType", [])]:
        return "screenshot (secondary capture)"
    if SKIP_DESC.search(str(ds.get("SeriesDescription", ""))):
        return "scout / localiser / report-type series"
    return None


def tokens_of(value):
    out = set()
    for part in re.split(r"[\^\s,;/]+", str(value)):
        part = part.strip().upper()
        if len(part) >= 4:
            out.add(part)
    return out


def tag_walk(ds):
    for e in ds:
        if e.VR == "SQ":
            for item in e.value:
                yield from tag_walk(item)
        else:
            yield e


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", nargs="?", help="folder with the exported DICOM studies (subfolders are fine)")
    ap.add_argument("--out", help="output folder (default: anchor_deid_output_<date> next to the input)")
    ap.add_argument("--site-id", default="9001", help="digits only; becomes part of the new patient IDs")
    a = ap.parse_args()

    src = Path(a.input or input("Folder with the exported studies: ").strip().strip("'\"")).expanduser().resolve()
    if not src.is_dir():
        sys.exit(f"Not a folder: {src}")
    out = Path(a.out).expanduser().resolve() if a.out else src.parent / f"anchor_deid_output_{dt.datetime.now():%Y%m%d_%H%M}"
    send, keep = out / "SEND_THIS", out / "KEEP_PRIVATE"
    send.mkdir(parents=True, exist_ok=True)
    keep.mkdir(parents=True, exist_ok=True)

    # ---- 1. read headers, decide what to keep --------------------------------------------
    say(f"1/5  Reading {src} ...")
    files = [p for p in src.rglob("*") if p.is_file()]
    not_dicom = 0
    to_do, skipped, idents = [], Counter(), defaultdict(set)
    orig_pid = {}
    for p in files:
        try:
            ds = pydicom.dcmread(p, stop_before_pixels=True)
            _ = ds.SOPInstanceUID
        except Exception:
            not_dicom += 1
            continue
        why = skip_reason(ds)
        if why:
            skipped[(why, str(ds.get("SeriesDescription", ""))[:40])] += 1
            continue
        to_do.append(p)
        for t in ID_TAGS:
            if t in ds:
                idents["all"] |= tokens_of(ds.get(t))
        orig_pid[p] = str(ds.get("PatientID", ""))
    say(f"     {len(files)} files found: {len(to_do)} images to de-identify, "
        f"{sum(skipped.values())} left out (scouts etc.), {not_dicom} not DICOM")
    if not to_do:
        sys.exit("No usable MR images found.")

    # ---- 2. de-identify with the RSNA engine ---------------------------------------------
    say("2/5  De-identifying (this takes about 1 minute per 3000 images) ...")
    import logging
    from anonymizer.model.project import ProjectModel, LoggingLevels
    from anonymizer.controller.project import ProjectController
    from anonymizer.utils.logging import init_logging
    from anonymizer.utils.translate import set_language_code
    import anonymizer
    init_logging(file_handler=False)
    set_language_code("en_US")
    logging.getLogger().setLevel(logging.WARNING)
    script = Path(anonymizer.__file__).parent / "assets/scripts/default-anonymizer.script"
    store = keep / "rsna_project"
    model = ProjectModel(site_id=a.site_id, project_name="ANCHOR", storage_dir=store, anonymizer_script_path=script,
                         logging_levels=LoggingLevels(logging.WARNING, logging.WARNING, False, False, False))
    ctrl = ProjectController(model)
    errors = Counter()
    for i, p in enumerate(to_do):
        err, _ = ctrl.anonymizer.anonymize_file(p)
        if err and "already stored" not in err:
            errors[err[:80]] += 1
        if i and i % 1000 == 0:
            say(f"     {i}/{len(to_do)}")
    pid_map = {}
    for pid in set(orig_pid.values()):
        pid_map[pid] = ctrl.anonymizer.model.get_anon_patient_id(pid)
    try:
        ctrl.anonymizer.stop()
    except Exception:
        pass
    pub = store / "public"
    out_files = sorted(pub.rglob("*.dcm"))

    # ---- 3. extra guards: clear study description, scan for leftovers ---------------------
    say("3/5  Checking every output file for leftover identifiers ...")
    leak_files, leak_tags, series = set(), Counter(), defaultdict(list)
    need = idents["all"]
    for f in out_files:
        ds = pydicom.dcmread(f)
        changed = False
        if str(ds.get("StudyDescription", "")):
            ds.StudyDescription = ""
            changed = True
        hit = False
        for e in tag_walk(ds):
            if e.tag == (0x7FE0, 0x0010):
                continue
            v = e.value
            text = (v.decode("latin-1", "ignore") if isinstance(v, bytes) else str(v)).upper()
            for tok in need:
                if tok in text:
                    leak_tags[e.keyword or str(e.tag)] += 1
                    hit = True
                    break
        rel = str(f.relative_to(pub)).upper()
        if any(tok in rel for tok in need):
            hit = True
            leak_tags["file name"] += 1
        if hit:
            leak_files.add(f)
            continue
        if changed:
            ds.save_as(f)
        series[(str(ds.PatientID), str(ds.StudyInstanceUID), str(ds.SeriesInstanceUID))].append(
            (int(ds.get("InstanceNumber", 0) or 0), f, str(ds.get("SeriesDescription", "")), str(ds.StudyDate)))
    if leak_files:
        (keep / "leak_details.txt").write_text("\n".join(str(f) for f in sorted(leak_files)))

    # ---- 4. preview sheet, patient sheet --------------------------------------------------
    say("4/5  Making the preview pictures and the blank patient sheet ...")
    by_patient = defaultdict(list)
    for (pid, stu, ser), items in series.items():
        items.sort()
        by_patient[pid].append((items[0][3], items[0][2], len(items), items[len(items) // 2][1]))
    T = 150
    for pid, rows in sorted(by_patient.items()):
        rows.sort()
        cols = 6
        h = (len(rows) + cols - 1) // cols
        sheet = Image.new("L", (cols * T, h * (T + 22)), 0)
        dr = ImageDraw.Draw(sheet)
        for k, (date, desc, n, fpath) in enumerate(rows):
            d = pydicom.dcmread(fpath)
            arr = d.pixel_array.astype(float)
            lo, hi = np.percentile(arr, [1, 99.5])
            im = Image.fromarray(np.clip((arr - lo) / max(hi - lo, 1) * 255, 0, 255).astype(np.uint8)).resize((T, T))
            x, y = (k % cols) * T, (k // cols) * (T + 22)
            sheet.paste(im, (x, y))
            dr.text((x + 2, y + T + 2), f"{desc[:22]} ({n})", fill=255)
        sheet.save(send / f"preview_{pid}.png")
    with open(send / "patient_sheet_TEMPLATE.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["new_patient_id", "pCR_yes_no", "residual_cancer_burden", "ER", "PR", "HER2",
                    "age_at_scan", "chemotherapy", "surgery_type"])
        for pid in sorted(by_patient):
            w.writerow([pid, "", "", "", "", "", "", "", ""])
    with open(keep / "KEY_new_id_to_real_id.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["real_patient_id", "new_patient_id"])
        for real, new in sorted(pid_map.items()):
            w.writerow([real, new])

    # ---- 5. zip of safe images only, report -----------------------------------------------
    say("5/5  Writing the zip ...")
    safe = [f for f in out_files if f not in leak_files]
    with zipfile.ZipFile(send / "ANCHOR_deidentified.zip", "w", zipfile.ZIP_STORED) as z:
        for f in safe:
            z.write(f, f.relative_to(pub))
    lines = [
        f"ANCHOR de-identification report, {dt.datetime.now():%Y-%m-%d %H:%M}",
        f"Files found: {len(files)}   not DICOM: {not_dicom}",
        f"Images de-identified: {len(out_files)}   in the zip: {len(safe)}   held back (leftover identifier found): {len(leak_files)}",
        f"Patients: {len(by_patient)}   series sent: {sum(len(v) for v in by_patient.values())}",
        "Left out on purpose: " + ("; ".join(f"{k[1]} ({k[0]}) x{v}" for k, v in sorted(skipped.items())) or "none"),
        "Errors: " + ("; ".join(f"{k} x{v}" for k, v in errors.items()) or "none"),
        "Leftover identifiers found in tags: " + ("; ".join(f"{k} x{v}" for k, v in leak_tags.items()) or "none"),
        "",
        "Before sending: open the preview_*.png pictures and look for any text or a face. Nothing should be readable.",
    ]
    (send / "report.txt").write_text("\n".join(lines))
    say("")
    say("\n".join(lines))
    say("")
    say(f"Send this folder:  {send}")
    say(f"Keep private:      {keep}   (never send, never put in the zip)")
    if leak_files or errors:
        say("ATTENTION: some files were held back or failed. See the report.")


if __name__ == "__main__":
    main()
