# Assumptions and data decisions

Last updated: 2026-12-14

## Data

| Decision | Reason |
|---|---|
| Timestamps converted from German local time to UTC | In local time the October clock change repeats an hour and the March change skips one. In UTC every hour is unique and evenly spaced, which the 48-hour lag relies on. |
| Columns that are empty for the whole period are dropped | Nuclear (German plants shut down in April 2023) and the DE/AT/LU price zone (only used until 30 September 2018) carry no information for Nov 2024 to Oct 2026. |
| Hours with a missing value are dropped, never filled | The official forecast is missing for up to 48 hours on 22-24 Oct 2026, probably not yet published at download time. Filling a missing forecast with the actual value would leak the answer. The first 48 hours are also dropped because they have no lagged value yet. |
| Raw files are never edited | `data/raw/` stays exactly as downloaded; every change happens in code. |

## Target and features

| Decision | Reason |
|---|---|
| "Green" = wind + solar share of demand: (photovoltaics + wind onshore + wind offshore) / grid load x 100 | Wind and solar are the sources that change from hour to hour, and the official forecast covers exactly these, so the benchmark is like for like. Biomass and hydro change little from hour to hour. |
| The forecast is made at 18:30 the day before | The official day-ahead forecast is published by 18:00, so it can be used as an input. |
| Lagged values use the same hour two days earlier (48 h) | At 18:30, yesterday's values for 19:00-23:00 are not known yet. Using a 24-hour lag would leak future information. |

## Evaluation

| Decision | Reason |
|---|---|
| Walk-forward by month: train on all earlier months, test on the next month | Matches real use; a random split would let the model see the future. |
| First 12 months only for training; 12 test months (Nov 2025 to Oct 2026) | Every model sees at least one full year of seasons before its first test month. |
| Fixed model settings (300 iterations, learning rate 0.05, random_state 42) | No tuning on the test months, so the scores stay honest. |

## Charging simulation

| Assumption | Note |
|---|---|
| The depot today charges as soon as the vans are plugged in | Assumption about the customer; to confirm with a real depot. |
| Overnight window 18:00-06:00 with 4 charging hours; midday window 10:00-16:00 with 3 hours | Illustrative; change them in `config.yaml` to test other cases. |
| Equal charging power in each chosen hour | Real chargers vary their power; this keeps the comparison simple. |
| The score is the Germany-wide wind + solar share of the chosen hours | A share of the national grid mix, not a certified CO2 saving for the depot. |
