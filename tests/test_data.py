"""Tests run on the synthetic sample, so they work on any machine.

    pytest -q
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from typology import config, data  # noqa: E402


@pytest.fixture(scope="module")
def combined():
    return data.load_combined("sample")


def test_sample_has_columns_this_project_needs(combined):
    needed = set(config.FIELD_COLUMNS) | {config.FIELD_ID, "urea_rate_timing", "yield_tha",
                                          "has_field_match", "flag_implausible_yield"}
    assert needed <= set(combined.columns)
    assert set(combined["urea_rate_timing"].dropna()) <= set(config.TREATMENTS)


def test_field_table_is_one_row_per_field(combined):
    fields = data.field_table(combined)
    assert fields[config.FIELD_ID].is_unique
    assert fields["n_plots"].between(1, 4).all()
    assert fields["n_plots"].sum() == len(data.trial_plots(combined))


def test_field_table_rejects_inconsistent_attributes(combined):
    broken = data.trial_plots(combined)
    first_field = broken[config.FIELD_ID].iloc[0]
    rows = broken.index[broken[config.FIELD_ID] == first_field]
    broken.loc[rows[0], "slope"] = broken.loc[rows[0], "slope"] + 1
    with pytest.raises(ValueError):
        data.field_table(broken)


def test_response_gains_are_within_field_differences(combined):
    resp = data.response_table(combined)
    assert resp[config.FIELD_ID].is_unique
    for code in "BCD":
        expected = resp[f"yield_{code}"] - resp["yield_A"]
        pd.testing.assert_series_equal(resp[f"gain_{code}_vs_A"], expected, check_names=False)
    assert resp["has_implausible_yield"].sum() == 1


def test_feature_sets_do_not_overlap():
    core = config.CORE_NUMERIC + config.CORE_CATEGORICAL
    assert not set(core) & set(config.EXTENDED_CATEGORICAL)
    assert config.AGZONE not in core + config.EXTENDED_CATEGORICAL
