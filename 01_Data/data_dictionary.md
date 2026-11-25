<h1 align="center"> Data dictionary </h1>

The input, `combined_dataset.csv`, has the columns documented in project 1's [data dictionary](https://github.com/Vin-Okumu/maize-yield-optimization/blob/main/01_Data/data_dictionary.md), including its quality flags. This page lists only the tables and columns this project adds. It will grow as each notebook is finished.

## `field_table.csv`: one row per field-season (`data.field_table`)

| Column | Meaning |
|---|---|
| `field_season_id` | Field + season; the unit that is clustered (whether any field recurs across seasons is checked in notebook 01) |
| `block_id`, `season`, `district` | Identifiers and location |
| `meg_env`, `agzone` | Existing groupings, used for comparison with the field types |
| `alt_clean`, `slope` | Core numeric features (altitude with GPS errors set to missing; slope %) |
| `landscape_pos`, `soil_color`, `fert_rank` | Core categorical features (recorded in every season) |
| `slope_pos`, `soil_depth`, `rockness` | Extended features (not recorded in every season; decision D1) |
| `flag_implausible_altitude` | Altitude was a GPS error (from project 1) |
| `n_plots` | Number of trial plots in the field (four when complete) |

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
