"""Objective 2: Urea response by field type and by field (notebooks 04-05, charter phases 4-5).

Planned functions. Each is built and tested in its notebook first, then moved here.
"""

from __future__ import annotations

import pandas as pd


def response_by_type(plots: pd.DataFrame, type_col: str) -> dict[str, pd.DataFrame]:
    """Mixed model: yield ~ treatment * field type + season, field as a random effect.

    Returns gains over baseline per type with 95% CIs and Holm-corrected p-values. Notebook 04.
    """
    raise NotImplementedError("Phase 4, notebook 04")


def compare_moderators(plots: pd.DataFrame, type_col: str, alternative: str = "meg_env") -> pd.DataFrame:
    """Likelihood-ratio and AIC comparison: does field type explain response better than
    mega-environment? The charter's pre-specified main test. Notebook 04.
    """
    raise NotImplementedError("Phase 4, notebook 04")


def inject_known_response(plots: pd.DataFrame, effect_by_type: dict, type_col: str,
                          seed: int) -> pd.DataFrame:
    """Copy of the data with a known response pattern added, to check that the methods
    recover it (charter assumption 5). Notebook 05.
    """
    raise NotImplementedError("Phase 5, notebook 05")


def field_level_effects(plots: pd.DataFrame, features: list[str], method: str = "causal_forest") -> pd.DataFrame:
    """Each field's estimated gain from D (and C, B) over A, with intervals. Notebook 05."""
    raise NotImplementedError("Phase 5, notebook 05")


def qini_curve(effects: pd.DataFrame, observed_gain: pd.Series) -> pd.DataFrame:
    """How well the estimated effects rank fields by their observed gain. Notebook 05."""
    raise NotImplementedError("Phase 5, notebook 05")
