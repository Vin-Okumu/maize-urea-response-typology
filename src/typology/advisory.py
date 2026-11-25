"""Objective 3: targeting economics, field-type classifier and decision tool
(notebooks 06-07, charter phases 6-7).

Planned functions. Each is built and tested in its notebook first, then moved here.
"""

from __future__ import annotations

import pandas as pd


def vcr_by_type(gains_by_type: pd.DataFrame, n_boot: int) -> pd.DataFrame:
    """Value-cost ratio and net benefit per field type and price scenario, with the
    chance that the VCR falls below the adoption threshold. Notebook 06.
    """
    raise NotImplementedError("Phase 6, notebook 06")


def compare_policies(gains_by_type: pd.DataFrame, type_shares: pd.Series) -> pd.DataFrame:
    """Net benefit of 'D everywhere' vs. the best treatment per field type, with uncertainty. Notebook 06."""
    raise NotImplementedError("Phase 6, notebook 06")


def trial_priorities(type_sizes: pd.Series, gain_ci_width: pd.Series) -> pd.DataFrame:
    """Field types too small or too uncertain to advise on: where to place new trials. Notebook 06."""
    raise NotImplementedError("Phase 6, notebook 06")


def train_type_classifier(fields: pd.DataFrame, types: pd.Series, features: list[str]):
    """Shallow decision tree vs. gradient boosting on on-farm observations, grouped CV. Notebook 07."""
    raise NotImplementedError("Phase 7, notebook 07")


def write_decision_tool(path, **results) -> None:
    """Offline HTML tool: pick field characteristics and prices, get the advice for that field type. Notebook 07."""
    raise NotImplementedError("Phase 7, notebook 07")
