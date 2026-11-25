# Changelog

## 0.1.0 · November 2026

Repository skeleton.

- Project charter with three objectives: field typology, Urea response by type and field, targeted advice.
- Folder structure matching `maize-yield-optimization`.
- `scripts/import_project1_data.py` builds the input from project 1's own cleaning code; the synthetic combined dataset is committed in `01_Data/sample/`.
- `src/typology` package: working `config` and `data` modules (field table, within-field response table); planned functions for `typology`, `response` and `advisory`.
- `run_pipeline.py` runs the data step and lists the steps still to build.
- Notebook outlines 01–07, one per charter phase.
- Tests for the data step on the synthetic sample.
