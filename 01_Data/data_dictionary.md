<h1 align="center"> Data dictionary </h1>

The input, `combined_dataset.csv`, has the columns documented in project 1's [data dictionary](https://github.com/Vin-Okumu/maize-yield-optimization/blob/main/01_Data/data_dictionary.md), including its quality flags. This page lists only the tables and columns this project adds. It will grow as each notebook is finished.

## `field_table.csv`: one row per field-season (`data.field_table`)

| Column | Meaning |
|---|---|
| `field_season_id` | Field + season; the unit that is clustered; every field appears in one season only (notebook 01, §1) |
| `block_id`, `season`, `district` | Identifiers and location |
| `meg_env`, `agzone` | Existing groupings, used for comparison with the field types |
| `alt_clean`, `slope` | Core numeric features (altitude with GPS errors set to missing; slope %) |
| `landscape_pos`, `soil_color`, `fert_rank` | Core categorical features (recorded in every season) |
| `slope_pos`, `soil_depth`, `rockness` | Extended features (not recorded in every season; decision D1) |
| `flag_implausible_altitude` | Altitude was a GPS error (from project 1) |
| `n_plots` | Number of trial plots in the field (four when complete) |

## `field_features_core.csv` and `field_features_extended.csv`: one row per field-season (notebook 01, `typology.feature_matrix`)

| Column | Meaning |
|---|---|
| `field_season_id`, `season`, `meg_env`, `agzone` | Identifiers and the existing groupings, kept for comparison |
| `alt_m` | Altitude (m); the three GPS errors filled with their cell's median |
| `alt_imputed` | Altitude was filled |
| `slope_pct` | Field slope (%) |
| `landscape_pos`, `soil_color` | Categories after the proposed merges (e.g. `hills_terraces`, `black`, `brown_grey_yellow`) |
| `fert_rank`, `fert_rank_code` | Farmer's fertility rating after merging, and its order (0 = lowest) |
| `slope_pos`, `soil_depth`, `rockness` | Extended table only, after merging (e.g. `upper`, `lower`, `rocky`) |
| `complete` | Every feature in the table is present |

The merges and decisions are recorded in [`03_Report/tables/nb01_decisions.json`](../03_Report/tables/nb01_decisions.json).

## `field_typology_candidates.csv`: one row per field-season (notebook 02)

| Column | Meaning |
|---|---|
| `field_season_id` | Field + season |
| `<candidate>` (e.g. `PAM k=6`) | Type number (0, 1, …) the field gets under each shortlisted candidate, with agro-zone included; -1 would mean noise (HDBSCAN only) |
| `<candidate> (no agro-zone)` | The same method and k refitted without agro-zone (decision D3 check) |

The shortlist and its ranking are in [`03_Report/tables/nb02_shortlist.json`](../03_Report/tables/nb02_shortlist.json).

## `field_typology.csv`: one row per field-season (notebook 03): the groupings for notebook 04

| Column | Meaning |
|---|---|
| `field_season_id`, `season` | Field + season |
| `meg_env`, `agzone` | Existing groupings, the comparators |
| `field_type` | Type from the typology that passed the phase 3 gate (empty if none passed) |
| `field_type_source` | Which candidate the types come from (here `k-prototypes k=3`) |

Type descriptions are in [`03_Report/tables/nb03_type_profiles.csv`](../03_Report/tables/nb03_type_profiles.csv) and the gate decision in [`nb03_gate.json`](../03_Report/tables/nb03_gate.json).

## `field_response.csv`: one row per field-season (`data.response_table`)

| Column | Meaning |
|---|---|
| `field_season_id` | Field + season |
| `yield_A` … `yield_D` | Grain yield (t/ha) of the plot that received each treatment |
| `gain_B_vs_A`, `gain_C_vs_A`, `gain_D_vs_A` | Within-field yield gain over the 50 kg/ha baseline (t/ha); missing if either plot is missing |
| `has_implausible_yield` | Field contains project 1's flagged yield entry error; used for sensitivity checks |

| Treatment | Meaning |
|---|---|
| A | 50 kg/ha Urea, all at V6 (baseline, current practice) |
| B | 100 kg/ha, half at planting, half at V6 |
| C | 100 kg/ha, half at V6, half at V10 |
| D | 100 kg/ha, all at V6 (project 1 recommendation) |
