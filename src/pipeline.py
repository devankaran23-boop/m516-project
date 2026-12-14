"""Run the whole pipeline from raw SMARD files to results and charts.

Usage (from the project folder):
    python -m src.pipeline
    python -m src.pipeline --config config.yaml
"""
import argparse
import warnings

# Harmless warnings on macOS: Apple's maths library and the system's older SSL library
warnings.filterwarnings("ignore", message=".*encountered in matmul")
warnings.filterwarnings("ignore", message=".*OpenSSL.*")

import matplotlib  # noqa: E402

matplotlib.use("Agg")  # save charts to files without opening windows

import pandas as pd  # noqa: E402

from src.config import load_config  # noqa: E402
from src.data import load_all, raw_data_version  # noqa: E402
from src.evaluate import log_to_mlflow, run_walk_forward, save_charts  # noqa: E402
from src.features import build_dataset, save_dataset  # noqa: E402
from src.simulate import run_simulations  # noqa: E402

pd.set_option("display.width", 120)


def main(config_path=None):
    cfg = load_config(config_path)
    reports = cfg["paths"]["reports_dir"]
    reports.mkdir(parents=True, exist_ok=True)

    print("1/5 Loading and validating the raw SMARD files")
    tables, checks = load_all(cfg)
    print(checks.to_string(index=False))

    print("\n2/5 Building the target and features")
    data = build_dataset(tables, cfg)
    path = save_dataset(data, cfg)
    print(f"  {len(data)} hours from {data['period'].min()} to {data['period'].max()} -> {path.name}")

    print("\n3/5 Walk-forward evaluation (one model per test month)")
    preds, results = run_walk_forward(data, cfg)
    preds.assign(period=preds["period"].astype(str)).to_csv(reports / "predictions.csv", index=False)
    results.to_csv(reports / "mae_by_month.csv")
    summary = results.agg(["mean", "std", "min", "max"])
    summary.to_csv(reports / "mae_summary.csv")
    print("  MAE per test month (percentage points):")
    print(results.round(2).to_string())
    print("\n  Summary:")
    print(summary.round(2).to_string())

    print("\n4/5 Charging simulation")
    sim_tables, sim_summary = run_simulations(preds, data, cfg)
    for name, table in sim_tables.items():
        table.to_csv(reports / f"charging_simulation_{name}.csv")
    sim_summary.to_csv(reports / "charging_simulation_summary.csv")
    print("  Average wind + solar share of charging energy (%):")
    print(sim_summary.round(2).to_string())
    print("\n  Gain vs plug-in charging (percentage points):")
    print(sim_summary.sub(sim_summary.loc["plug_in"], axis=1).round(2).to_string())

    print("\n5/5 Logging to MLflow and saving charts")
    log_to_mlflow(results, cfg, raw_data_version(cfg["paths"]["raw_dir"]))
    save_charts(preds, results, sim_summary, cfg)
    print(f"  Charts saved in {cfg['paths']['figures_dir'].relative_to(cfg['root'])}/")
    print("  View the runs with: mlflow ui --backend-store-uri mlruns")
    print("\nDone.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Green Hours Forecast pipeline")
    parser.add_argument("--config", default=None, help="path to config.yaml")
    main(parser.parse_args().config)
