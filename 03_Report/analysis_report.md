# Who responds to Urea? Field typology and targeted fertilizer advice

**Analysis report for Evergreen Global R&D**  
Vincent Okumu · November 2026 · [Project charter](../00_Project_Management/project_charter.md) · [Decision tool](decision_tool/index.html) · Follow-up to [`maize-yield-optimization`](https://github.com/Vin-Okumu/maize-yield-optimization)

> **Data note.** The original trial data is confidential, so this report is based on the **synthetic dataset** from project 1, which has the same structure, variables and data-quality problems. Every number, table and chart below comes from that synthetic data. In the synthetic data, yields were simulated from mega-environment, season, treatment and field effects only *[P1 README, "What drives yield?"]*, so the correct answer to "do fields respond differently?" is *no*. The results demonstrate the method and the deliverables; they are not Evergreen's actual findings.

**Citation key.** *[NB04 §7]* = notebook 04, section 7, in [`02_Notebooks/`](../02_Notebooks). *[P1 …]* = project 1's published documents. Every number below is taken from one of these; none comes from analysis outside the notebooks.

---

## Summary

**Recommendation: keep one rule for every field: 100 kg/ha of Urea, all at V6.**

Project 1 recommended 100 kg/ha at V6 for all fields. This project asked whether that single rule hides fields that gain little from the extra Urea, or fields that could gain more.

* **Evergreen's fields fall into three types, defined by two observations.** Fields the farmer rates *high fertility*, other fields above about 1,890 m, and other fields below that. It is the only grouping of the three candidates that held up under resampling and across seasons *[NB03]*.
* **The extra Urea pays off about equally in all three types.** D (100 kg/ha at V6) adds **0.49–0.59 t/ha** over the current 50 kg/ha in every type *[NB04 §4]*. The one test that suggested a difference (p = 0.047) depends on a single implausible 55 t/ha record; without it, p = 0.385 *[NB04 §7]*.
* **The trial could have seen a real difference.** It would detect about **0.49 t/ha** of extra response in the smallest type 80% of the time, with a 3% false-positive rate *[NB05 Part A]*. Differences that large are unlikely; smaller ones cannot be ruled out.
* **Field-by-field advice is not supported.** A causal forest needs differences of about 1.5 t/ha to find them in a trial of this size, and on the real data its predictions point the wrong way *[NB05 Part B]*.
* **Targeting would cost money.** One rule earns farmers about **158,000 RWF/ha** more than current practice at today's subsidised prices. Advice tailored to field type earns about **9–10% less** when tested on fields it wasn't chosen on *[NB06 §3]*. Decision D4: keep the uniform rule *[NB06 §4]*.
* **Watch the subsidy.** At current prices the value-cost ratio of D is 3.4–4.1 in every type. At 2022 unsubsidised Urea prices it falls below 2 in two of the three types *[NB06 §2]*.

The [decision tool](decision_tool/index.html) puts this in an extension officer's hands. It works offline, checks the recommendation at the officer's own prices, and places a field in its type with two questions *[NB07]*.

---

## 1. Objectives

The charter set three objectives, each framed as a question an Evergreen executive would ask *[Charter §3]*.

| # | Objective | Executive question | Answered in |
|---|---|---|---|
| 1 | Field typology | *"Are our farms really divided the way our mega-environments say?"* | §4.1–4.2 |
| 2 | Urea response by field type and by field | *"Where is '100 kg at V6' wasting farmers' money, and where could it earn more?"* | §4.3–4.5 |
| 3 | Targeted advice, usable in the field | *"If we target advice, do farmers earn more, and can extension officers apply it?"* | §4.6–4.8 |

## 2. Data

This project reuses project 1's cleaned, flagged, combined dataset rather than redoing that work: 1,590 plots in 397 field-seasons over three seasons (21A, 22A, 22B), with four plots per field, one per treatment *[P1 Report §2]*.

| Code | Treatment |
|---|---|
| A | 50 kg/ha Urea, all at V6 (baseline, current practice) |
| B | 100 kg/ha, half at planting, half at V6 |
| C | 100 kg/ha, half at V6, half at V10 |
| D | 100 kg/ha, all at V6 (project 1 recommendation) |

Four features of the data shaped the design:

* **Every field appears in one season only** *[NB01 §1]*. Field and season effects cannot be separated within a field.
* **Slope position, soil depth and rockiness were not recorded in 22B** and are missing for about four in ten 22A fields. The extended feature set would keep only 170 of 397 fields, none from 22B, so clustering uses the **core set**: altitude, slope, landscape position, soil colour and the farmer's fertility rating, all complete for all 397 fields *[NB01 §2]*.
* **One plot per treatment per field.** A single field's response to Urea rests on one plot-versus-plot difference, which varies by 1.11 t/ha (SD) between fields *[NB05 B1]*.
* **One implausible 55 t/ha yield** (project 1's probable entry error) sits in a C plot. As in project 1, every key result is reported with and without it.

<p align="center"><img src="figures/nb01_missingness_by_season.png" width="70%" alt="Share of fields missing each feature, by season"></p>

The synthetic sample was rebuilt **without** project 1's CHIRPS and SoilGrids enrichment, because its coordinates are made up *[P1 README, "About the limits"]*. Soil checks therefore use measured pH only.

## 3. Methods

The rules for every decision were fixed **before** each notebook was run and recorded in [`config.py`](../src/typology/config.py). Thresholds included the rarity cut-off, stability gates, significance levels and the targeting threshold. Where a rule had to change after it was set, §5 says so.

| Phase | Notebook | Methods |
|---|---|---|
| Feature design | 01 | Missingness by season; rare categories merged by agronomic family; agro-zone overlap with mega-environment (ARI, Cramér's V); altitude GPS errors filled from cell medians; fertility rating vs. measured pH (Kruskal–Wallis, Spearman) |
| Typology | 02 | Gower distance; PAM (FasterPAM); k-prototypes; FAMD + HDBSCAN; silhouette on one common distance; gap statistic; shortlist rule |
| Validation | 03 | 200-resample bootstrap stability (Hennig's clusterwise Jaccard); season hold-out; comparison with agro-zone and mega-environment; phase 3 gate |
| Response by type | 04 | Linear mixed model, yield ~ treatment × grouping + season + (1 \| field), by maximum likelihood; likelihood-ratio tests; Holm-corrected gains; model-free paired cross-check |
| Response by field | 05 | Known-truth simulation and power (100 repetitions × 5 effect sizes); cross-fitted causal forest (econml) with calibration test (BLP), group gains (GATES), Qini curves and SHAP |
| Economics | 06 | Value-cost ratio and net benefit by type with within-type resampling; uniform vs. targeted rules, cross-validated (5 folds × 20 repeats), including a depth-2 policy tree; decision D4 |
| Advice | 07 | Shallow decision tree vs. gradient boosting (repeated stratified CV); missing-answer test; offline decision tool |

All notebooks run on the `maize-typology` environment (Python 3.13.18). `run_pipeline.py` reproduces every key table byte for byte, and 52 tests check the code on the synthetic sample.

## 4. Results

### 4.1 Field typology

**The data support only weak groupings, and each method's groups follow mostly one feature** *[NB02]*.

* **Two categorical features dominate the distance between fields.** Agro-zone contributes 34% of the average Gower distance and soil colour 25%; altitude, slope and fertility rating about 11% each *[NB02 §2]*.
* **Structure is weak.** Inside the charter's range of 3–6 types, the best silhouette is 0.29. By Kaufman and Rousseeuw's rule of thumb that is "weak structure" at best *[NB02 §6]*.
* **The three methods do not agree.** The best agreement between methods at the same number of types is ARI 0.31, against the 0.6 required. FAMD + HDBSCAN left 20% of fields without a type and was not eligible *[NB02 §5–6]*.
* **With agro-zone included, PAM's types largely reproduce the agro-zones** (ARI up to 0.72). Without agro-zone they follow soil colour instead *[NB02 §7]*.

<p align="center"><img src="figures/nb02_gower_distance.png" width="85%" alt="Distribution of Gower distances and each feature's share of the distance"></p>

Three candidates were shortlisted: PAM with 6 types, PAM with 5, and k-prototypes with 3 *[NB02 §8]*.

### 4.2 Validation: one stable typology

**Only k-prototypes with three types is stable, and it is not a disguised version of an existing grouping** *[NB03]*.

| Candidate | Weakest type, bootstrap Jaccard | 22B hold-out, ARI | ARI with agro-zone | Gate |
|---|---:|---:|---:|---|
| PAM, 6 types | 0.54 | 0.64 | 0.72 | fails (stability) |
| PAM, 5 types | 0.40 | 0.53 | 0.68 | fails |
| **k-prototypes, 3 types** | **0.98** | **1.00** | **0.18** | **passes** |

<sub>Gate: weakest type ≥ 0.60 and 22B hold-out ≥ 0.6; a winner with ARI ≥ 0.6 against agro-zone would have been replaced by agro-zone itself *[NB03 §6]*.</sub>

The types that passed are two simple splits *[NB03 §7]*:

| Type | Fields | Description |
|---|---:|---|
| 0 | 128 | Not rated high fertility; altitude 1,877–2,537 m |
| 1 | 207 | Not rated high fertility; altitude 1,224–1,886 m |
| 2 | 62 | Rated **high fertility** by the farmer; any altitude (1,382–2,551 m) |

That explains both their stability and their low silhouette (0.22). A cut on altitude plus a yes/no rating re-forms in every resample, but fields near the cut sit close to fields on the other side. The stable parts of the PAM candidates were single agro-zones; the rest dissolved in about half the resamples *[NB03 §2]*.

<p align="center"><img src="figures/nb03_stability.png" width="95%" alt="Bootstrap stability of each type for the three candidates"></p>

The plan before notebook 03 ran expected the agro-zone rule to send agro-zone itself forward. The opposite happened, and the report records it as a wrong prediction, not a design choice.

### 4.3 Response to Urea by field type

**D adds about half a tonne in every type; there is no credible evidence that the response differs between types** *[NB04]*.

| | All plots (main) | Without the flagged plot |
|---|---:|---:|
| Field type × treatment, p | 0.047 | 0.385 |
| D vs A, type 0 (t/ha) | +0.51 (0.16 to 0.87) | +0.51 (0.32 to 0.71) |
| D vs A, type 1 (t/ha) | +0.59 (0.31 to 0.87) | +0.59 (0.43 to 0.74) |
| D vs A, type 2 (t/ha) | +0.49 (−0.02 to 1.01) | +0.49 (0.21 to 0.78) |

<sub>Mixed model with a field random intercept; 95% CIs; Holm correction across 12 comparisons *[NB04 §4, §7]*.</sub>

* **The pre-specified test is nominally significant (p = 0.047), but only because of one plot.** The flagged 55 t/ha entry sits in type 2 under C, where it doubles C's apparent gain (+1.05 t/ha against +0.26 without it) *[NB04 §4, §7]*.
* **No grouping lets response differ enough to be worth the extra parameters.** The AIC gain from the interaction is +0.8 for field type, −2.6 for mega-environment and −17.7 for agro-zone, all below the threshold of 2, and negative for all under BIC *[NB04 §5]*.
* **The model matches project 1.** The mega-environment × treatment test gives p = 0.082, against project 1's reported p = 0.08 *[NB04 §5; P1 README]*. A model-free paired cross-check agrees with the model to within 0.01 t/ha *[NB04 §6]*.
* **One result runs the other way.** Field type × treatment *on top of* mega-environment gives p = 0.058 with the flagged plot and p = 0.035 without it. It gives a different answer under each data version, and one p-value near 0.035 among several tests is within what chance produces, so it is not treated as evidence *[NB04 §7]*.

<p align="center"><img src="figures/nb04_sensitivity.png" width="95%" alt="Gain by field type, with and without the flagged plot"></p>

### 4.4 Could the trial have seen a difference?

**Yes, if it is about half a tonne or more** *[NB05 Part A]*.

The simulation shuffled the field-type labels, so that no real difference existed. It then added an extra δ t/ha to D in type 2, the smallest type (62 fields), and re-ran notebook 04's main test 100 times for each δ.

| Extra gain injected | 0 | 0.25 | 0.50 | 0.75 | 1.00 t/ha |
|---|---:|---:|---:|---:|---:|
| Share of runs detecting it | 3% | 26% | 82% | 100% | 100% |

The 3% at δ = 0 is the false-positive rate, in line with the 5% expected, so the simulation is valid. The **minimum detectable difference is about 0.49 t/ha** at 80% power. D's average gain is about 0.55 t/ha, so the trial would reliably notice a type in which D's gain was roughly double the others'. It could miss a difference of a quarter of a tonne.

<p align="center"><img src="figures/nb05_power_curve.png" width="70%" alt="Power of the field type by treatment test"></p>

### 4.5 Response field by field

**Not supported in a trial of this size** *[NB05 Part B]*.

A cross-fitted causal forest estimated each field's own gain from D over A from its altitude, slope, fertility rating, landscape, soil colour, agro-zone, mega-environment and season.

* **Method check, run first.** With +1.0 t/ha injected into type 2, the forest ranked those fields highest (58 of 62 in the top third), but the calibration test fell just short (p = 0.054) and the top-versus-bottom difference was not significant. It passed at +1.5 and +2.0 t/ha *[NB05 B2]*. Under the pre-set rule, the real-data result is therefore **uninformative** about differences smaller than about 1.5 t/ha.
* **Real data.** The forest's predictions spread by only 0.07 t/ha, and out of sample they point the wrong way. The calibration slope is −1.65, and fields predicted to gain most actually gained *less* (+0.46 vs +0.73 t/ha for the bottom third). The Qini curve runs below random *[NB05 B3]*. This is what a model fitted to noise looks like.
* **What the model uses.** SHAP shows altitude and slope carry most of the forest's predictions, at about 0.03 t/ha each. Because the predictions don't hold up on held-out fields, this describes the model, not what drives the response *[NB05 B4]*.

<p align="center"><img src="figures/nb05_gates.png" width="90%" alt="Observed gain by thirds of predicted gain, simulated and real data"></p>

The lesson for trial design: testing a few groups chosen in advance needed a difference of about 0.49 t/ha; searching field by field needed about three times that.

### 4.6 Does targeting pay? Decision D4

**No. One rule for everyone earns the most** *[NB06]*.

Every field received all four treatments, so a rule's net benefit on a field is that field's own observed outcome under the treatment the rule assigns. The targeted rules were always chosen on other fields (5 folds × 20 repeats).

| Rule (current 2026 subsidised prices) | Net benefit over current practice, RWF/ha | vs. D everywhere |
|---|---:|---:|
| A everywhere (current practice) | 0 | – |
| **D everywhere** | **157,714** (114,140 to 201,289) | – |
| Best treatment per field type | 143,484 | −9.0% (difference CI −27,061 to −1,400) |
| Depth-2 policy tree | 142,538 | −9.6% (difference CI −30,250 to −102) |

<sub>*[NB06 §3]*. 392 fields with all four plots.</sub>

**Why the targeted rules lose: the "winner's curse".** On all the data, the best-per-type rule picks C for high-fertility fields, because of the single 55 t/ha plot. On held-out high-fertility fields, C does worse than D. Scored on the same data that chose it, the targeted rule would have looked better than D. Without the flagged plot, the in-sample best treatment is D in every type, and the targeted rule still earns 1.5% less *[NB06 §7]*.

**Decision D4** *[NB06 §4]*. Targeting would be worth it if a targeted rule earned ≥ 10% more out of sample with an interval excluding 0, or if D were unprofitable in some type at current prices. Neither holds. The best targeted rule earns 9% *less*, and D's lowest value-cost ratio at current prices is 3.4, with at most a 6.5% chance of falling below 2. **The uniform recommendation stands.**

<p align="center"><img src="figures/nb06_policy_comparison.png" width="75%" alt="Net benefit of each rule at current prices"></p>

### 4.7 Prices and the subsidy

**At today's prices D pays in every type; without the subsidy it doesn't** *[NB06 §2, §5]*.

| Value-cost ratio of D | Type 0 | Type 1 | Type 2 |
|---|---:|---:|---:|
| Current, subsidised Urea (2026) | 3.7 | 4.1 | 3.4 |
| Trial period, subsidised Urea (2022) | 3.2 | 3.5 | 2.9 |
| Trial period, **unsubsidised** Urea (2022) | **1.9** | 2.1 | **1.7** |

At 2022 unsubsidised prices, D is **unprofitable** in types 0 and 2, meaning a ratio below 2 that is more likely than not (57% and 72% chance), and marginal in type 1 (34% chance below 2). With subsidised prices, the 2022 ratios are close to project 1's 3.4 for all fields *[P1 README, "At a glance"]*. The subsidised Urea price is RWF 754/kg in 2022 and RWF 1,090/kg in 2026 *[Sources]*.

With maize at RWF 400/kg, D stays above a ratio of 2 until Urea costs about **RWF 1,835/kg** in type 2, 2,042 in type 0 and 2,256 in type 1. That is roughly 1.7–2.1 times today's subsidised price. **High-fertility fields have the least headroom.**

<p align="center"><img src="figures/nb06_price_sensitivity.png" width="70%" alt="Value-cost ratio of D against Urea price by field type"></p>

### 4.8 Field classifier and decision tool

**Two questions place a field in its type; the tool leads with the single recommendation** *[NB07]*.

* A shallow decision tree and gradient boosting both place **99.5%** of fields in the right type, so the tree is used. That is expected rather than impressive: the types were built from these splits *[NB07 A1]*.
* **The rule:** rated high fertility → type 2; otherwise above about 1,893 m → type 0; otherwise type 1. Slope, landscape, soil colour and agro-zone add nothing. Without the fertility rating, accuracy falls to 83%; without altitude, to 90% *[NB07 A2–A3]*.

<p align="center"><img src="figures/nb07_missing_answers.png" width="70%" alt="Classifier accuracy when one observation is missing"></p>

The **[decision tool](decision_tool/index.html)** is a single offline page with four parts:

1. The recommendation.
2. A price check: the value-cost ratio with its range, the chance it falls below 2, net benefit and break-even Urea price for each type, at preset or officer-entered prices.
3. The two-question field-type helper, which flags high-fertility fields as the least-certain group.
4. A cited evidence summary.

It was checked in a browser in light and dark mode and at phone width. Its default prices reproduce notebook 06's figures, and switching to 2022 unsubsidised prices reproduces notebook 06's "unprofitable" verdicts *[NB07 B]*.

## 5. What changed during the analysis

Rules were fixed before each notebook ran, but six things had to change and three statements had to be corrected. They are listed here because each one affects how far the results can be trusted.

| What changed | Why | Effect on the results | Where |
|---|---|---|---|
| Synthetic input rebuilt **without** SoilGrids values | The first version carried SoilGrids soil data looked up at the sample's made-up coordinates | Soil checks use measured pH only; no other result affected | NB01, changelog 0.2.0 |
| Heatmap colour scale changed | The chart-colour validator found the lightest cells too close to the white page (1.25:1) | Two figures redrawn; no numbers changed | NB01, changelog 0.3.0 |
| Rule for comparing groupings (notebook 04, rule 3) | As first written it compared whole-model AIC, which mostly rewards explaining yield *level*; a dry run showed this. Refined to the AIC gain from the interaction before write-up | Mega-environment would otherwise have "won" for the wrong reason; with either rule, no grouping's interaction is worth its parameters | NB04 transparency note |
| Mixed-model optimiser | L-BFGS hit a singular matrix; switched to statsmodels' default, as in project 1 | Same likelihood; the mega-environment test reproduces project 1's p = 0.08 | NB04, changelog 0.5.0 |
| **Power simulation method** | The agreed plan resampled fields with replacement. The first full run **failed its own validity check: 37% false positives** at δ = 0, because duplicated fields look independent and resamples keep chance differences between types. Replaced by shuffling field-type labels | False-positive rate 3%; minimum detectable difference 0.49 t/ha. The invalid run would have reported 0.34 t/ha. Rejected results kept on file | NB05 method note, `nb05_power_bootstrap_rejected.csv` |
| SHAP explainer | econml's built-in SHAP values did not add up to the forest's own predictions (errors up to 1.3 t/ha) and would have ranked soil colour second. Replaced by a model-agnostic explainer whose values add up exactly | Altitude and slope lead at about 0.03 t/ha each; soil colour drops to a minor role | NB05 B4 |
| Statement corrected: charter background | An early charter draft said V6 + V10 ranked above D in Transitional fields, read from a project 1 table that still included the 55 t/ha entry. Project 1's published report shows D first everywhere | Charter corrected before any analysis | Charter §1 |
| Statement corrected: notebook 03 expectation | The plan predicted agro-zone would go forward; k-prototypes passed instead | Recorded as a wrong prediction (§4.2) | NB03 findings |
| Process issue: notebook kernel | Notebook 05's first run started the base Python (no econml) and failed; all later runs name the `maize-typology` kernel | None; every published notebook records Python 3.13.18 | Changelog 0.6.0 |

## 6. Limitations

* **Synthetic data.** The sample's yields contain no field-level response pattern by construction *[P1 README]*. "No difference" is the expected answer here; on the real trial data the same pipeline may find otherwise.
* **One plot per treatment per field.** Each field's response is a single noisy difference (SD 1.11 t/ha between fields). This, more than the number of fields, is what limits field-level advice *[NB05]*.
* **One season per field.** Field and season effects cannot be separated within a field *[NB01 §1]*.
* **The fertility rating is the farmer's own judgement.** It defines one of the three types, but it matches measured pH only loosely: pH differs by rating, with a weak positive correlation, and the smallest "less than medium" group runs the other way *[NB01 §6]*.
* **Partial budget.** Labour, transport and risk are not costed, as in project 1. Prices are three published scenarios *[Sources]*.
* **The trial-size figures in §7 are square-root-rule approximations**, not a formal power analysis *[NB06 §6]*.
* **Category merges await agronomist sign-off** (decision D2), including the brown/grey/yellow soil group, which is a statistical convenience rather than an agronomic class *[NB01 §3]*.

## 7. Recommendations and next steps

1. **Keep one recommendation: 100 kg/ha of Urea, all at V6, for every field type.** It earns farmers about 158,000 RWF/ha more than current practice at today's subsidised prices, and no targeted rule does better *[NB06]*.
2. **Don't promote planting + V6 (B).** It never pays (value-cost ratio below 1 in every type). Don't promote V6 + V10 (C) either: it gains less than V6 alone in every type once the flagged record is set aside *[NB04 §7; NB06 §2]*.
3. **Monitor the maize-to-Urea price ratio.** At 2022 unsubsidised prices the recommendation was unprofitable in two of the three field types and only marginal in the third, and high-fertility fields have the least headroom *[NB06 §2, §5]*. The decision tool lets officers check this at local prices.
4. **Design the next trial for the question that remains open.** If Evergreen wants to know whether high-fertility fields respond differently, add high-fertility-rated fields, roughly four times today's 60, to detect a 0.25 t/ha difference. For field-level advice, put **several plots of each treatment in each field**, about nine times the information per field *[NB06 §6]*. These are approximate scale-ups.
5. **Ask the agronomists to sign off the category merges** (decision D2) and the lower-slope group they were referred *[NB01 §3]*.
6. **Re-run on the real trial data.** Copy project 1's confidential combined dataset with `scripts/import_project1_data.py --data raw`, then run `run_pipeline.py`. Every rule, gate and check applies unchanged.

## Sources

**Prices** (as in project 1)
* Urea, 2022: [AGRA Price & Policy Monitor, August 2022](https://agra.org/archive/wp-content/uploads/2022/09/Price-and-Policy-Monitor-August-edition-5.pdf): RWF 1,257/kg market price, RWF 754/kg to farmers after subsidy.
* Maize farm-gate price, 2022: [MINICOM via Tridge, February 2022](https://www.tridge.com/news/rwanda-govt-raises-maize-prices-to-offset-farmers-): RWF 237/kg.
* Urea, 2026: [The New Times, July 2026](https://www.newtimes.co.rw/article/37366/news/agriculture/how-rwandas-fertiliser-subsidy-scheme-works/amp): farmers pay RWF 1,090/kg after a 45% subsidy.
* Maize farm-gate minimum: [MINICOM via Milling MEA, 2024](https://millingmea.com/?p=2019330): RWF 400/kg.

**Methods**
* Athey, S. & Wager, S. (2021). Policy learning with observational data. *Econometrica* 89(1), 133–161.
* Burnham, K. P. & Anderson, D. R. (2002). *Model Selection and Multimodel Inference*, 2nd ed. Springer.
* Campello, R., Moulavi, D. & Sander, J. (2013). Density-based clustering based on hierarchical density estimates. *PAKDD 2013*, LNCS 7819, 160–172.
* Chernozhukov, V., Demirer, M., Duflo, E. & Fernández-Val, I. (2018). Generic machine learning inference on heterogeneous treatment effects in randomized experiments. NBER Working Paper 24678.
* Gower, J. C. (1971). A general coefficient of similarity and some of its properties. *Biometrics* 27(4), 857–871.
* Hennig, C. (2007). Cluster-wise assessment of cluster stability. *Computational Statistics & Data Analysis* 52(1), 258–271.
* Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics* 6, 65–70.
* Huang, Z. (1998). Extensions to the k-means algorithm for clustering large data sets with categorical values. *Data Mining and Knowledge Discovery* 2(3), 283–304.
* Kaufman, L. & Rousseeuw, P. J. (1990). *Finding Groups in Data*. Wiley.
* Lundberg, S. M. & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS 30*.
* Pagès, J. (2004). Analyse factorielle de données mixtes. *Revue de Statistique Appliquée* 52(4), 93–111.
* Schubert, E. & Rousseeuw, P. J. (2021). Fast and eager k-medoids clustering. *Information Systems* 101, 101804.
* Tibshirani, R., Walther, G. & Hastie, T. (2001). Estimating the number of clusters in a data set via the gap statistic. *Journal of the Royal Statistical Society B* 63(2), 411–423.
* Wager, S. & Athey, S. (2018). Estimation and inference of heterogeneous treatment effects using random forests. *Journal of the American Statistical Association* 113(523), 1228–1242.

<sub>**Use of AI tools.** Claude (Anthropic) was used to help plan the analysis, write the `src/typology` code, notebooks and tests, and draft this report. All analytical choices and results were reviewed by the analyst.</sub>
