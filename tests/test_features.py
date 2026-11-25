"""Tests for the feature-design steps (notebook 01) on the synthetic sample.

    pytest -q
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from typology import config, data  # noqa: E402
from typology import typology as ty  # noqa: E402


@pytest.fixture(scope="module")
def fields():
    return data.field_table(data.load_combined("sample"))


@pytest.fixture(scope="module")
def merges(fields):
    return ty.propose_merges(ty.category_frequencies(fields))


def test_every_observed_level_belongs_to_a_family(fields, merges):
    for var in ty.CATEGORICAL:
        assert set(fields[var].dropna()) == set(merges.loc[merges["variable"] == var, "level"])


def test_merge_rule_merges_whole_family_when_a_member_is_rare():
    freq = pd.DataFrame({
        "variable": ["soil_color"] * 4, "level": ["black_less", "black_more", "red_less", "red_more"],
        "fields": [100, 3, 200, 60],
    })
    freq["share"] = freq["fields"] / freq["fields"].sum()
    freq["rare"] = (freq["share"] < config.RARE_SHARE) | (freq["fields"] < config.RARE_MIN_FIELDS)
    m = ty.merge_map(ty.propose_merges(freq))["soil_color"]
    assert m["black_less"] == m["black_more"] == "black"
    assert m["red_less"] == "red_less" and m["red_more"] == "red_more"


def test_propose_merges_rejects_unknown_levels():
    freq = pd.DataFrame({"variable": ["soil_color"], "level": ["purple"], "fields": [50],
                         "share": [1.0], "rare": [False]})
    with pytest.raises(ValueError):
        ty.propose_merges(freq)


def test_d1_rule(fields):
    cov = ty.feature_coverage(fields)
    assert cov.set_index("feature_set").loc["core", "fields_total"] == len(fields)
    decision = ty.choose_feature_set(cov)
    ext = cov.set_index("feature_set").loc["extended"]
    passes = ext["share_complete"] >= config.EXTENDED_MIN_SHARE and all(
        ext[f"complete_{s}"] > 0 for s in config.SEASONS)
    assert decision["main_feature_set"] == ("extended" if passes else "core")


def test_altitude_fill_only_touches_flagged_fields(fields):
    filled = ty.fill_altitude(fields)
    assert filled["alt_feature"].notna().all()
    assert filled["alt_imputed"].sum() == fields["alt_clean"].isna().sum()
    measured = ~filled["alt_imputed"]
    pd.testing.assert_series_equal(filled.loc[measured, "alt_feature"], fields.loc[measured, "alt_clean"],
                                   check_names=False)


def test_feature_matrix_orders_fertility_and_keeps_all_fields(fields, merges):
    core = ty.feature_matrix(ty.fill_altitude(fields), merges, "core")
    assert len(core) == len(fields) and core[config.FIELD_ID].is_unique
    codes = core.groupby("fert_rank")["fert_rank_code"].first()
    assert sorted(codes) == list(range(len(codes)))  # consecutive codes from 0
    if {"medium_or_lower", "high"} <= set(codes.index):
        assert codes["medium_or_lower"] < codes["high"]
    with pytest.raises(ValueError):
        ty.feature_matrix(fields, merges, "core")  # altitude not filled yet


def test_agzone_overlap_is_bounded(fields):
    o = ty.agzone_overlap(fields)
    assert -1 <= o["ari"] <= 1 and 0 <= o["cramers_v"] <= 1
    assert o["include_agzone"] == (o["ari"] < config.AGZONE_MAX_ARI)
