# Changelog

## 0.2.1 · November 2026

- Pinned the libraries added for this project, as installed in the `maize-typology` environment (Python 3.13.18): kmodes 0.12.2, prince 0.23.1, gower 0.1.2, econml 0.17.1, shap 0.54.1.
- Notebooks use a `maize-typology` Jupyter kernel; the README shows how to register it.
- Notebook 01 re-run in the `maize-typology` environment (it was first run with a base Python that had older scipy and matplotlib).

## 0.2.0 · November 2026

Notebook 01, feature design.

- Notebook 01 answers the charter's five data-readiness questions and records decisions D1 (core feature set), D2 (proposed merges, awaiting agronomist sign-off) and D3 (agro-zone included) in `03_Report/tables/nb01_decisions.json`.
- Rules fixed before running it are in `config.py`: rarity threshold, agronomic merge families, D1 and D3 cut-offs, ordered fertility rating.
- `typology.py`: feature-design functions (coverage, merges, agro-zone overlap, altitude fill, fertility rating vs. soil, `feature_matrix`); `data.field_soil`.
- `run_pipeline.py` writes the core and extended feature tables.
- Tests for the feature-design rules.
- The synthetic input is now rebuilt **without** CHIRPS / SoilGrids enrichment: the sample's coordinates are made up, as in project 1. The previous sample file carried SoilGrids values looked up at those coordinates.
- Charter: data-readiness questions answered with citations to notebook 01; D1 and D3 marked decided, D2 proposed.

## 0.1.0 · November 2026

Repository skeleton.

- Project charter with three objectives: field typology, Urea response by type and field, targeted advice.
- Folder structure matching `maize-yield-optimization`.
- `scripts/import_project1_data.py` builds the input from project 1's own cleaning code; the synthetic combined dataset is committed in `01_Data/sample/`.
- `src/typology` package: working `config` and `data` modules (field table, within-field response table); planned functions for `typology`, `response` and `advisory`.
- `run_pipeline.py` runs the data step and lists the steps still to build.
- Notebook outlines 01–07, one per charter phase.
- Tests for the data step on the synthetic sample.
