# Retrain with newer data

1. Download the five SMARD files again with the settings in the README (**Data**), ending at the latest complete month.
2. Move the old files out of `data/raw/` (keep them as a dated snapshot, e.g. `data/archive/2026-11-01/`) and put the new files in `data/raw/`.
3. If the period is longer than two years, also update the dates in the README.
4. Run the checks and the pipeline from a clean checkout:

```bash
source .venv/bin/activate
python -m pytest
python -m src.pipeline
```

5. Compare the new `reports/mae_summary.csv` with the previous run in MLflow (`mlflow ui --backend-store-uri mlruns`). The `data_version` tag shows which raw files each run used.
6. Add a line to `CHANGELOG.md`: date, what changed, why, and the effect on the mean MAE.
