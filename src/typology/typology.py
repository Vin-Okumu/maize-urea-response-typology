"""Objective 1: field typology (notebooks 01-03, charter phases 1-3).

Planned functions. Each is built and tested in its notebook first, then moved here.
"""

from __future__ import annotations

import pandas as pd


def feature_matrix(fields: pd.DataFrame, feature_set: str = "core",
                   include_agzone: bool = False) -> pd.DataFrame:
    """Clustering features for each field: 'core' (every season) or 'extended' (decision D1).

    Includes the category merges agreed with the agronomists (decision D2). Notebook 01.
    """
    raise NotImplementedError("Phase 1, notebook 01")


def gower_distance(features: pd.DataFrame):
    """Gower distance matrix for mixed numeric and categorical features. Notebook 02."""
    raise NotImplementedError("Phase 2, notebook 02")


def fit_candidates(features: pd.DataFrame, k_range: tuple[int, int]) -> pd.DataFrame:
    """Fit k-prototypes, PAM on Gower distance and FAMD + HDBSCAN; return quality scores. Notebook 02."""
    raise NotImplementedError("Phase 2, notebook 02")


def bootstrap_stability(features: pd.DataFrame, method: str, k: int, n_boot: int) -> pd.DataFrame:
    """Jaccard similarity of each type across bootstrap resamples. Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")


def season_holdout(fields: pd.DataFrame, method: str, k: int) -> pd.DataFrame:
    """Learn types on 21A + 22A, assign 22B fields, and compare with clustering all seasons. Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")


def compare_with_labels(types: pd.Series, labels: pd.Series) -> dict:
    """Adjusted Rand index and cross-tabulation against mega-environment or agro-zone. Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")


def profile_types(fields: pd.DataFrame, types: pd.Series) -> pd.DataFrame:
    """Plain-language profile of each type (size, typical altitude, soil, slope). Notebook 03."""
    raise NotImplementedError("Phase 3, notebook 03")
