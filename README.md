<p align="center">
  <img src="04_Images/Cover.png" width="100%" alt="Who responds to Urea? One rule for every field: 100 kg/ha at V6 adds 0.49 to 0.59 t/ha in each field type">
</p>

<h1 align="center">Who responds to Urea?</h1>

<p align="center">
  <b>Do some maize fields gain more from extra fertilizer than others?<br>A follow-up study for Evergreen, an agricultural organisation working with farmers in Rwanda.</b>
</p>

<p align="center">
  <a href="03_Report/analysis_report.md"><img src="https://img.shields.io/badge/read-the%20report-1f4a2c"></a>
  <a href="03_Report/decision_tool/index.html"><img src="https://img.shields.io/badge/try-the%20decision%20tool-e0a52c"></a>
  <img src="https://img.shields.io/badge/status-analysis%20complete-brightgreen">
  <img src="https://img.shields.io/badge/license-MIT-lightgrey">
</p>

> **About the data.** Evergreen's trial data is confidential, so everything here runs on a realistic **made-up (synthetic) version** of it, with the same layout and the same flaws. The results show how the work is done; they are not Evergreen's actual findings.

---

## The question

In an earlier project ([`maize-yield-optimization`](https://github.com/Vin-Okumu/maize-yield-optimization)), Evergreen's trial showed that giving maize **100 kg of Urea fertilizer per hectare, all at the six-leaf stage**, instead of today's 50 kg, adds about half a tonne of maize per hectare and pays farmers back well. Evergreen now gives that advice to everyone.

But farms differ. Some sit high in the hills, some lower down; some farmers rate their soil as rich, others as poor. So a manager at Evergreen might have fairly asked:

> *"Could the one rule for everyone be wasting fertilizer on some fields, and missing a bigger gain on others?"*

## The answer in 30 seconds

* **Evergreen's fields fall into three simple types**, which an extension officer can tell apart with two questions: *how high is the field?* and *does the farmer rate it as high fertility?*
* **All three types gain about the same** from the extra Urea: roughly half a tonne of maize per hectare.
* **The trial was big enough to notice a real difference** of about half a tonne between types, and found none.
* **Tailoring the advice to each type would earn farmers about 9% less** than keeping one rule for everyone.
* **So: keep one recommendation for every field.** But it depends on the fertilizer subsidy: without it, the extra Urea stops paying in two of the three types.

---

## What we found

<p align="center"><img src="04_Images/readme/field_types.png" width="100%" alt="Three kinds of field, each gaining about half a tonne per hectare from the extra Urea"></p>

The three types are **high-fertility fields** (as rated by the farmer), **highland fields** (above about 1,890 m) and **lower-altitude fields**. Each gains roughly the same from the extra Urea. The high-fertility group has the fewest trial fields, so its estimate is the least precise, but it still points the same way.

<p align="center"><img src="04_Images/readme/one_rule.png" width="100%" alt="One rule for every field earns about 158,000 RWF per hectare, tailored advice about 9 to 10 percent less"></p>

Giving different advice to different types of field **looked** attractive at first: one unusual record suggested a different timing for high-fertility fields. Tested fairly, on fields the advice wasn't built from, it **earned farmers less**. That record turned out to be a probable data-entry error (55 tonnes per hectare, about ten times a normal maize yield).

<p align="center"><img src="04_Images/readme/subsidy.png" width="100%" alt="The extra Urea pays back 3.4 to 4.1 times its cost with today's subsidy, but falls below 2 in two field types without it"></p>

At today's subsidised prices, every franc spent on the extra Urea brings back **3 to 4 francs of maize** in every type of field. Without the subsidy, that falls to around 2 or below, the point where most farmers would no longer find it worth it.

## How we got there

<p align="center"><img src="04_Images/readme/how.png" width="100%" alt="Five steps: describe each field, group similar fields, compare the response, put it in money, build a field tool"></p>

Two things make the conclusions trustworthy:

* **The rules came first.** Every threshold, such as how stable a group must be or how big a gain must be to count, was written down before each step was run.
* **Mistakes are on the record.** Twice a method failed its own check and had to be replaced: once it would have overstated how sensitive the trial was, and once it misexplained a model. Both are documented, with what they would have changed, in [section 5 of the report](03_Report/analysis_report.md#5-what-changed-during-the-analysis).

## Try it: the decision tool

<p align="center"><a href="03_Report/decision_tool/index.html"><b> Open the decision tool </b></a></p>

A single web page for extension officers that **works without internet** and on a phone:

1. **The recommendation:** 100 kg/ha of Urea, all at the six-leaf stage.
2. **Does it pay at your prices?** Type in today's Urea and maize prices to see what the farmer gets back, and where it stops paying.
3. **Which type of field is this?** Two questions (altitude and the farmer's fertility rating) place the field in its type.
4. **Why one rule?** The evidence, in five short points.

To use it, download [`index.html`](03_Report/decision_tool/index.html) and open it in any browser.

## What this means for Evergreen

1. **Keep one recommendation** for every field: 100 kg/ha of Urea at the six-leaf stage.
2. **Watch the fertilizer subsidy and maize prices.** If Urea gets much dearer or maize much cheaper, the advice may stop paying, high-fertility fields first. The tool lets officers check.
3. **If you want to know more, design the next trial for it.** About four times as many high-fertility fields would show whether they respond differently. Advice for individual fields would need several test plots per field, not just more farms.

## The honest limits

* The numbers come from **synthetic data**, built so that every field responds the same way. On the real trial data, the same steps might find differences.
* Each field had **one test plot per treatment**, so any single field's result is noisy. Advice field by field isn't possible with this design.
* The economics count **fertilizer cost and maize value only**, not labour or transport.
* The fertility rating is the **farmer's own judgement**, and it matches soil measurements only loosely.

---

## What's in this project

| | |
|---|---|
| 📄 [Analysis report](03_Report/analysis_report.md) | The full account: methods, results, what changed along the way, limitations and sources |
| 🧭 [Decision tool](03_Report/decision_tool/index.html) | Offline page for extension officers |
| 📋 [Project charter](00_Project_Management/project_charter.md) | Objectives, scope, decisions and risks, set before the analysis began |
| 📓 [Notebooks](02_Notebooks) | Seven step-by-step notebooks with all the analysis |
| 📝 [Changelog](CHANGELOG.md) | Every change, version by version |

<details>
<summary><b>Methods at a glance</b></summary>

<br>

| Step | Notebook | Methods | Key result |
|---|---|---|---|
| 1. Feature design | [01](02_Notebooks/01_feature_design.ipynb) | Missingness by season, rare-category merges, agro-zone overlap (ARI, Cramér's V), fertility rating vs. pH | Core set of 5 traits for all 397 fields |
| 2. Field typology | [02](02_Notebooks/02_field_typology.ipynb) | Gower distance, PAM (FasterPAM), k-prototypes, FAMD + HDBSCAN, gap statistic | Weak structure (silhouette ≤ 0.29); methods disagree |
| 3. Validation | [03](02_Notebooks/03_typology_validation.ipynb) | 200-resample bootstrap Jaccard (Hennig), season hold-out, gate rules | k-prototypes k = 3 passes (weakest type 0.98) |
| 4. Response by type | [04](02_Notebooks/04_response_by_field_type.ipynb) | Linear mixed models, likelihood-ratio tests, Holm correction, AIC/BIC | No credible difference: p = 0.047 → 0.385 without one flagged plot |
| 5. Response by field | [05](02_Notebooks/05_field_level_response.ipynb) | Known-truth power simulation, cross-fitted causal forest (econml), BLP calibration, GATES, Qini, SHAP | Detectable difference ≈ 0.49 t/ha; field-level result uninformative |
| 6. Economics | [06](02_Notebooks/06_targeting_economics.ipynb) | Value-cost ratio with resampling, cross-validated policy evaluation, policy tree | Targeted rules earn 9–10% less out of sample |
| 7. Advice | [07](02_Notebooks/07_field_classifier_and_advisory.ipynb) | Shallow tree vs. gradient boosting, missing-answer test, offline HTML tool | Two questions classify 99.5% of fields |

Every number in the report and in these images is cited to the notebook that produced it. `run_pipeline.py` reproduces every key table byte for byte, and 52 tests check the code.
</details>

<details>
<summary><b>Run it yourself</b></summary>

```bash
git clone https://github.com/Vin-Okumu/maize-urea-response-typology.git
cd maize-urea-response-typology
conda env create -f environment.yml
conda activate maize-typology
python -m ipykernel install --user --name maize-typology --display-name "Python (maize-typology)"   # notebook kernel, once

python run_pipeline.py          # every step (about 20 minutes)
python run_pipeline.py --fast   # skips the two slowest steps (about 4 minutes)
pytest -q                       # runs the tests
jupyter lab                     # notebooks 01 → 07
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
│   └── data_dictionary.md
├── 02_Notebooks/            01–07 analysis walkthrough
├── 03_Report/
│   ├── analysis_report.md
│   ├── figures/  tables/
│   ├── decision_tool/       offline HTML advisory tool
│   └── reports/             client deck (to come)
├── 04_Images/               cover, social preview, README visuals (+ their HTML sources)
├── scripts/                 import of project 1's combined dataset
├── src/typology/            config · data · typology · response · advisory · templates
├── tests/
├── run_pipeline.py
├── environment.yml · requirements.txt
└── CHANGELOG.md · LICENSE
```
</details>

---

## Need something similar?

I help organisations, NGOs and researchers turn messy field-trial and survey data into clear, defensible decisions: experimental analysis, mixed models, predictive modelling, and reports and tools that non-technical teams can act on.

Have a similar project? Invite me on [Upwork](https://www.upwork.com/freelancers/uv23o9) · Connect on [LinkedIn](https://www.linkedin.com/in/vince-okumu23/) · Email vinny.otieno23@gmail.com

**Vincent Okumu**
