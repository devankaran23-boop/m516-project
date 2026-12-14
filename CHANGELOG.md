# Changelog

| Date | What changed | Why | Effect |
|---|---|---|---|
| 2026-12-14 | Charging simulation with a fixed-schedule baseline and a midday window | Test whether forecasts change the charging decision, not only the error | Forecast-guided charging: +9.11 pp overnight vs +4.83 pp for a fixed schedule |
| 2026-12-14 | Notebook code moved into `src/` modules, `config.yaml`, tests and docs | Reproducible pipeline, no hard-coded paths | Same results as the notebook |
| 2026-12-14 | Features, walk-forward evaluation by month, linear regression and gradient boosting, MLflow logging | Beat the official forecast honestly, month by month | Gradient boosting mean MAE 3.87 vs official 4.05 |
| 2026-12-14 | Target, naive baseline (48 h lag) and official benchmark | Fix the bar to beat before modelling | Naive MAE 20.24, official MAE 4.05 |
| 2026-11-02 | Two years of hourly SMARD data downloaded and explored; timestamps converted to UTC | Clock-change hours repeated and missing in local time | Unique, evenly spaced hours in all five files |
