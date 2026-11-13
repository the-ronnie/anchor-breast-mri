"""Input and output quality control for the ANCHOR decision (FUTURE-AI Traceability 3: 'monitor the AI inputs and outputs, identify missing or out-of-range input variables,
inconsistent data, and implausible outputs; provide uncertainty estimates').

`check_inputs(features, ranges)` returns a QCResult with flags. A flag is either DEFER (the rule must not clear; the patient goes to standard work-up) or REVIEW (shown to the clinician, does not change
the decision). `decide(score, lam, qc, seed_scores)` turns a score into CLEAR / DEFER / SURGERY. The rules come from the evaluations in reports/:
  - bed features missing or the bed empty -> DEFER   (Y3 / Y3b: imputing the bed raises the miss rate when it is absent for every patient; individual failures are deferred)
  - registration check failed (warped-VOI Dice < 0.1) or not available -> DEFER   (C1: removes 2 of 8 I-SPY 1 misses)
  - fewer than 3 DCE phases at either visit -> DEFER with the message to use the abbreviated-protocol model (P4)   (the full model needs the late phase)
  - seeds fall on both sides of the threshold -> REVIEW by default (seed_policy="review"); DEFER with seed_policy="defer" (the tier 3 rule, about 14.5% of calibration patients).
    Default is REVIEW because Y2 / Y2b found it only weakly informative about errors while costing about a third of the specificity.
  - impossible values, geometry outside the training range, or values outside the training 0.5-99.5 percentile range -> REVIEW (or DEFER if impossible)
No patient identifiers are handled here. Ranges are aggregate percentiles of the I-SPY 2 training features (reports/qc_ranges.json).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

BED_FEATURES = ("bed_resid_ftv_ml", "bed_resid_frac_of_T0_ftv", "bed_T3_pe_mean", "bed_T3_pe_p95", "bed_T3_ser_mean", "bed_T3_washout", "T3_ftv_frac_inside_bed")
CORE_FEATURES = ("T0_ftv_ml", "T3_ftv_ml", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "T0_ftv_sphericity", "T3_ftv_sphericity", "pch_ftv_ml", "pch_ftv_ld_mm") + BED_FEATURES
# features that may legitimately be NaN because the residual tumour is empty (shape and bed ratios are undefined for a zero-volume tumour)
STRUCTURAL_NAN = ("T3_ftv_sphericity", "T3_ftv_frac_inside_bed", "pch_ftv_ml", "pch_ftv_ld_mm", "bed_resid_frac_of_T0_ftv")
NONNEG = ("T0_ftv_ml", "T3_ftv_ml", "T0_ftv_ld_mm", "T3_ftv_ld_mm", "bed_resid_ftv_ml")
UNIT = ("T3_ftv_frac_inside_bed", "bed_T3_washout")            # fractions: must lie in [0, 1]
SPHERICITY = ("T0_ftv_sphericity", "T3_ftv_sphericity")        # voxelised tiny tumours reach slightly above 1 (training maximum 1.29; 3% of T3 values exceed 1), so the limit is 1.5
SPHERICITY_MAX = 1.5
DEFAULT_RANGES = Path(__file__).resolve().parents[2] / "reports" / "qc_ranges.json"
REG_DICE_MIN = 0.10  # C1


@dataclass
class QCResult:
    flags: list = field(default_factory=list)  # (code, level, message); level is "DEFER" or "REVIEW"

    def add(self, code, level, msg):
        self.flags.append((code, level, msg))

    @property
    def defer(self):
        return any(lv == "DEFER" for _, lv, _ in self.flags)

    @property
    def status(self):
        return "DEFER" if self.defer else ("REVIEW" if self.flags else "OK")

    def messages(self):
        return [f"[{lv}] {code}: {msg}" for code, lv, msg in self.flags]


def load_ranges(path=DEFAULT_RANGES):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return {}


def _bad(v):
    return v is None or (isinstance(v, float) and not math.isfinite(v))


def check_inputs(features, ranges=None, n_phases=None, spacing_mm=None, reg_qc=None, bed_overlap=None, bed_ml=None, require_registration_qc=True):
    """features: dict of the tab-core inputs for ONE patient. n_phases: (T0, T3) DCE phase counts. spacing_mm: (in-plane, slice) at T3. reg_qc: registration overlap in [0, 1]
    (warped-VOI Dice in the I-SPY pipeline). bed_overlap: share of the tumour bed that lies inside the T3 VOI (pipeline: < 0.2 triggers the crop fallback). bed_ml: bed volume."""
    qc = QCResult(); ranges = load_ranges() if ranges is None else ranges
    for n in BED_FEATURES:
        if _bad(features.get(n)) and n not in STRUCTURAL_NAN:
            qc.add("Q01", "DEFER", f"tumour-bed feature '{n}' is missing; the bed cannot be trusted, so the rule does not clear")
    if bed_ml is not None and bed_ml <= 0:
        qc.add("Q02", "DEFER", "the tumour bed is empty (no pre-treatment outline carried over)")
    if require_registration_qc and reg_qc is None:
        qc.add("Q03", "DEFER", "no registration check available (the rule needs one; see C1)")
    elif reg_qc is not None and reg_qc < REG_DICE_MIN:
        qc.add("Q03", "DEFER", f"registration check failed (overlap {reg_qc:.2f} < {REG_DICE_MIN}); the bed may be misplaced")
    if bed_overlap is not None and bed_overlap < 0.2:
        qc.add("Q04", "REVIEW", f"only {100 * bed_overlap:.0f}% of the bed lies inside the pre-surgery region; the crop was centred on the region instead")
    if n_phases is not None and min(n_phases) < 3:
        qc.add("Q05", "DEFER", f"fewer than 3 DCE phases (T0 {n_phases[0]}, T3 {n_phases[1]}): the full model needs the late phase; use the abbreviated-protocol model (P4)")
    for n in NONNEG:
        v = features.get(n)
        if not _bad(v) and v < 0:
            qc.add("Q06", "DEFER", f"impossible value: {n} = {v:.3g} (negative)")
    for n in UNIT:
        v = features.get(n)
        if not _bad(v) and not (0 <= v <= 1):
            qc.add("Q06", "DEFER", f"impossible value: {n} = {v:.3g} (outside 0 to 1)")
    for n in SPHERICITY:
        v = features.get(n)
        if not _bad(v) and not (0 <= v <= SPHERICITY_MAX):
            qc.add("Q06", "DEFER", f"impossible value: {n} = {v:.3g} (outside 0 to {SPHERICITY_MAX})")
    if spacing_mm is not None:
        ip, sl = spacing_mm
        if not (0.3 <= ip <= 2.5) or not (0.3 <= sl <= 6.0):
            qc.add("Q07", "REVIEW", f"voxel size {ip:.2f} x {sl:.2f} mm is outside the range seen in training (see ranges)")
    for n, v in features.items():
        r = ranges.get(n)
        if r and not _bad(v) and (v < r["p0.5"] or v > r["p99.5"]):
            qc.add("Q08", "REVIEW", f"{n} = {v:.3g} is outside the training 0.5-99.5 percentile range ({r['p0.5']:.3g} to {r['p99.5']:.3g})")
    return qc


def decide(score, lam, qc=None, seed_scores=None, seed_policy="review"):
    """-> (decision, reasons). decision in {'CLEAR', 'DEFER', 'SURGERY'}. Any DEFER flag or a non-finite / out-of-range score defers the patient. Seeds on both sides of the threshold
    defer only with seed_policy="defer"; by default they add a REVIEW note (the clinician sees that the model copies disagree)."""
    reasons = list(qc.messages()) if qc is not None else []
    if _bad(score) or not (0.0 <= score <= 1.0):
        return "DEFER", reasons + ["[DEFER] Q09: the score is missing or outside 0-1 (implausible output)"]
    if seed_scores is not None and len(seed_scores) > 1:
        lo, hi = min(seed_scores), max(seed_scores)
        if lo < lam <= hi:
            msg = f"the model copies disagree about the decision (scores {lo:.2f} to {hi:.2f}, threshold {lam:.2f})"
            if seed_policy == "defer":
                return "DEFER", reasons + [f"[DEFER] Q10: {msg}"]
            reasons = reasons + [f"[REVIEW] Q10: {msg}"]
    if qc is not None and qc.defer:
        return "DEFER", reasons
    return ("CLEAR" if score < lam else "SURGERY"), reasons
