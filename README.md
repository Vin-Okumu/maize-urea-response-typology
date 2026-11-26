<p align="center">
  <img src="04_Images/Cover.png" width="100%" alt="Who responds to Urea? One rule for every field: 100 kg/ha at V6 adds 0.49 to 0.59 t/ha in each field type">
</p>

<h1 align="center">Who responds to Urea?</h1>

<p align="center">
  <b>Field typology and targeted fertilizer advice for Evergreen's maize trials in Rwanda</b><br>
  Python · Clustering on mixed data · Mixed-effects models · Causal ML · Policy economics
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-blue">
  <img src="https://img.shields.io/badge/status-analysis%20complete-brightgreen">
  <img src="https://img.shields.io/badge/tests-pytest-brightgreen">
  <img src="https://img.shields.io/badge/license-MIT-lightgrey">
</p>

> **Status: analysis complete.** Read the **[analysis report](03_Report/analysis_report.md)** for the full account, or open the **[decision tool](03_Report/decision_tool/index.html)**. The [project charter](00_Project_Management/project_charter.md) sets out the objectives and plan. The client deck is still to come.

> **About the data.** The original trial data is confidential, so this repository runs on the **synthetic dataset** from [`maize-yield-optimization`](https://github.com/Vin-Okumu/maize-yield-optimization), which has the same structure and data-quality problems. Results will show the method, not Evergreen's actual findings.

---

## Where this starts

The first project, [`maize-yield-optimization`](https://github.com/Vin-Okumu/maize-yield-optimization), found that **100 kg/ha of Urea, all at V6** gave **+0.55 t/ha** over the current 50 kg/ha and returned **3.4 francs** of maize per franc of extra Urea. It ranked first in every mega-environment, so Evergreen now gives one recommendation everywhere. The treatment × mega-environment interaction, however, was borderline (**p = 0.08**). *[Project 1 README, "At a glance" and "The key result"]*

So the average answer is settled. This project asks whether it hides fields that gain little from the extra Urea, or fields that gain much more.

## Objectives

| # | Objective | The executive's question |
|---|---|---|
| **1** | **Field typology:** group the trial fields by altitude, soil, slope, agro-zone and fertility rating, and compare the groups with the mega-environments | *"Are our farms really divided the way our mega-environments say?"* |
| **2** | **Urea response by field type and by field:** find where the extra Urea is wasted or under-used | *"Where is '100 kg at V6' wasting farmers' money, and where could it earn more?"* |
| **3** | **Targeted advice:** test whether it pays more than one rule for everyone, and make it usable in the field | *"If we target advice, do farmers earn more, and can extension officers apply it?"* |

Success measures, scope, risks and decision points are in the [charter](00_Project_Management/project_charter.md).

## Progress

**Feature design (notebook 01).** Every trial field appears in one season only. Three field descriptors (slope position, soil depth, rockiness) were not recorded in 22B, so clustering uses the **core set** recorded for all 397 fields: altitude, slope, landscape position, soil colour and the farmer's fertility rating. Rare categories are merged by agronomic family, pending agronomist sign-off. Agro-zone is strongly associated with mega-environment but not the same (ARI 0.46), so it is included in the clustering and tested in and out. *[NB01 Findings]*

**Field typology (notebook 02).** Three methods were compared on one yardstick. Structure is weak (silhouettes of 0.29 or lower in the 3–6 range) and the methods don't agree (best ARI 0.31). Each method's types follow mostly one feature. With agro-zone included, PAM's types largely reproduce the agro-zones (ARI up to 0.72); without it, they follow soil colour. Three candidates go to the stability tests: PAM k = 6, PAM k = 5 and k-prototypes k = 3. Notebook 03 will also compare them with simply using agro-zone as the grouping. *[NB02 Findings]*

**Typology validation (notebook 03).** Only **k-prototypes k = 3** is stable (weakest type: bootstrap Jaccard 0.98) and holds for a season left out (22B hold-out ARI 1.00). It overlaps little with agro-zone (ARI 0.18), so it passes the phase 3 gate and goes forward to the response analysis. The PAM candidates fail: their stable parts are single agro-zones. The three types follow two simple rules: fields the farmer rates *high* fertility; other fields above about 1,880 m; other fields below it. An extension officer can apply that with a GPS reading and one question. *[NB03 Findings]*

**Response by field type (notebook 04).** **100 kg/ha at V6 (D) adds 0.49–0.59 t/ha in every field type**, close to project 1's +0.55 t/ha overall. The pre-specified field type × treatment test reaches p = 0.047, but only because of one implausible 55 t/ha plot; without it, p = 0.385. No grouping (field type, mega-environment or agro-zone) lets the response differ enough to be worth the extra parameters. There is no credible evidence that response to Urea differs between field types, so project 1's single recommendation holds for all of them. *[NB04 Findings]*

**Response by field (notebook 05).** A known-truth simulation shows the trial **could detect about 0.49 t/ha of extra gain** from D in the smallest field type (80% power, 3% false-positive rate), so differences of half a tonne or more would most likely have been seen. A causal forest looking for differences field by field needs about 1.5 t/ha to pass its own check, and on the real data its predictions point the wrong way. In a trial of this size, testing a few groups chosen in advance is far more sensitive than searching field by field. The simulation's first version gave a 37% false-positive rate; the notebook explains the fix. *[NB05 Findings]*

**Targeting economics (notebook 06).** At current subsidised prices, **100 kg/ha at V6 pays in every field type** (value-cost ratio 3.4–4.1) and earns farmers about **158,000 RWF/ha** more than current practice. Scored on fields they weren't chosen on, both targeted rules (best treatment per type, and a policy tree) earn **about 9–10% less** than one rule for everyone. The in-sample appeal of "C for high-fertility fields" comes from one implausible plot. Decision D4: **keep the uniform recommendation.** Without the Urea subsidy (2022 unsubsidised prices), the extra Urea becomes unprofitable in two of the three types and only marginal in the third. *[NB06 Findings]*

**Classifier and decision tool (notebook 07).** Two questions, altitude and the farmer's fertility rating, place 99.5% of fields in the right type. The rule: rated high fertility → type 2; otherwise above about 1,893 m → type 0; otherwise type 1. The **[decision tool](03_Report/decision_tool/index.html)** is a single offline page for extension officers. It leads with the one recommendation, checks it at the officer's own Urea and maize prices (value-cost ratio, the chance it falls below 2, net benefit, break-even Urea price), and optionally places the field in its type. *[NB07 Findings]*

## Notebooks

| Notebook | Objective | What's inside | Status |
|---|:---:|---|:---:|
| [01 Feature design](02_Notebooks/01_feature_design.ipynb) | 1 | Field variables, missingness by season, category merges, agro-zone overlap, fertility rating vs. pH | **done** |
| [02 Field typology](02_Notebooks/02_field_typology.ipynb) | 1 | k-prototypes, PAM on Gower distance, FAMD + HDBSCAN; gap statistic; agro-zone sensitivity | **done** |
| [03 Typology validation](02_Notebooks/03_typology_validation.ipynb) | 1 | Bootstrap stability, season hold-out, comparison with agro-zone and mega-environment, phase 3 gate, type profiles | **done** |
| [04 Response by field type](02_Notebooks/04_response_by_field_type.ipynb) | 2 | Mixed model with field type × treatment; gains by type; field type vs. mega-environment and agro-zone; sensitivity to the flagged yield | **done** |
| [05 Response by field](02_Notebooks/05_field_level_response.ipynb) | 2 | Known-truth simulation and power, causal forest with calibration test, group gains, Qini curves, SHAP | **done** |
| [06 Targeting economics](02_Notebooks/06_targeting_economics.ipynb) | 3 | VCR and net benefit by type, cross-validated uniform vs. targeted rules, decision D4, price sensitivity, trial priorities | **done** |
| [07 Classifier and advisory](02_Notebooks/07_field_classifier_and_advisory.ipynb) | 3 | Field-type classifier, missing-answer test, offline decision tool, headline results | **done** |

<details>
<summary><b>Run it yourself</b></summary>

```bash
git clone https://github.com/Vin-Okumu/maize-urea-response-typology.git
cd maize-urea-response-typology
conda env create -f environment.yml
conda activate maize-typology
python -m ipykernel install --user --name maize-typology --display-name "Python (maize-typology)"   # notebook kernel, once

python run_pipeline.py      # runs every step built so far
pytest -q                   # runs the tests
jupyter lab                 # notebooks 01 → 07
```

The synthetic input (`01_Data/sample/combined_dataset.csv`) is committed, so nothing else is needed. To rebuild it, or to use the confidential data, see [`01_Data/README.md`](01_Data/README.md).
</details>

<details>
<summary><b>Repository structure</b></summary>

```
maize-urea-response-typology/
├── 00_Project_Management/   project charter
├── 01_Data/
│   ├── sample/              synthetic combined dataset from project 1 (committed)
│   ├── raw/                 real combined dataset (git-ignored)
│   ├── processed/           field tables, typology (generated, git-ignored)
│   ├── external/            CHIRPS / SoilGrids extracts (git-ignored)
│   └── data_dictionary.md
├── 02_Notebooks/            01–07 analysis walkthrough
├── 03_Report/
│   ├── figures/  tables/
│   ├── decision_tool/       offline HTML advisory tool
│   └── reports/             client deck
├── 04_Images/               banners
├── scripts/                 import of project 1's combined dataset
├── src/typology/            config · data · typology · response · advisory
├── tests/
├── run_pipeline.py
├── environment.yml · requirements.txt
└── CHANGELOG.md · LICENSE
```
</details>

---

## Need something similar?

I help organizations, NGOs and researchers turn messy field-trial and survey data into clear, defensible decisions: experimental analysis, mixed models, predictive modelling, and reports and tools that non-technical teams can act on.

Have a similar project? Invite me on [Upwork](https://www.upwork.com/freelancers/uv23o9) · Connect on [LinkedIn](https://www.linkedin.com/in/vince-okumu23/) · Email vinny.otieno23@gmail.com

**Vincent Okumu**
