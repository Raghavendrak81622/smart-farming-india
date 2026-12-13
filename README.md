# Fieldwise · Smart Farming India

Fieldwise helps Indian farmers compare crops for their soil, growing season and water access. It uses an Indian PIN code to find district and state records, screens crop suitability, and shows cultivation guidance, pest and disease watchlists, historical harvest scenarios and estimated returns. Farmers can save a plan locally and reopen it later.

## Machine learning model comparison

We trained seven classifiers on the same six inputs in this order: nitrogen (N), phosphorus (P), potassium (K), temperature, humidity and pH. The full `Crop_recommendation.csv` contains **2,200 rows and 22 crop labels**. The benchmark kept **1,400 rows across 14 crop labels** that matched the Fieldwise catalog. Each algorithm used the same stratified split with **1,120 training rows and 280 held-out rows** (seed 112).

| Algorithm | Holdout accuracy | Correct out of 280 | Macro precision | Macro recall | Macro F1 | Mean 5-fold CV accuracy |
|---|---:|---:|---:|---:|---:|---:|
| **XGBoost** | **96.07%** | **269** | **0.9625** | **0.9607** | **0.9609** | 94.64% |
| Random Forest | 95.71% | 268 | 0.9616 | 0.9571 | 0.9567 | **95.80%** |
| Gaussian Naive Bayes | 95.00% | 266 | 0.9510 | 0.9500 | 0.9502 | 95.54% |
| Decision Tree | 94.29% | 264 | 0.9448 | 0.9429 | 0.9428 | 94.20% |
| K-Nearest Neighbors (KNN) | 93.93% | 263 | 0.9433 | 0.9393 | 0.9395 | 92.50% |
| Support Vector Machine (RBF) | 93.93% | 263 | 0.9432 | 0.9393 | 0.9389 | 93.66% |
| Logistic Regression | 92.50% | 259 | 0.9262 | 0.9250 | 0.9246 | 91.70% |

![Bar chart comparing seven crop classifiers across holdout accuracy, macro precision, macro recall, macro F1, and five-fold cross-validation accuracy. XGBoost leads all four holdout metrics. Random Forest leads cross-validation.](docs/model-comparison-bars.png)

Each bar starts at zero. Green marks the highest score for each metric. The same results are available as a [comparison heatmap](docs/model-comparison.png).

**XGBoost ranked first on the shared holdout** by one correct prediction and had the highest macro F1. Random Forest had the highest mean accuracy across five stratified folds drawn from the training set. Scaling for Logistic Regression, KNN and SVM was fitted within each training fold. The holdout was used only for scoring.

Precision measures how often predictions of a crop were correct. Recall measures how many rows of a crop the model identified. F1 balances precision and recall. Macro averaging gives each crop equal weight. The holdout has 20 rows per crop, so macro recall equals overall accuracy in this benchmark.

### XGBoost errors by crop

![XGBoost confusion matrix showing actual and predicted crop labels and counts for the same 280 held-out rows.](docs/xgboost-confusion-matrix.png)

The diagonal shows the 269 correct predictions. Of the 11 errors, five were mix-ups between jute and rice, three were pigeon pea classified as lentil, and three were mix-ups between black gram and lentil. The [raw results](docs/model_comparison.json) include the full matrix. See the [benchmark script](scripts/benchmark_crop_models.py) and [scikit-learn evaluation guide](https://scikit-learn.org/stable/modules/cross_validation.html).

The results support including XGBoost as a candidate for further testing. The CSV lacks verified units, dates, locations and field sampling provenance. Fieldwise currently uses agronomic rules and regional evidence to recommend crops. These scores measure reproduction of CSV labels, and field accuracy remains unmeasured.

### Earlier Random Forest input comparison

The earlier benchmark tested four feature sets with the same data split and one Random Forest configuration. Each run used 140 trees, a minimum leaf size of 4 and random seed 112.

| Configuration | Inputs | Holdout accuracy | Correct out of 280 |
|---|---|---:|---:|
| Weather (`weather`) | pH, temperature, humidity | 80.00% | 224 |
| Weather + nutrients (`native`) | pH, temperature, humidity, nitrogen (N), phosphorus (P), potassium (K) | **96.43%** | **270** |
| pH only (`soil`) | pH | 20.71% | 58 |
| Soil + nutrients (`soil_native`) | pH, N, P, K | 86.07% | 241 |

Adding NPK raised accuracy from 80.00% to 96.43% for the weather configuration and from 20.71% to 86.07% for the pH-only configuration. The earlier weather and nutrient result of 96.43% was reproduced with the original column order, pH, temperature, humidity, N, P, K. Random Forest scored 95.71% in the new comparison's column order. The sensitivity to column order, together with the cross-validation results, limits the case for a single best algorithm.

The earlier benchmark code is in `smartfarm/prepare.py`, and its saved metrics are in the generated `cache/validation.json`. Neither experiment uses the rainfall column.

### Reproduce the seven-algorithm benchmark

With `Crop_recommendation.csv` in the project root, run the benchmark in a separate Python 3.12 environment:

```powershell
py -3.12 -m venv cache\benchmark-env
.\cache\benchmark-env\Scripts\python.exe -m pip install numpy==2.3.5 scipy==1.16.3 scikit-learn==1.7.2 xgboost==3.1.1 matplotlib==3.10.7
.\cache\benchmark-env\Scripts\python.exe scripts\benchmark_crop_models.py
```

The script writes the metrics, bar chart, heatmap and confusion matrix to `docs/`.

## Evaluation of the recommendation engine

Fieldwise checks soil pH and texture, reported nutrients, season, water availability, crop rotation and regional compatibility across a **34-crop catalog**. Regional production can establish that a crop has been grown in the area. Production volume and yield do not boost its suitability rank. The engine excludes candidates with major conflicts and ranks the remaining crops by their compatibility checks, with no numerical suitability score. Climate data are used internally.

The recorded evaluation ran **30 synthetic farm profiles** through the normal recommendation workflow and reviewed up to five results per profile. It varied region, season, soil, pH, nutrient readings and irrigation.

| Measure | Result |
|---|---:|
| Farm profiles evaluated | 30 |
| Crop entries returned within the top five | 146 |
| Entries with a matching curated district package or an independent publication spot check | 7 |
| Entries without an exact local publication match | 139 |
| Candidate entries excluded for a major agronomic conflict | 111 |
| Returned top-five entries with a direct pH, soil or water conflict under the implemented rules | 0 |

The independent examples included wheat in Ludhiana, pearl millet in Jaipur and soybean in Dhar. The results measure evidence coverage and rule behavior. Farm outcome accuracy remains unmeasured. See the [evaluation inputs](tests/validation_profiles.json), [per-profile results](docs/REAL_WORLD_VALIDATION.md) and [recommendation methodology](docs/RECOMMENDATION_METHODOLOGY.md).

## Datasets used

| Dataset or reference | Coverage in Fieldwise | Purpose |
|---|---|---|
| India Post directory mirror (`sources/pins.csv`) | 157,126 post office rows and 19,300 supplied PIN codes | Resolve district and state. Postal coordinates represent areas rather than individual fields. |
| Government area, production and yield (APY) data mirror (`sources/production.csv`) | 407,315 source rows from 1997–2022. The processed integration report records 271,605 district, crop, season and year combinations for yield. | Establish regional growing evidence and estimate historical yield where crop, season and product units match. |
| FAO EcoCrop, distributed by UKCEH OpenCLIM | 2,568 source species records. The application catalog covers 34 crops. | Screen soil pH and growing conditions against species references. |
| District climate profiles derived from NASA POWER | 1,677 district and season profiles across 559 districts | Provide historical climate context for compatibility checks. |
| India Meteorological Department rainfall grids (`RFone_imd_rf_1x1_*.nc`) | Six local daily rainfall files for 2020–2025. Seasonal averages require at least three complete years per grid cell. | Support selected crop water checks when local grid data are available. |
| ICAR crop calendars, district contingency plans and agricultural university publications | 424 state crop-calendar windows, with selected district and crop guides | Check season and sowing windows and explain local cultivation practices. |
| ICAR and National Institute of Plant Health Management publications | Crop-specific integrated pest management references | Show common pests and diseases, monitoring and preventive measures. An active outbreak requires separate evidence. |
| Mandi price archive and bulletin (`archive (1).zip` and `9ef84268-d588-465a-a308-a864a43d0070.csv`) | The bulletin contains 9,585 rows. Preparation reads the 2026 CSV partition of the archive. | Provide market context. The supplied quotes lack verified price units, so automatic estimates require a fresh, source-verified quote or a manual price. |
| Commission for Agricultural Costs and Prices (CACP) benchmark | National crop and season cost rates from `Agricultural Statistics at a Glance 2024–25` | Provide a default paid cost and family labour benchmark where the crop and sale product match. |
| `Crop_recommendation.csv` | 2,200 rows and 22 crop labels | Offline classifier benchmarks. The recommendation engine does not load these models. |

See the [source register](sources/datasets.json) and [data inventory](docs/DATA_SOURCES.md). Preparation writes the coverage counts to `data/processed/integration_report.json`. The duplicate crop CSV in `archive (2).zip` and the PlantVillage image archive in `archive.zip` are excluded from crop recommendations.

## Harvest and profit estimates

Fieldwise takes the lowest, average and highest observed yield from up to five matched annual records. It uses a labelled state fallback when district coverage is insufficient. The historical series combines varieties and irrigation systems. The scenarios show how harvest and returns vary across those historical rates. A separate retrospective check of the preparation pipeline's historical mean baseline recorded **0.390 tonnes per hectare mean absolute error across 12,096 district, crop and season series**, holding out the latest year in each series. This measures regional yield error and cannot establish the error for an individual farm.

The app multiplies harvest in quintals by the selling price per quintal, then subtracts cultivation costs for the full farm area. A farmer can supply a selling price and cost budget. When a reliable harvest or matching sale product is unavailable, the app leaves the associated estimate unavailable. Price and cost assumptions stay fixed across the three yield scenarios.

## Run on Windows 11

If the evidence cache is already prepared for the 34-crop version, run `.\Start-Farming.ps1` and open [Fieldwise](http://127.0.0.1:8000/).

For a fresh setup, save the [postal directory mirror](https://raw.githubusercontent.com/dropdevrahul/pincodes-india/master/pincode.csv) as `sources/pins.csv` and the [production data mirror](https://raw.githubusercontent.com/Ankush-Manhas840/crop-yield-prediction/master/data/crop_production.csv) as `sources/production.csv`. Run the download command below to obtain the four additional agronomic sources, then prepare the evidence cache:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\download_datasets.py --source ecocrop --source district_climate --source district_crosswalk --source agricultural_statistics
.\Start-Farming.ps1 prepare
.\Start-Farming.ps1
```

IMD rainfall grids, the mandi archive and bulletin, and `Crop_recommendation.csv` are optional for running the app. Place them in the project root if available. Without market quotes, enter your own selling price. Supply the crop CSV to reproduce the classifier benchmark.

Run `prepare` with the service stopped. The application accepts manual soil readings and can extract values from PDFs or images for farmer review. Scans and images require an installed Windows OCR language. The application caps uploads at 8 MB and evaluates the first three pages of a PDF. Saved farm plans are stored on the device in `data/fieldwise-plans.sqlite`.

To enable automatic pricing, supply `sources/verified_prices.csv` with columns `State,District,Market,Commodity,Variety,Grade,Arrival_Date,Modal_Price,unit,source`. Use `YYYY-MM-DD` dates, `INR/quintal` units and a government report URL. Quotes older than 30 days require a manual selling price.

### Run the regression tests

After preparing the evidence cache, download the three references used by the recommendation spot checks and run the Python and JavaScript tests:

```powershell
.\.venv\Scripts\python.exe scripts\download_datasets.py --source validation_pau_wheat --source validation_icar_jaipur --source validation_icar_dhar
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
node tests/test_finances.cjs
```
