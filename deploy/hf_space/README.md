---
title: ANCHOR demo
emoji: 🩺
colorFrom: green
colorTo: gray
sdk: gradio
sdk_version: 6.30.0
python_version: "3.12"
app_file: app.py
pinned: false
license: cc-by-nc-4.0
short_description: MRI rule-out of residual breast cancer after chemotherapy
---

# ANCHOR demo

ANCHOR is an MRI rule-out of residual breast cancer after neoadjuvant chemotherapy, with a miss rate controlled by conformal risk control.
This demo replays the saved outputs of the real pipeline for nine patients from public TCIA collections (I-SPY 2, I-SPY 1, Breast-MRI-NACT-Pilot) and computes the clear / defer / surgery decision live, with an adjustable target miss rate.

**Research prototype, not for clinical use.**

- Code, paper and reports: https://github.com/the-ronnie/anchor-breast-mri
- Data: The Cancer Imaging Archive; expert tumour masks from MAMA-MIA (CC BY-NC 4.0), hence the non-commercial licence of this Space.
