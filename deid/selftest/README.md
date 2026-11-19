# Self-test (our side only)

Checks the de-identification helper on public, already de-identified DICOM with **fake identifiers added**.

1. `make_fake_phi.py RAW OUT [font_size]` copies public studies and plants fake names, IDs, dates, addresses, a private tag, names in file and folder names and burned-in text on scouts. It writes `planted.json` next to OUT.
2. `python ../anchor_deid.py OUT --out RESULT`
3. Unzip `RESULT/SEND_THIS/ANCHOR_deidentified.zip` and run `check_output.py UNZIPPED RAW planted.json`: no planted string may remain, the kept data and the gaps between studies must be unchanged.
4. `pipeline_check.py RAW UNZIPPED` (needs `src/` on the path): ANCHOR's own DCE loader must read identical volumes before and after.

Public test data: two I-SPY 1 patients from the IDC (`idc-index` package).
