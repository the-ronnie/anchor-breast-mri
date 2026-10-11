"""Prediction-file format shared by every model (runbook D6).

One CSV per model at preds/<model_id>.csv with columns:
    patient_id  int     I-SPY numeric patient ID
    split       str     train | cal | test | ext_ispy1 | ext_nact
    fold        int     CV fold for out-of-fold train scores, -1 otherwise
    y           int     1 = residual disease (non-pCR), 0 = pCR
    score       float   calibrated P(residual disease) in [0, 1]
    subtype     str     HR+/HER2- | HR+/HER2+ | HR-/HER2+ | TN
"""
from __future__ import annotations

import pandas as pd

COLUMNS = ["patient_id", "split", "fold", "y", "score", "subtype"]
SPLITS = {"train", "cal", "test", "ext_ispy1", "ext_nact"}
SUBTYPES = {"HR+/HER2-", "HR+/HER2+", "HR-/HER2+", "TN"}


def validate(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"missing columns: {missing}")
    if not set(df["split"]).issubset(SPLITS):
        raise ValueError(f"unknown split values: {set(df['split']) - SPLITS}")
    if not set(df["subtype"]).issubset(SUBTYPES):
        raise ValueError(f"unknown subtypes: {set(df['subtype']) - SUBTYPES}")
    if not df["y"].isin([0, 1]).all():
        raise ValueError("y must be 0/1 (1 = residual disease)")
    if not df["score"].between(0, 1).all():
        raise ValueError("score must be a probability in [0, 1]")
    if df.duplicated(["patient_id", "split", "fold"]).any():
        raise ValueError("duplicate (patient_id, split, fold) rows")
    return df[COLUMNS]


def write(df: pd.DataFrame, path: str) -> None:
    validate(df).to_csv(path, index=False)


def read(path: str) -> pd.DataFrame:
    return validate(pd.read_csv(path))
