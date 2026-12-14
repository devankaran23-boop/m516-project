"""Stage 4 - walk-forward evaluation, MLflow logging and charts."""
import subprocess

import matplotlib.pyplot as plt
import mlflow
import pandas as pd

from src.models import make_forecasters, walk_forward_splits

COLORS = {"official": "#f47230", "linear_regression": "#00b894",
          "gradient_boosting": "#257de0", "fixed_schedule": "#f2a600",
          "perfect_foresight": "#9c9c9c"}
NAMES = {"naive": "Naive (same hour 2 days earlier)", "official": "Official forecast",
         "linear_regression": "Linear regression", "gradient_boosting": "Gradient boosting",
         "fixed_schedule": "Fixed schedule", "official_guided": "Official-guided",
         "model_guided": "Model-guided", "perfect_foresight": "Perfect foresight"}

plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e5e5e5", "grid.linewidth": 0.8,
                     "lines.linewidth": 2, "lines.markersize": 6, "font.size": 11})


def run_walk_forward(data, cfg):
    """Predict every test month with every forecaster; return predictions and MAE per month."""
    forecasters = make_forecasters(data, cfg)
    splits = list(walk_forward_splits(data, cfg["train_only_months"]))
    test_rows = data["period"] >= splits[0][0]
    preds = data.loc[test_rows, ["Start date", "period", "hour", "month", "share_actual"]].copy()
    for name, predict in forecasters.items():
        preds[f"pred_{name}"] = pd.concat([predict(train, test) for _, train, test in splits])

    errors = {name: (preds[f"pred_{name}"] - preds["share_actual"]).abs() for name in forecasters}
    results = pd.DataFrame({name: err.groupby(preds["period"]).mean() for name, err in errors.items()})
    results.index = results.index.astype(str)
    results.index.name = "month"
    return preds, results


def git_commit(root):
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root,
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except Exception:
        return "unknown"


def log_to_mlflow(results, cfg, data_version):
    """One MLflow run per forecaster, tagged with the Git commit and data version."""
    mlflow.set_tracking_uri(cfg["paths"]["mlruns"].as_uri())
    mlflow.set_experiment(cfg["mlflow_experiment"])
    commit = git_commit(cfg["root"])
    for name in results.columns:
        with mlflow.start_run(run_name=name):
            mlflow.set_tags({"git_commit": commit, "data_version": data_version})
            mlflow.log_param("model", name)
            mlflow.log_param("features", ", ".join(cfg["features"]))
            if name == "gradient_boosting":
                mlflow.log_params(cfg["gradient_boosting"])
            for step, mae in enumerate(results[name]):
                mlflow.log_metric("mae_month", mae, step=step)
            mlflow.log_metric("mae_mean", results[name].mean())
            mlflow.log_metric("mae_std", results[name].std())


def save_charts(preds, results, sim_summary, cfg):
    figures = cfg["paths"]["figures_dir"]
    figures.mkdir(parents=True, exist_ok=True)

    # 1. Error per test month
    wins = int((results["gradient_boosting"] < results["official"]).sum())
    fig, ax = plt.subplots(figsize=(9, 4))
    for col in ["official", "linear_regression", "gradient_boosting"]:
        ax.plot(results.index, results[col], marker="o", color=COLORS[col], label=NAMES[col])
    ax.set_ylim(0, None)
    ax.set_ylabel("MAE (percentage points)")
    ax.set_xlabel("Test month")
    ax.set_title(f"Gradient boosting beats the official forecast in {wins} of "
                 f"{len(results)} months", loc="left")
    ax.legend(frameon=False)
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(figures / "mae_by_month.png", dpi=150)
    plt.close(fig)

    # 2. Error by hour of day
    by_hour = pd.DataFrame({
        name: (preds[f"pred_{name}"] - preds["share_actual"]).abs().groupby(preds["hour"]).mean()
        for name in ["official", "gradient_boosting"]})
    fig, ax = plt.subplots(figsize=(9, 4))
    for col in by_hour.columns:
        ax.plot(by_hour.index, by_hour[col], marker="o", color=COLORS[col], label=NAMES[col])
    ax.set_ylim(0, None)
    ax.set_xticks(range(0, 24, 2))
    ax.set_ylabel("MAE (percentage points)")
    ax.set_xlabel("Hour of day (German time)")
    ax.set_title("The model helps in daylight; at night the official forecast is as good "
                 "or better", loc="left")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(figures / "mae_by_hour.png", dpi=150)
    plt.close(fig)

    # 3. Charging simulation: gain over plug-in charging, per parking window
    gains = sim_summary.sub(sim_summary.loc["plug_in"], axis=1).drop(index="plug_in")
    strategies = ["fixed_schedule", "official_guided", "model_guided", "perfect_foresight"]
    bar_colors = [COLORS["fixed_schedule"], COLORS["official"], COLORS["gradient_boosting"],
                  COLORS["perfect_foresight"]]
    fig, axes = plt.subplots(1, len(gains.columns), figsize=(10, 3.6), sharex=True)
    for ax, window in zip(axes, gains.columns):
        values = gains.loc[strategies, window]
        ax.barh([NAMES[s] for s in strategies], values, color=bar_colors, height=0.6)
        for i, v in enumerate(values):
            ax.text(v + 0.15, i, f"+{v:.1f}", va="center", color="#191919", fontsize=10)
        ax.invert_yaxis()
        ax.set_axisbelow(True)
        ax.grid(axis="y", visible=False)
        ax.set_title(window, loc="left", fontsize=11)
        ax.set_xlabel("Gain vs plug-in charging (pp)")
    axes[0].set_xlim(0, gains.max().max() * 1.2)
    night_gain = gains.loc["official_guided"].iloc[0]
    fig.suptitle(f"Forecast-guided charging adds {night_gain:.1f} pp of wind and solar power "
                 f"overnight", x=0.01, ha="left", fontsize=13)
    fig.tight_layout()
    fig.savefig(figures / "charging_gain.png", dpi=150)
    plt.close(fig)
    return by_hour
