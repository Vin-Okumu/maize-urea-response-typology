<h1 align="center">Project charter</h1>

**Project:** Who responds to Urea? Field typology and targeted fertilizer advice for maize in Rwanda  
**Repository:** `maize-urea-response-typology` (follow-up to [`maize-yield-optimization`](https://github.com/Vin-Okumu/maize-yield-optimization))  
**Client:** Evergreen, Global Research & Development (R&D)  
**Analyst:** Vincent Okumu  
**Version:** 1.0 (draft) · November 2026  
**Status:** Scoping, awaiting R&D lead approval

> **Sources.** Every figure in this charter is either reported in project 1's published documents, cited as *[P1 README §…]*, *[P1 Report §…]* or *[P1 Audit AUD-nn]*, or is an open question to be answered in a named notebook of this repository, marked *[Notebook 1]* and so on.

---

## 1. Background

This is a follow-up to the project `maize-yield-optimization`. Evergreen ran an on-farm Urea trial over three seasons (21A, 22A and 22B). Each farmer split one maize field into four plots, and each plot got one of four Urea rate-and-timing treatments (A to D, section 5). The first project found:

* **100 kg/ha of Urea, all at V6 (treatment D)** gave the most maize: **+0.55 t/ha (95% CI 0.34 to 0.75)** over the current 50 kg/ha at V6. *[P1 README §The key result]*
* Treatment D ranked first in all four mega-environments, so Evergreen now gives **one recommendation everywhere**. *[P1 Report §4.2]*
* It paid: every franc spent on the extra Urea returned **3.4 francs** of maize at 2022 prices. *[P1 README §At a glance]*

That recommendation is sound on average. But the first project also left three questions open:

1. **Response may not be the same everywhere.** The treatment × mega-environment interaction was borderline (likelihood-ratio test, p = 0.08) *[P1 README §The key result]*. In Low-Mid-Wet and Transitional, D and the V6 + V10 split were statistically tied, while D won in the Highlands and Low-Mid-Dry. Transitional had the fewest fields (64). *[P1 Report §4.2]*
2. **Mega-environment is a coarse grouping.** It was fixed when the trial was designed. No one has checked whether the fields fall into more useful groups based on what can be seen on the farm: altitude, soil, slope and the farmer's own fertility rating.
3. **Predicting yield level did not work** (R² ≈ 0.03 on unseen fields) *[P1 Report §4.6]*. Predicting a field's *response to Urea* is a different target, and the one that matters for advice.

## 2. Problem statement

Evergreen gives the same Urea advice to every farmer. If some types of field gain little from the extra 50 kg/ha, those farmers pay for fertilizer that doesn't pay back. If other types gain much more, they are the best targets for limited subsidy and extension time. Evergreen can't see either case today, because its farmers are grouped only by mega-environment.

This project will find out whether the trial fields fall into distinct, recognisable types. It will test whether those types respond differently to Urea, and whether advice targeted by field type would earn farmers more than one rule for everyone.

## 3. Objectives

| # | Objective | Executive question | Success measure |
|---|---|---|---|
| **1** | **Build a field typology:** group the trial fields by altitude, soil, slope, agro-zone and fertility rating, and compare the groups with the existing mega-environments | *"Are our farms really divided the way our mega-environments say, or is there a better way to group them?"* | 3–6 field types that are stable (bootstrap Jaccard ≥ 0.75), each describable in one plain sentence, with their overlap with mega-environment measured (ARI) |
| **2** | **Measure Urea response by field type and by field,** and find where the extra Urea is wasted or under-used | *"Where is '100 kg at V6' wasting farmers' money, and where could it earn more?"* | Gain over the baseline (D, C and B vs. A) for each field type, with 95% CIs and Holm-corrected tests; a formal test of whether field type explains the variation in response better than mega-environment; field-level response estimates whose method is proven on data with a known answer |
| **3** | **Test whether targeted advice pays, and make it usable in the field** | *"If we target advice by field type, do farmers earn more, and can extension officers apply it?"* | Net benefit and value-cost ratio of a targeted rule vs. one rule for everyone, with uncertainty; a field-type classifier that uses on-farm observations only; an updated offline decision tool; a list of field types that need more trials |

### Questions each objective answers

**Objective 1: Field typology**
* Which combinations of altitude, soil, slope and landscape position occur together in Evergreen's network?
* Are the types stable when the data is resampled, and when 22B fields are assigned using types learned from 21A + 22A?
* Do the types just rename the mega-environments, or do they cut across them?
* Does the farmer's fertility rating (`fert_rank`) carry information, judged against measured pH, SoilGrids soil properties and the types themselves?

**Objective 2: Response to Urea**
* Does the yield gain from D (and C, B) over A differ between field types?
* Which field characteristics best explain why some fields respond strongly and others barely respond?
* Can the method detect differences in response when they exist? This is checked by injecting a known pattern into the synthetic data (see section 9, assumption 5).

**Objective 3: Targeting and use**
* For each field type, what is the chance that the extra Urea gives a value-cost ratio below 2?
* How much more, if anything, would a targeted rule earn per hectare than "D everywhere", across price scenarios?
* Can an extension officer assign a new field to a type in about five minutes, with no lab test, even when some survey answers are missing?
* Which field types are too thinly sampled to advise on, and where should the next trials be placed?

## 4. Scope

**In scope**

* Reuse the cleaned, flagged, combined dataset from `maize-yield-optimization` (one row per plot), plus the optional CHIRPS and SoilGrids data
* Feature design for clustering mixed numeric and categorical field data, including how to handle variables missing by season
* Unsupervised clustering, cluster validation and stability analysis
* Mixed-effects models with a field type × treatment interaction
* Field-level treatment-effect modelling (causal ML) and a known-truth simulation check
* Partial-budget economics by field type, and policy comparison (uniform vs. targeted)
* A field-type classifier, an updated offline decision tool, an analysis report and a client deck

**Out of scope**

* Collecting new field data or running new trials (objective 3 only *recommends* trial locations)
* Rates or timings other than the four tested treatments; fertilizers other than Urea and DAP
* Labour, transport and risk-preference costs (a partial budget, as in project 1)
* Deploying the tool on Evergreen's systems
* Redoing project 1's audit, cleaning or overall treatment-effect analysis

## 5. Data

### Inputs

| Source | Content | Records* |
|---|---|---:|
| `combined_dataset.csv` (from project 1) | One row per plot: treatment, inputs, dates, yield, field attributes, quality flags | 1,590 plots |
| Field attributes | Location, `meg_env`, `agzone`, `alt_clean`, `slope`, `slope_pos`, `landscape_pos`, `soil_color`, `soil_depth`, `rockness`, `fert_rank` | 397 field-seasons |
| Soil (optional) | Measured pH on about 43% of plots; SoilGrids N, organic C, sand, clay, pH for all fields | 685 measured plots |
| Rainfall (optional) | CHIRPS rainfall from planting to silking | all plots |

<sub>*Counts for the synthetic dataset published in the project 1 repository, which mirrors the structure of the confidential trial data *[P1 Report §2; P1 Audit AUD-19]*. Fields per mega-environment: Highlands 142, Low-Mid-Dry 114, Low-Mid-Wet 77, Transitional 64 *[P1 Report §4.2]*.</sub>

### Treatments

| Code | Urea rate | Timing |
|---|---:|---|
| A | 50 kg/ha | All at V6 (current practice, baseline) |
| B | 100 kg/ha | Half at planting, half at V6 |
| C | 100 kg/ha | Half at V6, half at V10 |
| D | 100 kg/ha | All at V6 (project 1 recommendation) |

All plots also received DAP at 100 kg/ha at planting.

### Data readiness issues that shape the design

Known from project 1:

| Issue | Effect on this project | Planned handling |
|---|---|---|
| **One plot per treatment per field.** Each field was split into four plots, one per treatment *[P1 Report §2]* | A single field's response rests on one plot-vs-plot difference, so it is noisy | Estimate response by pooling fields within each type; report field-level estimates only with their uncertainty |
| **`slope_pos`, `soil_depth` and `rockness` are missing by season** (from 0% to 100% depending on season) because they were not collected in some seasons *[P1 Audit AUD-17]* | Clustering on them would drop or distort the fields from those seasons | Two feature sets: a *core* set collected every season, and an *extended* set used as a sensitivity check (decision D1) |
| **Altitudes below 900 m are GPS errors** (3 fields) *[P1 Audit AUD-14]* | Distort the altitude scale | Use `alt_clean`; impute from district/cell averages with a missingness flag |
| **One 55 t/ha yield entry error** *[P1 README §What I did]* | Inflates the response for one field | Keep it, flag it, and report every key result with and without it (as in project 1) |
| **Agro-zones sit within mega-environments** (several per mega-environment) *[P1 data dictionary]* | Clustering may simply rebuild mega-environment | Run the typology with and without `agzone`; report ARI against `meg_env` |

Measured in notebook 01 before the feature sets were fixed:

| Question | Why it matters | Answer |
|---|---|---|
| Does any field appear in more than one season? | If not, each field contributes one season only, and season and field effects cannot be separated within a field | No: every field appears in one season only *[Notebook 1 §1]* |
| Exactly which seasons lack `slope_pos`, `soil_depth` and `rockness`, and how many fields would the extended feature set lose? | Sets the cost of decision D1 | Not recorded in 22B and partly missing in 22A; the extended set keeps 170 of 397 fields, none from 22B *[Notebook 1 §2]* |
| How are fields spread across the `fert_rank` levels? | A very small "less than medium" group can't stand alone and may need merging (decision D2) | "Less than medium" is rare and is merged with "medium" *[Notebook 1 §3]* |
| Which `soil_color` categories are rare? | Tiny categories distort distance measures and may need merging on agronomic grounds (decision D2) | Black (more), brown, grey and yellowish; merged by colour family *[Notebook 1 §3]* |
| How much do agro-zones overlap across mega-environments? | Sets how much `agzone` would duplicate `meg_env` (decision D3) | Strongly associated but not identical (ARI 0.46, Cramér's V 0.79) *[Notebook 1 §4]* |

## 6. Stakeholders

| Stakeholder | Interest | Role (RACI) |
|---|---|---|
| Evergreen R&D lead | Whether targeted advice is worth the added complexity | **A**ccountable, approves findings and the targeting decision |
| Data analyst (Vincent Okumu) | Delivers the analysis | **R**esponsible |
| Agronomists | Do the field types make agronomic sense; category merges | **C**onsulted |
| Field / M&E team | Which variables can be collected reliably every season | **C**onsulted |
| Extension officers | A field-type check they can do on the spot | **C**onsulted on usability, **I**nformed of results |
| Programme / finance leads | Where subsidised Urea gives the best return | **I**nformed |
| Farmers | Advice that fits their field and pays back | Ultimate beneficiaries |

## 7. Deliverables

| # | Deliverable | Planned location |
|---|---|---|
| 1 | Field-type assignments and profiles (one row per field) | `01_Data/processed/field_typology.csv` *(generated, git-ignored)* |
| 2 | Cluster validation and stability report | `03_Report/tables/`, `03_Report/figures/` |
| 3 | Urea response by field type, with CIs, and the field type vs. mega-environment test | `03_Report/tables/response_by_type.csv` |
| 4 | Field-level response model, drivers and known-truth simulation results | Notebook 05, `03_Report/figures/` |
| 5 | Targeting economics: uniform vs. targeted policy | `03_Report/tables/policy_comparison.csv` |
| 6 | Field-type classifier and updated decision tool | `src/`, `03_Report/decision_tool/index.html` |
| 7 | Trial-placement recommendations | `03_Report/analysis_report.md` |
| 8 | Analysis report and client deck | [`03_Report/analysis_report.md`](../03_Report/analysis_report.md) (done); client deck in `03_Report/reports/` (to come) |
| 9 | Reproducible pipeline and tests on synthetic data | `run_pipeline.py`, `tests/` |

## 8. Approach and milestones

| Phase | Objective | Milestone | Main methods | Notebook |
|---|---|---|---|---|
| 1. Prepare | 1 | Field-level feature table with core and extended feature sets; merges agreed | Feature design, missingness profiling, rarity and merge rules, agro-zone overlap (ARI, Cramér's V), `fert_rank` vs. measured soil (Kruskal–Wallis, Spearman) | 01 |
| 2. Group | 1 | Candidate typologies compared | Gower distance + k-prototypes / PAM; FAMD + HDBSCAN; silhouette, gap statistic | 02 |
| 3. Validate | 1 | Final typology chosen and profiled | Bootstrap Jaccard stability; season hold-out (train on 21A + 22A, assign 22B); ARI vs. `meg_env`; typology with and without `fert_rank` | 03 |
| 4. Estimate by type | 2 | Gain over baseline per field type, with CIs | Mixed model (field type × treatment, field random effect); Holm correction; LR test of field type vs. mega-environment as moderator | 04 |
| 5. Estimate by field | 2 | Strong- and weak-responder profiles; method validated | Within-field paired differences; causal forest / DR-learner; SHAP; Qini curves; known-truth simulation | 05 |
| 6. Targeting economics | 3 | Uniform vs. targeted policy compared | Bootstrap VCR by type; policy trees; price scenarios | 06 |
| 7. Advise | 3 | Classifier, decision tool, trial plan, report and deck | Shallow decision tree vs. gradient boosting, grouped CV, missing-answer robustness | 07 |

**Gate after phase 3:** if no stable typology emerges (Jaccard < 0.6 for every candidate), objective 2 continues using mega-environment and the measured field variables directly. The report will state that clustering did not add value.

**Gate outcome: passed.** k-prototypes k = 3 is stable (weakest type 0.98), holds for the 22B hold-out (ARI 1.00) and is not agro-zone in disguise (ARI 0.18). Its three types are defined by the farmer's fertility rating and altitude. It goes to phase 4 with mega-environment and agro-zone as comparators *[Notebook 3 §6, Findings]*.

**Phase 4 result.** No credible evidence that the response to Urea differs between field types. The main test is p = 0.047 with the flagged 55 t/ha plot and p = 0.385 without it. D adds 0.49–0.59 t/ha in every type, and no grouping's interaction is worth its parameters *[Notebook 4 Findings]*. Comparing groupings now uses the AIC gain from the interaction rather than whole-model AIC, a change made before write-up and explained in notebook 04.

**Phase 5 result.** The trial can detect about 0.49 t/ha of extra gain from D in the smallest field type (80% power, 3% false-positive rate). The field-level causal forest fails its method check at +1.0 t/ha (it passes from +1.5 t/ha), so its real-data result is uninformative, as rule 6 requires; its predictions point the wrong way on held-out fields. Two changes are explained in notebook 05. The power repetitions shuffle field-type labels instead of resampling fields, because resampling gave a 37% false-positive rate. SHAP uses a model-agnostic explainer, because econml's built-in values did not reconstruct the predictions *[Notebook 5]*.

**Phases 6–7 result.** Decision D4: targeting by field type is not worth it. Targeted rules earn 9–10% less out of sample, and 100 kg/ha at V6 has a value-cost ratio of 3.4 or more in every type at current prices *[Notebook 6]*. A two-question rule (altitude and the farmer's fertility rating) places 99.5% of fields in their type. The offline decision tool leads with the single recommendation and checks it at the officer's own prices *[Notebook 7]*. Remaining deliverables: the analysis report and the client deck.

## 9. Assumptions

1. **Project 1's cleaning holds.** The combined dataset, flags and treatment coding from `maize-yield-optimization` are used as they are.
2. **Field attributes describe the whole field.** Each field's four plots share its altitude, soil and slope values, so field type is assigned per field, not per plot.
3. **Treatments were randomised within fields.** Comparing plots within one field estimates the treatment effect without bias from field conditions. Differences between fields in that effect are therefore interpreted as differences in response.
4. **Visual soil and slope observations are consistent enough to group on.** They were recorded by different enumerators across seasons. The agronomists will be asked to confirm the category merges.
5. **The synthetic yields contain no field-level response pattern.** In the synthetic data, yields were simulated from mega-environment, season, treatment and field effects only *[P1 README §What drives yield?]*. On this sample, a finding of "no difference by field type" is expected and correct. A copy with an injected, known response pattern is used to show the method finds real differences when they exist. Results on the real trial data may differ.
6. **Prices.** The economics reuses project 1's 2022 and 2026 Rwandan price scenarios (subsidised and unsubsidised Urea), and the tool accepts user-entered prices.

## 10. Constraints and risks

| Risk / constraint | Impact | Mitigation |
|---|---|---|
| Trial data is confidential | Can't be published or sent to external services | Same setup as project 1: raw data git-ignored, a synthetic sample published, coordinates rounded to ~1 km on maps |
| Clusters just reproduce mega-environment | Typology adds nothing new | Measure the overlap (ARI); run without `agzone`; report honestly if overlap is high |
| Unstable clusters | Advice built on groups that won't recur next season | Bootstrap and season hold-out checks; phase 3 gate |
| Single-plot response per field is noisy | Field-level estimates could overstate differences | Pool by type; honest intervals; known-truth simulation; avoid advice for individual fields |
| Small field types (< 30 fields) | Wide intervals; no usable advice | Minimum type size when choosing the typology; flag as a priority for new trials |
| Variables missing by season | Bias towards seasons with full data | Core vs. extended feature sets; sensitivity analysis |
| Testing many types and treatments | False positives | Holm correction; a pre-specified main test (field type × treatment interaction) |
| Targeted advice is too complex to apply in the field | Low uptake | Classifier limited to on-farm observations; shallow-tree option; usability review with extension officers |

## 11. Decision points and open items

| # | Item | Owner | When / status |
|---|---|---|---|
| D1 | Cluster on the core feature set (all seasons) or the extended set (more detail, fewer fields)? | Analyst, agronomists | **Decided:** core set is the main set; extended set is a sensitivity check *[Notebook 1 §2]* |
| D2 | Approve category merges for `soil_color`, `fert_rank` and the other categorical features | Agronomists | **Proposed**, awaiting sign-off; lower-slope positions stay rare and are referred to the agronomists *[Notebook 1 §3]* |
| D3 | Include `agzone` in clustering, or keep it only for comparison? | Analyst, R&D lead | **Decided:** included (ARI below the 0.5 cut-off) *[Notebook 1 §4]*. Notebook 02 found that with agro-zone, PAM's types largely reproduce the agro-zones; without it, they follow soil colour *[Notebook 2 §7]*. Notebook 03 compares the shortlist with agro-zone itself as the grouping |
| D4 | What extra gain makes targeted advice worth the added complexity? (proposed: ≥ 10% higher net benefit, or a VCR below 2 for some type under the uniform rule) | R&D lead | **Decided: not worth it.** Out of sample, targeted rules earn 9–10% *less* than D everywhere, and D's VCR is 3.4 or more in every type at current prices *[Notebook 6 §4]* |
| O1 | Confirm which field variables enumerators can reliably collect every season | Field / M&E team | Phase 1 |
| O2 | Run CHIRPS and SoilGrids enrichment on the real data (carried over from project 1) | Analyst | Phase 1 |

## 12. Approval

| Role | Name | Date |
|---|---|---|
| R&D lead, Evergreen | | |
| Analyst | Vincent Okumu | |

---


