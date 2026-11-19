# ANCHOR de-identification helper

Turns a folder of exported MRI studies into a zip that is safe to share. It runs on your own computer. Nothing is uploaded.

It uses the free, open-source RSNA DICOM Anonymizer rules and adds checks around them.

## One-time setup (about 20 minutes, needs internet once)

1. Install [uv](https://docs.astral.sh/uv/) (it also fetches Python 3.12).
2. In a terminal, in the folder holding `anchor_deid.py`:

```
uv venv deid-env --python 3.12
```

Then activate it (Windows: `deid-env\Scripts\activate`; Linux and Mac: `source deid-env/bin/activate`) and install:

```
uv pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
uv pip install rsna-anonymizer==19.0.10
```

## Every time

Open a terminal, activate the environment (as above), then run:

```
python anchor_deid.py  C:\path\to\exported_studies
```

Give it the folder with the studies as exported from the scanner or CD (subfolders are fine). It takes about 1 minute per 3000 images and writes two folders:

| Folder | What it holds | Share? |
|---|---|---|
| `SEND_THIS` | `ANCHOR_deidentified.zip`, `report.txt`, `preview_*.png`, `patient_sheet_TEMPLATE.csv` | Yes, after the checks below |
| `KEEP_PRIVATE` | the key from new IDs back to real patients | **Never** |

## Outcomes from your registry (no retyping)

If you keep pathology result, receptor status and age in a registry or spreadsheet, add it to the same command:

```
python anchor_deid.py  C:\path\to\exported_studies  --clinical registry.xlsx  --id-column "Hospital No"
```

`--id-column` is the registry column that holds the same patient ID as the scans. The tool writes `SEND_THIS/clinical_deidentified.csv`: the new anonymous ID plus only outcome columns (pCR, residual cancer burden, receptors, age, chemotherapy, surgery type and similar). Names, phone numbers, addresses, dates, doctor names and free-text remarks are dropped, and patients without scans are not copied. The report lists the kept and dropped columns. If a column you need is missing, add `--keep "col1,col2"`. To convert a registry later without re-running the images, use `--key KEEP_PRIVATE/KEY_new_id_to_real_id.csv` and leave out the folder.

No registry? Fill in `patient_sheet_TEMPLATE.csv` by hand.

## Before you send (2 minutes)

1. Open `report.txt`. It should say "held back: 0" and "Errors: none". If not, tell us; do not send.
2. Open the `preview_*.png` pictures. Each picture is one image per series. Look for any readable text or a recognisable face. If you see any, tell us; do not send.
3. Open `clinical_deidentified.csv` (or your filled sheet). It should hold only new IDs and outcome columns, with no names or hospital numbers.
4. Send the files in `SEND_THIS` only.

## What it does

- Removes names, IDs, birth dates, addresses, phone numbers, doctor and hospital names, accession numbers and private fields (DICOM PS3.15 basic profile).
- Gives each patient one new ID, so the before-chemotherapy and before-surgery scans stay linked.
- Shifts dates but keeps the gaps between scans.
- Keeps what the model needs: image values, slice positions, pixel size, scan timing, scanner make and model, series names.
- Leaves out scouts, localisers and screenshots, and clears the study description.
- Scans every output file for the original identifiers and holds back any file that still contains one.

## What it cannot do

- It cannot read text drawn into the pixels of an image. That is why the picture check is part of the routine.
- It does not read MRI reports or histopathology reports. Use the registry conversion or the coded patient sheet instead.
- The registry match needs the patient ID in the scans to be the same number as in your registry.
- De-identified is not the same as anonymous. Ethics approval and a data-sharing agreement come first.
