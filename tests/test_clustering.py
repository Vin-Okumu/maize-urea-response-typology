"""Tests for the clustering steps (notebook 02) on small and synthetic data.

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
from typology import typology as ty  # noqa: E402


@pytest.fixture(scope="module")
def X():
    fields = ty.fill_altitude(data.field_table(data.load_combined("sample")))
    merges = ty.propose_merges(ty.category_frequencies(fields))
    return ty.clustering_frame(ty.feature_matrix(fields, merges, "core"), include_agzone=True)


@pytest.fixture(scope="module")
def D(X):
    return ty.gower_distance(X)


def test_gower_is_a_proper_distance_matrix(X, D):
    assert D.shape == (len(X), len(X))
    assert np.allclose(D, D.T) and np.allclose(np.diag(D), 0)
    assert D.min() >= 0 and D.max() <= 1


def test_gower_matches_hand_calculation():
    X = pd.DataFrame({"alt_m": [1000.0, 2000.0, 1500.0], "slope_pct": [0.0, 10.0, 10.0],
                      "fert_rank_code": [0.0, 1.0, 0.0], "landscape_pos": ["a", "a", "b"],
                      "soil_color": ["x", "y", "x"]})
    D = ty.gower_distance(X)
    # fields 0 and 1: alt 1.0, slope 1.0, fert 1.0, landscape 0, soil 1 -> 4/5
    assert D[0, 1] == pytest.approx(0.8, abs=1e-6)
    # fields 0 and 2: alt 0.5, slope 1.0, fert 0, landscape 1, soil 0 -> 2.5/5
    assert D[0, 2] == pytest.approx(0.5, abs=1e-6)


def test_contributions_average_to_the_gower_distance(X, D):
    contrib = ty.gower_contributions(X)
    assert contrib["share_of_distance"].sum() == pytest.approx(1.0)
    mean_pair = D[np.triu_indices(len(D), 1)].mean()
    assert contrib["mean_dissimilarity"].mean() == pytest.approx(mean_pair, rel=1e-3)


def test_pam_recovers_obvious_groups():
    X = pd.DataFrame({"alt_m": [1000.0] * 10 + [2500.0] * 10, "slope_pct": [5.0] * 20,
                      "fert_rank_code": [0.0] * 20, "landscape_pos": ["a"] * 20,
                      "soil_color": ["x"] * 10 + ["y"] * 10})
    res = ty.fit_pam(ty.gower_distance(X), 2)
    assert len(set(res["labels"][:10])) == 1 and len(set(res["labels"][10:])) == 1
    assert res["labels"][0] != res["labels"][-1]


def test_famd_keeps_enough_components(X):
    coords, summary = ty.famd_coordinates(X)
    kept = summary[summary["kept"]]
    assert coords.shape == (len(X), len(kept))
    assert kept["cumulative"].iloc[-1] >= config.FAMD_INERTIA - 1e-9
    assert len(kept) == 1 or kept["cumulative"].iloc[-2] < config.FAMD_INERTIA


def test_score_labels_excludes_noise(D):
    labels = np.zeros(len(D), dtype=int)
    labels[: len(D) // 2] = 1
    labels[:10] = -1
    s = ty.score_labels(D, labels)
    assert s["noise_share"] == pytest.approx(10 / len(D))
    assert s["n_types"] == 2 and -1 <= s["silhouette"] <= 1


def test_shortlist_applies_the_preset_rules():
    c = pd.DataFrame({
        "candidate": ["a", "b", "c", "d", "e", "f"],
        "method": ["PAM", "PAM", "k-prototypes", "FAMD+HDBSCAN", "PAM", "k-prototypes"],
        "k": [2, 4, 4, 3, 5, 6],
        "silhouette": [0.9, 0.3, 0.2, 0.8, 0.5, 0.4],
        "min_type_size": [100, 40, 40, 40, 10, 40],
        "noise_share": [0, 0, 0, 0.2, 0, 0],
        "best_ari_other_method": [0, 0.7, 0.7, 0, 0, 0],
    })
    s = ty.shortlist(c).set_index("candidate")
    assert not s.loc["a", "eligible"]   # k outside 3-6
    assert not s.loc["d", "eligible"]   # too much noise
    assert not s.loc["e", "eligible"]   # type smaller than 30
    # agreed candidates (b, c) rank ahead of a higher-silhouette candidate (f)
    assert s.loc["b", "rank"] == 1 and s.loc["c", "rank"] == 2 and s.loc["f", "rank"] == 3
    assert s["shortlisted"].sum() <= config.SHORTLIST_SIZE
