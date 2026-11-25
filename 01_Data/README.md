<h1 align="center"> Data </h1>

This project reuses the audited, cleaned and flagged **combined dataset** (one row per plot) built by [`maize-yield-optimization`](https://github.com/Vin-Okumu/maize-yield-optimization). It does not redo that work. The trial data belongs to Evergreen and is **confidential**.

| Folder | Contents | In git? |
|---|---|---|
| `sample/` | `combined_dataset.csv` built from project 1's **synthetic** sample | Yes |
| `raw/` | `combined_dataset.csv` built from the confidential trial data | **No** (git-ignored) |
| `processed/` | `field_table.csv`, `field_response.csv` and later the field typology, written by `run_pipeline.py` | No |
| `external/` | CHIRPS rainfall and SoilGrids extracts, if used | No |

## Rebuilding the input

The input is produced by project 1's own code. With a checkout of `maize-yield-optimization` next to this repository:

```bash
python scripts/import_project1_data.py --data sample   # synthetic -> 01_Data/sample/ (already committed)
python scripts/import_project1_data.py --data raw      # real data -> 01_Data/raw/ (needs project 1's 01_Data/raw/)
```

Use `--project1 <path>` or the `MAIZE_P1_DIR` environment variable if project 1 is somewhere else. The pipeline and notebooks use the real data automatically when `01_Data/raw/combined_dataset.csv` exists.

See the [data dictionary](data_dictionary.md) for the tables this project adds.
