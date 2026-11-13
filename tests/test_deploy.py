import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor.audit_log import AuditLog, case_ref, read_log  # noqa: E402
from anchor.monitor import eprocess_alarm, psi  # noqa: E402
from anchor.qc import check_inputs, decide  # noqa: E402

GOOD = dict(T0_ftv_ml=30.0, T3_ftv_ml=2.0, T0_ftv_ld_mm=60.0, T3_ftv_ld_mm=20.0, T0_ftv_sphericity=0.5, T3_ftv_sphericity=0.4, pch_ftv_ml=-90.0, pch_ftv_ld_mm=-60.0,
            bed_resid_ftv_ml=0.3, bed_resid_frac_of_T0_ftv=0.01, bed_T3_pe_mean=60.0, bed_T3_pe_p95=120.0, bed_T3_ser_mean=0.8, bed_T3_washout=0.2, T3_ftv_frac_inside_bed=0.7)


def test_clean_input_is_ok_and_decides_on_score():
    qc = check_inputs(GOOD, ranges={}, n_phases=(5, 5), spacing_mm=(1.0, 2.0), reg_qc=0.6, bed_overlap=0.8, bed_ml=12.0)
    assert qc.status == "OK"
    assert decide(0.2, 0.476, qc, [0.18, 0.2, 0.25])[0] == "CLEAR"
    assert decide(0.8, 0.476, qc, [0.7, 0.8, 0.9])[0] == "SURGERY"


def test_defer_rules():
    bad = dict(GOOD, bed_resid_ftv_ml=float("nan"))
    assert check_inputs(bad, ranges={}, reg_qc=0.6).defer                      # missing bed feature
    assert check_inputs(GOOD, ranges={}, reg_qc=0.05).defer                    # failed registration
    assert check_inputs(GOOD, ranges={}, reg_qc=None).defer                    # no registration check
    assert check_inputs(GOOD, ranges={}, reg_qc=0.6, n_phases=(2, 5)).defer    # too few phases
    assert check_inputs(dict(GOOD, T3_ftv_ml=-1.0), ranges={}, reg_qc=0.6).defer
    qc = check_inputs(GOOD, ranges={}, reg_qc=0.6)
    assert decide(0.3, 0.476, qc, [0.3, 0.6], seed_policy="defer")[0] == "DEFER"   # seeds straddle the threshold (tier-3 rule, opt-in)
    d_, why = decide(0.3, 0.476, qc, [0.3, 0.6])
    assert d_ == "CLEAR" and any("Q10" in w for w in why)                   # default: review note only
    assert decide(float("nan"), 0.476, qc)[0] == "DEFER"


def test_structural_nan_is_allowed():
    ok = dict(GOOD, T3_ftv_ml=0.0, T3_ftv_sphericity=float("nan"), T3_ftv_frac_inside_bed=float("nan"), pch_ftv_ml=-100.0)
    assert not check_inputs(ok, ranges={}, reg_qc=0.6).defer


def test_sphericity_slightly_above_one_is_not_an_error():
    assert not check_inputs(dict(GOOD, T3_ftv_sphericity=1.29), ranges={}, reg_qc=0.6).defer
    assert check_inputs(dict(GOOD, T3_ftv_sphericity=2.0), ranges={}, reg_qc=0.6).defer


def test_range_flag_is_review_not_defer():
    qc = check_inputs(dict(GOOD, T0_ftv_ml=1000.0), ranges={"T0_ftv_ml": {"p0.5": 0.8, "p99.5": 288.0}}, reg_qc=0.6)
    assert qc.status == "REVIEW" and not qc.defer


def test_eprocess_false_alarm_rate_and_power():
    rng = np.random.default_rng(0)
    fa = np.mean([eprocess_alarm(rng.random(200) < 0.10)[0] > 0 for _ in range(1500)])
    assert fa <= 0.07                                    # delta = 0.05 plus Monte-Carlo slack
    pw = np.mean([eprocess_alarm(rng.random(200) < 0.30)[0] > 0 for _ in range(300)])
    assert pw > 0.95


def test_psi():
    rng = np.random.default_rng(1)
    a = rng.normal(size=2000)
    assert psi(a, rng.normal(size=2000)) < 0.1
    assert psi(a, rng.normal(1.0, 1, size=2000)) > 0.25


def test_audit_log_is_pseudonymous(tmp_path):
    log = AuditLog(tmp_path / "a.jsonl", "frozen-2026-10", 0.4764, site_id="MNJ-test", secret="s3cret")
    log.prediction("MRN-12345", 0.31, "CLEAR", ["Q08"], seed_spread=0.02)
    log.outcome("MRN-12345", True)
    txt = (tmp_path / "a.jsonl").read_text()
    assert "MRN-12345" not in txt and case_ref("MRN-12345", "s3cret") in txt
    d = read_log(tmp_path / "a.jsonl")
    assert set(d.event) == {"prediction", "outcome"} and len(json.loads(txt.splitlines()[0])["case"]) == 16
    try:
        AuditLog(tmp_path / "b.jsonl", "m", 0.5, secret="")
        raise AssertionError("empty secret must be refused")
    except ValueError:
        pass
