# Model card: hourly wind + solar share forecast

## Intended use

Forecast, at 18:30 each day, the share of German electricity demand covered by wind and solar for every hour of the next day, so that a depot with flexible charging can rank its parked hours from greenest to least green.

**Out of scope:** grid operation or balancing decisions; certified CO2 or carbon-accounting claims; regions other than Germany; forecasts more than one day ahead.

## Model

Gradient boosting regressor (scikit-learn `HistGradientBoostingRegressor`, 300 iterations, learning rate 0.05, random_state 42). A linear regression with one-hot calendar features is the simpler comparison model.

**Inputs**, all known at 18:30 the day before: the official day-ahead forecast of the share, the actual share two days earlier, the official forecast's error two days earlier, hour of day, day of week, month.

## Training data

SMARD hourly data for Germany, 1 Nov 2024 to 31 Oct 2026 (17,424 usable hours). Timestamps in UTC; hours with missing values dropped. Details in [ASSUMPTIONS.md](ASSUMPTIONS.md).

## Evaluation

Walk-forward by month: each of 12 test months (Nov 2025 to Oct 2026) is predicted by a model trained only on the months before it.

| Forecaster | Mean MAE (pp) | Std across months | Best month | Worst month |
|---|---|---|---|---|
| Naive (same hour 2 days earlier) | 20.24 | 2.65 | 15.95 | 25.63 |
| Official day-ahead forecast | 4.05 | 0.89 | 2.92 | 5.72 |
| Linear regression | 3.92 | 0.59 | 3.08 | 5.09 |
| Gradient boosting | 3.87 | 0.46 | 2.86 | 4.44 |

**By segment:**
- **Months:** gradient boosting beats the official forecast in 8 of 12 months (November and March to September); the official forecast is better in December to February and October.
- **Hour of day:** the gain is in daylight. At 12:00 the MAE is 5.23 against 6.02 for the official forecast. From 00:00 to 07:00 both are within about 0.1 pp; from 19:00 to 23:00 the official forecast is slightly better.

**Decision test (charging simulation):** choosing charging hours with the model gives +9.01 pp of wind + solar overnight and +5.34 pp at midday over plug-in charging, slightly less than choosing with the official forecast (+9.11 pp and +5.53 pp). Lower average error did not lead to better hour rankings.

## Limitations

- No weather forecasts are used, which caps how far the official forecast can be beaten.
- MAE rewards getting the level right; the charging decision depends only on the ranking of hours within a window. The model improves the first, not the second.
- One test year; results for other years may differ, especially as solar capacity grows.
- The simulation assumes a fixed parking window, equal charging power and Germany-wide shares.

## Ethical considerations

- No personal data is used.
- Results describe the share of wind and solar in the national grid during the chosen hours. They must not be presented as certified CO2 savings.
- Shifting charging must never leave a van under-charged for its shift; a real deployment needs a hard rule that the required hours are always charged.

## Maintenance

Retrain monthly with new data ([RETRAIN.md](../RETRAIN.md)). Suggested drift signal: the rolling 30-day MAE of the model minus that of the official forecast; retrain or review if the model is worse for a full month.
