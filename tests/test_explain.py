import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anchor.explain import contributions, plain_language  # noqa: E402


def test_contributions_sum_to_logit():
    rng = np.random.default_rng(0)
    coef, mean, scale, b = rng.normal(size=5), rng.normal(size=5), rng.uniform(0.5, 2, 5), 0.3
    x = rng.normal(size=5)
    cs, icpt, tot = contributions(x, list("abcde"), mean, scale, coef, b)
    assert abs(tot - (b + coef @ ((x - mean) / scale))) < 1e-12
    assert abs(sum(c for _, _, c in cs) + icpt - tot) < 1e-12
    assert [abs(c) for _, _, c in cs] == sorted([abs(c) for _, _, c in cs], reverse=True)


def test_missing_values_use_fill():
    cs, _, tot = contributions([np.nan, 1.0], ["a", "b"], [0, 0], [1, 1], [1.0, 1.0], 0.0, fill=[2.0, 0.0])
    assert abs(tot - 3.0) < 1e-12
    assert "raises" in plain_language(cs)[0]


def test_group_contributions_partition():
    from anchor.explain import GROUPS, group_contributions
    names = [n for g in GROUPS.values() for n in g]
    cs, icpt, tot = contributions(np.ones(len(names)), names, np.zeros(len(names)), np.ones(len(names)), np.linspace(-1, 1, len(names)), 0.0)
    gs = group_contributions(cs)
    assert abs(sum(v for _, v in gs) - (tot - icpt)) < 1e-12
    assert len(gs) == len(GROUPS)
