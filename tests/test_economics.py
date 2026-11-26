"""Tests for the targeting economics (notebook 06).

    pytest -q
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from typology import config  # noqa: E402
from typology import advisory as av  # noqa: E402


def test_vcr_matches_project_1_formula():
    s = av.scenario("Trial period, subsidised urea (2022)")
    # project 1: +0.55 t/ha at RWF 237/kg maize and RWF 754/kg urea -> VCR about 3.4
    assert av.value_cost_ratio(0.55, s) == pytest.approx(0.55 * 1000 * 237 / (50 * 754))
    assert av.net_benefit(0.0, s) == pytest.approx(-50 * 754)
    # at the break-even urea price the VCR equals the threshold
    be = float(av.break_even_urea_price(0.5, 400))
    s_be = config.PriceScenario("be", be, 400, "")
    assert av.value_cost_ratio(0.5, s_be) == pytest.approx(config.VCR_THRESHOLD)


def _gains(d_gain_by_type, c_gain_by_type, n=60, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        t = f"type {i % 2}"
        rows.append({config.FIELD_ID: f"f{i}", "field_type": t,
                     "gain_B_vs_A": rng.normal(0.0, 0.2),
                     "gain_C_vs_A": rng.normal(c_gain_by_type[t], 0.2),
                     "gain_D_vs_A": rng.normal(d_gain_by_type[t], 0.2)})
    g = pd.DataFrame(rows)
    X = pd.DataFrame({"t1": (g["field_type"] == "type 1").astype(float).to_numpy(),
                      "noise": rng.normal(size=n)}, index=g[config.FIELD_ID])
    return g, X


def test_rewards_are_observed_net_benefits():
    g, _ = _gains({"type 0": 0.5, "type 1": 0.5}, {"type 0": 0.2, "type 1": 0.2})
    s = av.scenario(av.CURRENT_SCENARIO)
    r = av.rewards(g, s)
    assert list(r.columns) == av.ARMS and (r["A"] == 0).all()
    assert np.allclose(r["D"], av.net_benefit(g["gain_D_vs_A"], s))


def test_targeting_wins_when_types_really_differ():
    g, X = _gains({"type 0": 0.8, "type 1": 0.1}, {"type 0": 0.1, "type 1": 0.9}, n=200)  # leaves need >= 30 fields
    _, summ = av.compare_policies(g, X, av.scenario(av.CURRENT_SCENARIO), repeats=3)
    s = summ.set_index("rule")
    assert s.loc["best per field type", "vs_D_ci_low"] > 0
    assert s.loc["policy tree", "net_benefit_rwf_ha"] > s.loc["D everywhere", "net_benefit_rwf_ha"]


def test_uniform_holds_when_types_do_not_differ():
    g, X = _gains({"type 0": 0.6, "type 1": 0.6}, {"type 0": 0.2, "type 1": 0.2})
    _, summ = av.compare_policies(g, X, av.scenario(av.CURRENT_SCENARIO), repeats=3)
    s = summ.set_index("rule")
    assert s.loc["best per field type", "vs_D_pct"] <= 1  # no real gain from targeting
    assert s.loc["A everywhere", "net_benefit_rwf_ha"] == 0


def test_d4_branches():
    pol = pd.DataFrame({"rule": ["best per field type", "policy tree"], "vs_D_pct": [12.0, -5.0],
                        "vs_D_ci_low": [100.0, -10.0]})
    vcr = pd.DataFrame({"treatment": ["D", "D"], "scenario": [av.CURRENT_SCENARIO] * 2,
                        "field_type": ["type 0", "type 1"], "vcr": [3.0, 3.5], "p_vcr_below_2": [0.1, 0.0],
                        "unprofitable": [False, False]})
    assert av.d4_decision(pol, vcr)["clause_a_rules"] == ["best per field type"]
    pol2 = pol.assign(vs_D_pct=[5.0, -5.0])
    assert not av.d4_decision(pol2, vcr)["targeting_worth_it"]
    vcr2 = vcr.assign(vcr=[1.5, 3.5], p_vcr_below_2=[0.8, 0.0], unprofitable=[True, False])
    d = av.d4_decision(pol2, vcr2)
    assert d["targeting_worth_it"] and d["clause_b_types"] == ["type 0"]


def test_trial_priorities_scale_with_square_root_rule():
    vcr = pd.DataFrame({"treatment": ["D", "D"], "scenario": [av.CURRENT_SCENARIO] * 2,
                        "field_type": ["type 0", "type 2"], "fields": [100, 60],
                        "gain_ci_low": [0.3, 0.2], "gain_ci_high": [0.7, 0.7]})
    p = av.trial_priorities(vcr, mdd_tha=0.5, mdd_type="type 2", target_tha=0.25).set_index("field_type")
    assert p.loc["type 0", "fields_to_halve_ci"] == 400
    assert p.loc["type 2", "fields_to_detect_target"] == 240  # 60 * (0.5 / 0.25)^2
    assert np.isnan(p.loc["type 0", "fields_to_detect_target"])
