# Changelog

## 0.9.0 · November 2026

Analysis report.

- `03_Report/analysis_report.md`: summary, objectives, data, methods, results by phase with 9 figures, limitations, recommendations and sources. Every number is cited to a notebook (*[NB04 §7]*) or to project 1's published documents; none comes from analysis outside the notebooks.
- Section 5, "What changed during the analysis", lists every rule or method that changed after it was set, every statement corrected, and the effect of each on the results. That includes the power simulation's failed first run (37% false positives) and the replaced SHAP values.
- README status updated to "analysis complete", with links to the report and the decision tool.
- README rewritten for a non-technical reader: the question, the answer in 30 seconds, what was found, how, the decision tool, what it means for Evergreen and the honest limits. Technical detail (methods table, run instructions, structure) moved into collapsible sections.
- Four plain-language README visuals in `04_Images/readme/`: three field types with their gains, one rule vs. tailored advice, the subsidy effect, and the five-step method. Rendered from HTML sources in `04_Images/source/`; every number is taken from the analysis report.
- README cover (`04_Images/Cover.png`) and GitHub social preview (`04_Images/GitHub social preview.png`), in the same visual family as project 1. Rendered from HTML sources in `04_Images/source/`; their numbers come from the report.

## 0.8.0 · November 2026

Notebook 07, field classifier and decision tool. All seven notebooks are now complete.

- Field-type classifier from on-the-spot observations: a shallow tree and gradient boosting both reach 99.5% (cross-validated), so the tree is used. Two questions (altitude and the farmer's fertility rating) are enough. Without the fertility rating, accuracy falls to 83%; without altitude, to 90%.
- Offline decision tool `03_Report/decision_tool/index.html` (template `src/typology/templates/decision_tool.html`). It shows the single recommendation; VCR, the chance it falls below 2, net benefit and break-even Urea price at the officer's prices, using notebook 06's resampled gains; the two-question field-type helper; and a cited evidence panel. Checked in a browser: offline, light and dark mode, phone width, scenario switching, field-type helper.
- `headline_results.json` gathers the key numbers from notebooks 01–07 for the report and deck.
- `run_pipeline.py` runs step 7; the tool it writes is byte-identical to the notebook's. Fixed a variable clash that would have mislabelled the tool's data source.
- Tests for the classifier, missing answers, the tree export used by the tool, the tool's intervals and its self-contained HTML.

## 0.7.0 · November 2026

Notebook 06, targeting economics.

- VCR and net benefit of B, C and D by field type and price scenario, with 2,000 within-type resamples of fields and the chance that the VCR falls below 2.
- Uniform vs. targeted rules (A everywhere, D everywhere, best treatment per type, depth-2 policy tree), **cross-validated** so targeted rules are scored only on fields they were not chosen on (5 folds × 20 repeats). Each field's own observed net benefit is used, because every field received every treatment.
- Decision D4 applied with the rule fixed in advance: targeting is not worth it. Targeted rules earn 9–10% less out of sample, and D's VCR is 3.4 or more in every type at current prices.
- Price sensitivity and break-even Urea prices; approximate trial priorities using notebook 05's power result.
- `advisory.py`: money terms, field gains, rewards, VCR by type, policy comparison with a policy tree (econml), D4, price sensitivity, trial priorities.
- `run_pipeline.py` runs step 6; its tables match the notebook's exactly.
- Tests, including simulated cases where targeting should and should not win.

## 0.6.0 · November 2026

Notebook 05, Urea response by field.

- Part A, known-truth simulation and power: extra gain injected into D plots of the smallest type, 100 repetitions per δ. Minimum detectable difference ≈ 0.49 t/ha at 80% power, false-positive rate 3%.
- **Method change, disclosed in the notebook:** the agreed plan resampled fields with replacement. That gave a 37% false-positive rate at δ = 0, because duplicated fields look independent and resamples keep chance differences. Repetitions now shuffle field-type labels across fields. The rejected results are kept in `nb05_power_bootstrap_rejected.csv`.
- Part B, field-level response: a cross-fitted causal forest (econml) for D vs. A, with a calibration test (BLP), group gains (GATES) and Qini curves, checked first on an injected pattern. It fails the check at +1.0 t/ha and passes from +1.5 t/ha, so the real-data result is reported as uninformative; real-data predictions point the wrong way out of sample.
- SHAP: econml's built-in SHAP did not reconstruct the forest's predictions (errors up to 1.3 t/ha). It is replaced by shap's permutation explainer on the predictions, whose additivity is checked in the notebook.
- `response.py`: injection, label shuffle, power simulation and summary, minimum detectable difference, causal forest and cross-fitting, observed gains, calibration test, group gains, Qini, verdict, checked SHAP.
- `run_pipeline.py` runs step 5 (the power simulation is skipped with `--fast`).
- Notebooks are now executed with the `maize-typology` kernel named explicitly; the generic kernel label had started the base Python, which lacks econml.

## 0.5.0 · November 2026

Notebook 04, Urea response by field type (the first notebook to use yield).

- Mixed models (field random intercept, ML) with field type × treatment, the charter's pre-specified main test; gains of B, C, D over A and D over C per type, Holm-corrected; comparison with mega-environment and agro-zone; nested test of field type beyond mega-environment; a model-free paired cross-check; every result with and without the flagged 55 t/ha plot.
- Result: the main test is nominally significant (p = 0.047) only because of the flagged plot (p = 0.385 without it). D's gain is 0.49–0.59 t/ha in every type. No grouping's interaction is worth its parameters.
- Rule 3 (comparing groupings) was refined before write-up: it now compares the AIC gain from the interaction, because whole-model AIC mostly rewards explaining yield level. The notebook states this.
- `response.py`: response frame, mixed-model fitting (statsmodels default optimiser, as in project 1; L-BFGS hit a singular Hessian), LR tests, grouping comparison, cell-means gains with Holm correction, paired gains, variance share.
- `run_pipeline.py` runs the response step and now also writes `field_typology.csv` in the validation step.
- Tests that simulate data with and without a field-type difference in response.

## 0.4.0 · November 2026

Notebook 03, typology validation.

- Notebook 03 tests the three shortlisted candidates with 200-resample bootstrap stability (Hennig's clusterwise Jaccard), season hold-out, comparison with agro-zone and mega-environment, and a refit without the fertility rating. The phase 3 gate (rules fixed in advance) passes **k-prototypes k = 3**, which goes forward to notebook 04 with mega-environment and agro-zone as comparators.
- `typology.py`: bootstrap stability, stability bands, season hold-out, nearest-prototype assignment for k-prototypes, comparison with existing groupings, gate decision, `validate_shortlist`, plain-language group descriptions.
- Fix: k-prototypes no longer produces missing values when a feature is constant in the data it is fitted on.
- `run_pipeline.py` runs the validation step; `--fast` skips it.
- Tests for stability, hold-out and every branch of the gate.

## 0.3.0 · November 2026

Notebook 02, field typology.

- Notebook 02 compares PAM on Gower distance, k-prototypes and FAMD + HDBSCAN for k = 2–8 on one yardstick (silhouette on the Gower distance), adds the gap statistic, and shortlists PAM k = 6, PAM k = 5 and k-prototypes k = 3 by rules fixed in advance (`config.py`). Its D3 check shows that, with agro-zone included, PAM's types largely reproduce the agro-zones.
- `typology.py`: Gower distance and per-feature contributions, PAM (FasterPAM), k-prototypes, FAMD with an 80% inertia rule, HDBSCAN, gap statistic, candidate scoring, agreement between methods, shortlist rule, type profiles.
- `run_pipeline.py` runs the typology step; its candidate table matches the notebook's exactly.
- New dependency: `kmedoids==0.5.5`.
- Tests for the clustering steps, including Gower distance against a hand calculation and the shortlist rules.
- Chart colours checked with the dataviz palette validator. The method colours in notebook 02 pass every check. The blue heatmap ramp in notebook 01 failed the light-end contrast check (lightest cell 1.25:1 against the page), so the heatmaps now use matplotlib's Blues from 45% upwards (2.13:1, all checks pass), with 2px cell gaps and cell text chosen for contrast. Only the two heatmap figures changed; no numbers changed.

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
