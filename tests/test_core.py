"""Smoke tests D4 (conformal guarantees) and D5 (statistics utilities)."""
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor.conformal.crc import (apply_threshold, crc_threshold, mondrian_thresholds,  # noqa: E402
                                  np_umbrella_threshold, rule_out_metrics)
from anchor.eval.metrics import bootstrap_ci, clopper_pearson, delong_test  # noqa: E402


def _draw(rng, n_pos=130, n_neg=60):
    s_pos = rng.beta(5, 2, n_pos)   # residual disease: higher scores
    s_neg = rng.beta(2, 5, n_neg)   # pCR: lower scores
    return s_pos, s_neg


def test_crc_mean_fnr_bounded():
    rng = np.random.default_rng(0)
    for alpha in (0.05, 0.10):
        fnrs = []
        for _ in range(3000):
            cal_pos, _ = _draw(rng)
            test_pos, _ = _draw(rng)
            fnrs.append(np.mean(test_pos < crc_threshold(cal_pos, alpha)))
        assert np.mean(fnrs) <= alpha + 0.005, (alpha, np.mean(fnrs))


def test_crc_needs_enough_positives():
    assert crc_threshold(np.linspace(0.1, 1, 18), 0.05) == 0.0
    assert crc_threshold(np.linspace(0.1, 1, 19), 0.05) > 0.0


def test_np_umbrella_high_probability():
    rng = np.random.default_rng(1)
    alpha, delta, viol = 0.10, 0.05, 0
    for _ in range(2000):
        cal_pos, _ = _draw(rng)
        lam = np_umbrella_threshold(cal_pos, alpha, delta)
        true_fnr = np.mean(rng.beta(5, 2, 20000) < lam)
        viol += true_fnr > alpha
    assert viol / 2000 <= delta + 0.015, viol / 2000
    assert np_umbrella_threshold(np.linspace(0.1, 1, 58), 0.05, 0.05) == 0.0
    assert np_umbrella_threshold(np.linspace(0.1, 1, 59), 0.05, 0.05) > 0.0


def test_mondrian_and_metrics():
    rng = np.random.default_rng(2)
    s_pos, s_neg = _draw(rng, 200, 100)
    s = np.r_[s_pos, s_neg]
    y = np.r_[np.ones(200), np.zeros(100)].astype(int)
    g = np.where(rng.random(300) < 0.5, "TN", "HR+/HER2-")
    lam = mondrian_thresholds(s, y, g, 0.10)
    cleared = apply_threshold(s, lam, g)
    m = rule_out_metrics(cleared, y)
    assert 0 <= m["fnr"] <= 0.2 and m["cleared"] > 0


def test_bootstrap_and_delong():
    rng = np.random.default_rng(3)
    y = rng.integers(0, 2, 400)
    s1 = y + rng.normal(0, 1.0, 400)
    s2 = y + rng.normal(0, 1.5, 400)
    est, lo, hi = bootstrap_ci(y, s1, n_boot=500)
    assert lo < est < hi
    a1, a2, z, p = delong_test(y, s1, s2)
    assert abs(a1 - roc_auc_score(y, s1)) < 1e-9 and abs(a2 - roc_auc_score(y, s2)) < 1e-9
    assert 0 <= p <= 1 and a1 > a2


def test_clopper_pearson():
    lo, hi = clopper_pearson(5, 100)
    assert abs(lo - 0.0164) < 1e-3 and abs(hi - 0.1128) < 1e-3
