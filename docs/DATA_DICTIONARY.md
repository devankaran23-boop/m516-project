# Data dictionary

## Raw columns used (SMARD, hourly, Germany)

| Column | File | Unit | Meaning |
|---|---|---|---|
| Start date | all | timestamp | Start of the hour; read in German time, converted to UTC |
| Photovoltaics [MWh] | Actual generation | MWh | Solar power generated in the hour |
| Wind onshore [MWh] | Actual generation | MWh | Onshore wind power generated |
| Wind offshore [MWh] | Actual generation | MWh | Offshore wind power generated |
| grid load [MWh] | Actual consumption | MWh | Electricity demand (renamed `grid load [MWh]_actual`) |
| Photovoltaics and wind [MWh] | Forecasted generation | MWh | Grid operators' day-ahead forecast of solar + wind, published by 18:00 the day before |
| grid load [MWh] | Forecasted consumption | MWh | Day-ahead forecast of demand (renamed `grid load [MWh]_forecast`) |
| Germany/Luxembourg [€/MWh] | Day-ahead prices | €/MWh | Wholesale price; loaded and checked, reserved for a cost view (future work) |

## Derived columns (`data/processed/hourly_dataset.csv`)

| Column | Unit | Meaning |
|---|---|---|
| share_actual | % | **Target**: actual wind + solar generation / actual grid load x 100 |
| share_official | % | **Benchmark**: forecast wind + solar / forecast grid load x 100 |
| share_lag48 | % | share_actual at the same hour two days earlier |
| official_error_lag48 | pp | share_actual minus share_official, two days earlier |
| hour | 0-23 | Hour of day in German time |
| dayofweek | 0-6 | Monday = 0 |
| month | 1-12 | Calendar month |
| period | YYYY-MM | Month used for the walk-forward split |

## Outputs (`reports/`)

| File | Content |
|---|---|
| predictions.csv | Every test hour with the actual share and the four forecasts (`pred_*`) |
| mae_by_month.csv | MAE per test month and forecaster |
| mae_summary.csv | Mean, std, min and max of the monthly MAE |
| charging_simulation_overnight.csv, charging_simulation_midday.csv | Per day: actual wind + solar share of the hours each strategy charged in |
| charging_simulation_summary.csv | Averages of the two simulation files |
