"""Tests for the response models (notebook 04): mixed models, gains by group, grouping comparison.

    pytest -q
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from typology import config, data  # noqa: E402
from typology import response as rs  # noqa: E402


def simulated(effect_d_by_group, n_fields=60, seed=0):
    """Fields in two groups x three seasons, four plots each (A-D), with a field random effect."""
    rng = np.random.default_rng(seed)
    rows = []
    for f in range(n_fields):
        group = "g1" if f % 2 else "g0"
        season = config.SEASONS[f % 3]
        field_effect = rng.normal(0, 1)
        for t in rs.TREATMENT_CODES:
            gain = {"A": 0.0, "B": 0.1, "C": 0.3, "D": effect_d_by_group[group]}[t]
            rows.append({config.FIELD_ID: f"f{f}", "season": season, "treat": t, "field_type": group,
                         "meg_env": group, config.AGZONE: group,
                         "yield_tha": 5 + field_effect + gain + rng.normal(0, 0.3)})
    df = pd.DataFrame(rows)
    df["treat"] = pd.Categorical(df["treat"], categories=rs.TREATMENT_CODES)
    return df


def test_interaction_is_detected_when_response_differs():
    df = simulated({"g0": 0.2, "g1": 1.5})
    assert rs.interaction_test(df, "field_type")["p_value"] < 0.001


def test_no_interaction_when_response_is_the_same():
    df = simulated({"g0": 0.6, "g1": 0.6}, seed=3)
    r = rs.interaction_test(df, "field_type")
    assert r["p_value"] > 0.01
    assert r["aic_gain_from_interaction"] < 2  # not worth its parameters


def test_gains_recover_the_simulated_effects():
    df = simulated({"g0": 0.2, "g1": 1.5}, n_fields=200)
    g = rs.gains_by_group(df, "field_type").set_index(["group", "comparison"])
    assert g.loc[("g0", "D vs A"), "gain_tha"] == pytest.approx(0.2, abs=0.1)
    assert g.loc[("g1", "D vs A"), "gain_tha"] == pytest.approx(1.5, abs=0.1)
    assert (g["ci_low"] <= g["gain_tha"]).all() and (g["gain_tha"] <= g["ci_high"]).all()
    assert (g["p_holm"] >= g["p_value"]).all()


def test_gains_match_paired_differences_in_a_balanced_design():
    df = simulated({"g0": 0.4, "g1": 0.8})
    g = rs.gains_by_group(df, "field_type").set_index(["group", "comparison"])
    wide = df.pivot_table(index=[config.FIELD_ID, "field_type"], columns="treat", values="yield_tha", observed=True)
    paired = (wide["D"] - wide["A"]).groupby(level="field_type").mean()
    for grp in ("g0", "g1"):
        assert g.loc[(grp, "D vs A"), "gain_tha"] == pytest.approx(paired[grp], abs=1e-6)


def test_lr_test_degrees_of_freedom():
    df = simulated({"g0": 0.4, "g1": 0.8})
    r = rs.interaction_test(df, "field_type")
    assert r["df"] == (len(rs.TREATMENT_CODES) - 1) * (df["field_type"].nunique() - 1)


def test_response_frame_on_sample():
    combined = data.load_combined("sample")
    typology = data.field_table(combined)[[config.FIELD_ID, "meg_env", config.AGZONE]].assign(field_type=0)
    df = rs.response_frame(combined, typology)
    assert df["yield_tha"].notna().all()
    assert set(df["treat"].astype(str)) == set(rs.TREATMENT_CODES)
    assert df["flag_implausible_yield"].sum() == 1
    assert (df["field_type"] == "type 0").all()
