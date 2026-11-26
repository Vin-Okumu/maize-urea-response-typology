"""Tests for the field-level steps (notebook 05): injection, power, calibration, group gains, Qini.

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
from typology import response as rs  # noqa: E402


@pytest.fixture(scope="module")
def plots():
    rng = np.random.default_rng(0)
    rows = []
    for f in range(30):
        ftype = f"type {f % 3}"
        for t in rs.TREATMENT_CODES:
            rows.append({config.FIELD_ID: f"f{f}", "field_type": ftype, "season": config.SEASONS[f % 3],
                         "meg_env": "m", config.AGZONE: "z", "treat": t, "yield_tha": 5 + rng.normal(0, 0.5)})
    df = pd.DataFrame(rows)
    df["treat"] = pd.Categorical(df["treat"], categories=rs.TREATMENT_CODES)
    return df


def test_injection_only_touches_target_cells(plots):
    out = rs.inject_known_response(plots, 1.0)
    changed = out["yield_tha"] - plots["yield_tha"]
    hit = (plots["field_type"] == rs.SIM_TARGET_TYPE) & (plots["treat"].astype(str) == rs.SIM_TREATMENT)
    assert np.allclose(changed[hit], 1.0) and np.allclose(changed[~hit], 0.0)
    assert np.allclose(rs.inject_known_response(plots, 0.0)["yield_tha"], plots["yield_tha"])


def test_cluster_bootstrap_keeps_whole_fields(plots):
    boot = rs.cluster_bootstrap(plots, np.random.default_rng(1))
    assert boot[config.FIELD_ID].nunique() == plots[config.FIELD_ID].nunique()
    assert (boot.groupby(config.FIELD_ID).size() == 4).all()


def test_shuffle_keeps_type_sizes_and_yields(plots):
    out = rs.shuffle_field_types(plots, np.random.default_rng(2))
    sizes = lambda d: d.groupby(config.FIELD_ID)["field_type"].first().value_counts().sort_index()
    pd.testing.assert_series_equal(sizes(out), sizes(plots))
    assert (out.groupby(config.FIELD_ID)["field_type"].nunique() == 1).all()  # one type per field
    assert np.allclose(out["yield_tha"], plots["yield_tha"])


def test_power_summary_and_minimum_detectable():
    sims = pd.DataFrame({"delta": [0.0] * 10 + [0.5] * 10 + [1.0] * 10,
                         "p_value": [0.5] * 10 + [0.01] * 6 + [0.5] * 4 + [0.01] * 10})
    power = rs.power_summary(sims)
    assert list(power["power"]) == [0.0, 0.6, 1.0]
    assert (power["ci_low"] <= power["power"]).all() and (power["power"] <= power["ci_high"]).all()
    # 80% is halfway between 0.6 (at 0.5) and 1.0 (at 1.0) -> 0.75
    assert rs.minimum_detectable(power) == pytest.approx(0.75)
    assert rs.minimum_detectable(power.assign(power=[0.1, 0.2, 0.3])) is None


def _cate_and_observed(signal: bool, n=300, seed=0):
    rng = np.random.default_rng(seed)
    true = rng.normal(0.5, 0.5, n)
    observed = (true if signal else 0.5) + rng.normal(0, 0.3, n)
    ids = [f"f{i}" for i in range(n)]
    cate = pd.DataFrame({config.FIELD_ID: ids, "cate": true})
    return cate, pd.Series(observed, index=pd.Index(ids, name=config.FIELD_ID), name="observed_gain")


def test_calibration_and_groups_detect_real_differences():
    cate, obs = _cate_and_observed(signal=True)
    blp = rs.blp_test(cate, obs)
    g_table, g_diff = rs.gates(cate, obs)
    assert blp["slope"] == pytest.approx(1.0, abs=0.15) and blp["slope_p"] < 0.001
    assert g_diff["ci_low"] > 0 and len(g_table) == 3
    assert rs.heterogeneity_verdict(blp, g_diff)
    _, area = rs.qini_curve(cate, obs)
    assert area > 0


def test_calibration_finds_nothing_when_predictions_are_noise():
    cate, obs = _cate_and_observed(signal=False, seed=4)
    blp = rs.blp_test(cate, obs)
    _, g_diff = rs.gates(cate, obs)
    assert not rs.heterogeneity_verdict(blp, g_diff)


def test_qini_curve_ends_at_total_gain():
    cate, obs = _cate_and_observed(signal=True)
    curve, _ = rs.qini_curve(cate, obs)
    assert curve["model"].iloc[-1] == pytest.approx(obs.sum())
    assert curve["random"].iloc[-1] == pytest.approx(obs.sum())
