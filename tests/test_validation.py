"""Tests for the validation steps (notebook 03): stability, hold-out and the phase 3 gate.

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
from typology import typology as ty  # noqa: E402


@pytest.fixture(scope="module")
def two_groups():
    """Forty fields in two obvious groups (low/red vs high/black)."""
    rng = np.random.default_rng(0)
    X = pd.DataFrame({
        "alt_m": np.r_[rng.normal(1400, 30, 20), rng.normal(2300, 30, 20)],
        "slope_pct": rng.uniform(5, 10, 40),
        "fert_rank_code": np.zeros(40),
        "landscape_pos": ["hills"] * 40,
        "soil_color": ["red"] * 20 + ["black"] * 20,
    })
    D = ty.gower_distance(X)
    labels = ty.fit_pam(D, 2)["labels"]
    seasons = pd.Series(["21A", "22A", "22B", "22B"] * 10)
    return X, D, labels, seasons


def test_obvious_groups_are_stable(two_groups):
    X, D, labels, _ = two_groups
    st = ty.bootstrap_stability(X, D, "PAM", 2, labels, n_boot=20)
    assert (st["mean_jaccard"] > 0.95).all()
    assert (st["share_dissolved"] == 0).all()
    assert st["fields"].sum() == len(X)


def test_random_split_is_not_stable(two_groups):
    X, D, _, _ = two_groups
    shuffled = np.random.default_rng(1).permutation(np.r_[np.zeros(20), np.ones(20)]).astype(int)
    st = ty.bootstrap_stability(X, D, "PAM", 2, shuffled, n_boot=20)
    assert st["mean_jaccard"].max() < 0.75


def test_season_holdout_recovers_obvious_groups(two_groups):
    X, D, labels, seasons = two_groups
    for method in ("PAM", "k-prototypes"):
        r = ty.season_holdout(X, D, seasons, method, 2, labels, "22B")
        assert r["test_fields"] == (seasons == "22B").sum()
        assert r["ari_holdout_vs_full"] == pytest.approx(1.0)


def test_stability_bands():
    assert ty.stability_band(0.80) == "stable"
    assert ty.stability_band(0.65) == "weak pattern"
    assert ty.stability_band(0.50) == "not stable"


def _summary(**overrides):
    base = {"candidate": ["A", "B"], "weakest_jaccard": [0.9, 0.7],
            "holdout_ari_22B": [0.9, 0.9], "silhouette": [0.2, 0.3]}
    base.update(overrides)
    return pd.DataFrame(base)


def test_gate_picks_most_stable_passing_candidate():
    g = ty.gate_decision(_summary(), {"A": 0.1, "B": 0.1})
    assert g["winner"] == "A" and g["forward"] == "A" and g["typology_adds_value"]


def test_gate_requires_holdout():
    g = ty.gate_decision(_summary(holdout_ari_22B=[0.5, 0.9]), {"A": 0.1, "B": 0.1})
    assert g["winner"] == "B"


def test_gate_sends_agro_zone_forward_when_winner_is_agro_zone_in_disguise():
    g = ty.gate_decision(_summary(), {"A": config.AGREEMENT_ARI, "B": 0.1})
    assert g["winner"] == "A" and g["forward"] == "agro-zone" and not g["typology_adds_value"]


def test_gate_when_nothing_passes():
    g = ty.gate_decision(_summary(weakest_jaccard=[0.5, 0.55]), {"A": 0.1, "B": 0.1})
    assert g["winner"] is None and not g["typology_adds_value"]


def test_describe_groups_writes_one_sentence_per_group(two_groups):
    X, _, labels, _ = two_groups
    profiles = ty.profile_table(X, labels)
    text = ty.describe_groups(profiles)
    assert len(text) == len(profiles)
    assert all("rated high fertility by the farmer" in s and s.endswith(").") for s in text)
