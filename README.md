# Green Hours Forecast

**When should an electric delivery-van depot charge, so that more of its power comes from wind and solar?**

M516 Business Project in Big Data & AI, topic *AI for Sustainability*.

Every evening the project forecasts, for each hour of the next day, the share of German electricity demand covered by wind and solar power. A depot can then move its charging into the greenest hours instead of charging as soon as the vans are plugged in.

**Video demonstration:** [watch on Google Drive](https://drive.google.com/file/d/1RbVlOlJoQEAb--QLO_PkT85FP6eX6ebQ/view?usp=sharing)


## Results at a glance

Walk-forward test over 12 months (Nov 2025 to Oct 2026). MAE is the mean absolute error of the hourly wind + solar share, in percentage points (lower is better).

| Forecaster | Mean MAE | Spread across months (std) | Worst month |
|---|---|---|---|
| Naive: same hour two days earlier | 20.24 | 2.65 | 25.63 |
| Official day-ahead forecast (benchmark) | 4.05 | 0.89 | 5.72 |
| Linear regression | 3.92 | 0.59 | 5.09 |
| **Gradient boosting** | **3.87** | **0.46** | **4.44** |

Charging simulation on the same test year: actual wind + solar share of the depot's charging energy.

| Strategy | Overnight 18:00-06:00, 4 h | Midday 10:00-16:00, 3 h |
|---|---|---|
| Plug-in charging (today) | 34.06% | 72.29% |
| Fixed schedule (no forecast) | +4.83 pp | +4.39 pp |
| Official-forecast-guided | **+9.11 pp** | **+5.53 pp** |
| Model-guided | +9.01 pp | +5.34 pp |
| Perfect foresight (upper limit) | +9.47 pp | +5.77 pp |

**Recommendation: pilot forecast-guided charging using the official forecast.** It almost doubles the gain of a fixed schedule. The model is more accurate on average (mainly in daylight hours) but does not pick greener hours, so it is not yet worth deploying for this decision. See [docs/MODEL_CARD.md](docs/MODEL_CARD.md).

## Repository structure

```
config.yaml            all settings: paths, features, model, simulation windows
src/
  config.py            reads config.yaml
  data.py              stage 1: load and validate the raw SMARD files
  features.py          stage 2: target, official benchmark and features
  models.py            stage 3: walk-forward split and the four forecasters
  evaluate.py          stage 4: evaluation, MLflow logging, charts
  simulate.py          stage 5: charging simulation (business test)
  pipeline.py          runs all stages in order
tests/                 pytest checks (timestamps, no leakage, walk-forward split)
notebook/              exploration notebook (how the pipeline was developed)
data/raw/              SMARD downloads, never edited by hand
data/processed/        written by the pipeline (not in Git)
reports/               predictions, result tables and figures
docs/                  assumptions, data dictionary, model card
```

## Setup

Python 3.9 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Data

Source: [SMARD electricity market data, Bundesnetzagentur](https://www.smard.de/en/downloadcenter/download-market-data). Licence: CC BY 4.0, credit "Bundesnetzagentur | SMARD.de" ([data use](https://www.smard.de/en/datennutzung)).

The five raw files are included in `data/raw/`. To download them again: region **Germany** (prices: **Germany/Luxembourg**), resolution **Hour**, format **CSV**, period **01.11.2024 to 31.10.2026**.

| Main category | Data category |
|---|---|
| Electricity generation | Actual generation |
| Electricity generation | Forecasted generation (day-ahead) |
| Electricity consumption | Actual consumption |
| Electricity consumption | Forecasted consumption |
| Market | Day-ahead prices |

Column meanings: [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md). Data decisions: [docs/ASSUMPTIONS.md](docs/ASSUMPTIONS.md).

## Run the pipeline

From the project folder:

```bash
python -m src.pipeline
```

Takes about 30 seconds. Each stage writes its output to disk:

| Stage | Output |
|---|---|
| 1. Load and validate | checks printed: 17,520 hours per file, no duplicate hours, no gaps |
| 2. Features | `data/processed/hourly_dataset.csv` (17,424 hours) |
| 3. Walk-forward evaluation | `reports/predictions.csv`, `reports/mae_by_month.csv`, `reports/mae_summary.csv` |
| 4. Charging simulation | `reports/charging_simulation_*.csv` |
| 5. MLflow and charts | `mlruns/`, `reports/figures/*.png` |

## Experiment log

Every run logs one MLflow run per forecaster (parameters, monthly MAE, mean and spread), tagged with the Git commit and a fingerprint of the raw data.

```bash
mlflow ui --backend-store-uri mlruns
```

Then open http://127.0.0.1:5000 and the experiment `green-hours-forecast`.

## Reproduce the results

Clone the repository into a new folder, follow **Setup**, run `python -m src.pipeline`, and compare with the tables in **Results at a glance**. The numbers are identical on every run: the data is fixed, the split is fixed and the model uses `random_state: 42`.

To retrain after downloading newer data: [RETRAIN.md](RETRAIN.md).

## Tests

```bash
pip install pytest
python -m pytest
```

Three checks: every table has unique hourly UTC timestamps, the lagged features use only values from 48 hours earlier, and every test month is predicted from earlier months only.



## Credits

Data: Bundesnetzagentur | SMARD.de, licensed under CC BY 4.0.
