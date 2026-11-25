"""Load project 1's combined dataset and reshape it for this project.

Two field-level tables feed everything else:

* ``field_table``    - one row per field-season with the attributes used for clustering (objective 1)
* ``response_table`` - one row per field-season with each treatment's yield and the
                       within-field gain over the baseline (objective 2)

Data-quality flags from project 1 are carried through, never acted on silently.
"""

from __future__ import annotations

import pandas as pd

from . import config


def input_path(mode: str | None = None):
    folder = config.RAW_DIR if (mode or config.data_mode()) == "raw" else config.SAMPLE_DIR
    return folder / config.INPUT_FILE


def load_combined(mode: str | None = None) -> pd.DataFrame:
    """Load the combined dataset (one row per plot) produced by project 1's pipeline."""
    path = input_path(mode)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run `python scripts/import_project1_data.py --data "
            f"{mode or config.data_mode()}` with a checkout of maize-yield-optimization next to this repo."
        )
    return pd.read_csv(path)


def trial_plots(combined: pd.DataFrame) -> pd.DataFrame:
    """Plots that joined to a field record (orphan plots have no field attributes to cluster on)."""
    return combined[combined["has_field_match"].astype(bool)].copy()


def field_table(combined: pd.DataFrame) -> pd.DataFrame:
    """One row per field-season with the field attributes and the number of plots.

    Raises if a field attribute varies between plots of the same field, which would mean
    the join in project 1 went wrong.
    """
    plots = trial_plots(combined)
    cols = [c for c in config.FIELD_COLUMNS if c in plots.columns]
    varying = plots.groupby(config.FIELD_ID)[cols].nunique(dropna=False).gt(1).any()
    if varying.any():
        raise ValueError(f"Field attributes vary within a field: {list(varying[varying].index)}")
    fields = plots.groupby(config.FIELD_ID, as_index=False)[cols].first()
    n_plots = plots.groupby(config.FIELD_ID).size().rename("n_plots")
    return fields.merge(n_plots, left_on=config.FIELD_ID, right_index=True, validate="one_to_one")


SOIL_MEASURES = ["pH", "sg_ph_h2o", "sg_nitrogen_g_kg", "sg_soc_g_kg", "sg_sand_pct", "sg_clay_pct"]


def field_soil(combined: pd.DataFrame) -> pd.DataFrame:
    """Mean of each available soil measure per field-season, over plots that have it.

    Measured pH covers only plots with a soil record; SoilGrids columns exist only when
    project 1's enrichment was run (never for the synthetic sample).
    """
    plots = trial_plots(combined)
    measures = [m for m in SOIL_MEASURES if m in plots.columns and plots[m].notna().any()]
    soil = plots.groupby(config.FIELD_ID)[measures].mean()
    soil["n_plots_with_pH"] = plots.groupby(config.FIELD_ID)["pH"].count() if "pH" in measures else 0
    return soil.reset_index()


def response_table(combined: pd.DataFrame) -> pd.DataFrame:
    """One row per field-season: yield under each treatment and the gain of B, C, D over A.

    A gain is the plot-vs-plot difference within one field, so it is noisy (one plot per
    treatment per field). It is missing when either plot is missing. ``has_implausible_yield``
    marks fields containing project 1's flagged entry error, for sensitivity checks.
    """
    plots = trial_plots(combined)
    wide = plots.pivot_table(index=config.FIELD_ID, columns="urea_rate_timing",
                             values="yield_tha", aggfunc="first")
    wide = wide.reindex(columns=config.TREATMENTS)
    wide.columns = [f"yield_{config.TREATMENT_CODES[t]}" for t in wide.columns]
    for code in "BCD":
        wide[f"gain_{code}_vs_A"] = wide[f"yield_{code}"] - wide["yield_A"]
    flagged = plots.groupby(config.FIELD_ID)["flag_implausible_yield"].any().rename("has_implausible_yield")
    return wide.join(flagged).reset_index()
