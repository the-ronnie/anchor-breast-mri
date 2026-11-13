"""Privacy-preserving audit log for deployed ANCHOR (FUTURE-AI Traceability 5: 'trace the user's main actions in a privacy-preserving manner, specify the data that is accessed
and used, record the AI predictions and clinical decisions, and log any encountered issues'; Traceability 4 for the periodic audit).

One JSON object per line. Nothing identifies a patient: the case reference is an HMAC-SHA256 of the hospital's own record number with a site secret that never leaves the site
(truncated to 16 hex characters), and no free text, dates of birth, names or images are stored. Timestamps are UTC to the minute. Later outcomes (pathology) and clinician overrides
are logged against the same reference so the miss-rate monitor (anchor.monitor) and the periodic audit can be computed without re-identifying anyone.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 1


def case_ref(record_number, secret):
    """Pseudonymous case reference: HMAC-SHA256(site secret, record number), first 16 hex characters."""
    return hmac.new(secret.encode() if isinstance(secret, str) else secret, str(record_number).encode(), hashlib.sha256).hexdigest()[:16]


class AuditLog:
    def __init__(self, path, model_version, threshold, site_id="site", secret=None):
        self.path = Path(path)
        self.model_version, self.threshold, self.site_id = model_version, float(threshold), site_id
        self.secret = secret if secret is not None else os.environ.get("ANCHOR_SITE_SECRET", "")
        if not self.secret:
            raise ValueError("a site secret is required (argument or ANCHOR_SITE_SECRET): it keeps case references pseudonymous")
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _write(self, rec):
        rec = {"schema": SCHEMA_VERSION, "t": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "site": self.site_id, "model": self.model_version, **rec}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")

    def prediction(self, record_number, score, decision, qc_codes=(), seed_spread=None, input_hash=None):
        """Log one prediction. `input_hash`: hash of the numeric input vector (lets an audit check that a re-run used the same inputs) , not the inputs themselves."""
        self._write({"event": "prediction", "case": case_ref(record_number, self.secret), "score": round(float(score), 4), "lambda": self.threshold, "decision": decision,
                     "qc": sorted(set(qc_codes)), "seed_sd": None if seed_spread is None else round(float(seed_spread), 4), "input_hash": input_hash})

    def override(self, record_number, clinician_decision):
        self._write({"event": "override", "case": case_ref(record_number, self.secret), "clinician_decision": clinician_decision})

    def outcome(self, record_number, residual_disease):
        """Pathology result when it arrives: residual_disease True / False."""
        self._write({"event": "outcome", "case": case_ref(record_number, self.secret), "residual": bool(residual_disease)})

    def issue(self, code, note=""):
        """A system issue (never patient-specific). `note` must not contain patient data."""
        self._write({"event": "issue", "code": code, "note": note[:200]})


def read_log(path):
    import pandas as pd
    return pd.read_json(path, lines=True) if Path(path).exists() and Path(path).stat().st_size else pd.DataFrame()


def input_hash(values):
    return hashlib.sha256(",".join(f"{float(v):.6g}" for v in values).encode()).hexdigest()[:16]
