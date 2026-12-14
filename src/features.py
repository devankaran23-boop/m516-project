"""Stage 2 - build the target, the official benchmark and the model features.

Every feature must be known at 18:30 on the day before the hour it describes,
when the depot plans its charging. That is why the lagged values use the same
hour two days earlier (48 hours) and never yesterday.
"""
import pandas as pd

WIND_SOLAR = ["Photovoltaics [MWh]", "Wind onshore [MWh]", "Wind offshore [MWh]"]


def build_dataset(tables, cfg):
    act = tables["actual_generation"][["Start date"] + WIND_SOLAR].merge(
        tables["actual_consumption"][["Start date", "grid load [MWh]"]], on="Start date")
    fc = tables["forecast_generation"][["Start date", "Photovoltaics and wind [MWh]"]].merge(
        tables["forecast_consumption"][["Start date", "grid load [MWh]"]], on="Start date")
    data = (act.merge(fc, on="Start date", suffixes=("_actual", "_forecast"))
               .sort_values("Start date").reset_index(drop=True))

    # Target and official benchmark: wind + solar share of demand, in %
    data["share_actual"] = (data["Photovoltaics [MWh]"] + data["Wind onshore [MWh]"]
                            + data["Wind offshore [MWh]"]) / data["grid load [MWh]_actual"] * 100
    data["share_official"] = (data["Photovoltaics and wind [MWh]"]
                              / data["grid load [MWh]_forecast"] * 100)

    # Calendar features in German time (daily and seasonal patterns)
    local = data["Start date"].dt.tz_convert(cfg["timezone"])
    data["hour"] = local.dt.hour
    data["dayofweek"] = local.dt.dayofweek
    data["month"] = local.dt.month

    # Lagged features: rows are exactly one hour apart (checked in stage 1),
    # so shifting by 48 rows means 48 hours back
    lag = cfg["lag_hours"]
    data["share_lag48"] = data["share_actual"].shift(lag)
    data["official_error_lag48"] = (data["share_actual"] - data["share_official"]).shift(lag)
    data["period"] = local.dt.tz_localize(None).dt.to_period("M")

    # Rule for missing values: drop the hour. This removes the first 48 hours
    # (no lag yet) and the gap in the official forecast on 22-24 Oct 2026.
    # A missing forecast is never filled with the actual value (that would leak).
    needed = ["share_actual", "share_official", "share_lag48", "official_error_lag48"]
    return data.dropna(subset=needed).reset_index(drop=True)


def save_dataset(data, cfg):
    out = cfg["paths"]["processed_dir"]
    out.mkdir(parents=True, exist_ok=True)
    data.assign(period=data["period"].astype(str)).to_csv(out / "hourly_dataset.csv", index=False)
    return out / "hourly_dataset.csv"
