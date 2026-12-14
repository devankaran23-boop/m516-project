"""Stage 1 - load the raw SMARD files and check them.

Every SMARD file is read the same way:
- semicolon-separated, English number format (1,234.5), "-" means no value
- a hidden byte-order mark at the start of the file (utf-8-sig)
- local German timestamps, converted to UTC so that the clock-change hours
  are neither repeated (October) nor missing (March)
"""
import glob
import hashlib
from pathlib import Path

import pandas as pd

TABLES = ["actual_generation", "actual_consumption", "forecast_generation",
          "forecast_consumption", "prices"]


def load_smard(raw_dir, name, timezone="Europe/Berlin"):
    """Load one SMARD CSV whose file name starts with `name`."""
    matches = sorted(glob.glob(str(Path(raw_dir) / f"{name}*.csv")))
    if not matches:
        raise FileNotFoundError(f"No SMARD file starting with '{name}' in {raw_dir}")
    df = pd.read_csv(matches[0], sep=";", thousands=",", decimal=".",
                     na_values="-", encoding="utf-8-sig")
    local = pd.to_datetime(df["Start date"], format="%b %d, %Y %I:%M %p")
    df["Start date"] = (local.dt.tz_localize(timezone, ambiguous="infer")
                             .dt.tz_convert("UTC"))
    df.columns = df.columns.str.replace(r" (Calculated|Original) resolutions", "", regex=True)
    df = df.drop(columns=["End date"])
    # A column that is empty for the whole period carries no information
    # (Nuclear after the April 2023 shutdown, the old DE/AT/LU price zone).
    return df.dropna(axis=1, how="all")


def validate(df, name):
    """Fail loudly if the hours are not unique and exactly one hour apart."""
    ts = df["Start date"]
    problems = []
    if ts.duplicated().any():
        problems.append(f"{int(ts.duplicated().sum())} duplicate hours")
    if not (ts.diff().dropna() == pd.Timedelta(hours=1)).all():
        problems.append("timestamps are not exactly one hour apart")
    if problems:
        raise ValueError(f"{name}: " + "; ".join(problems))
    return {"table": name,
            "rows": len(df),
            "first_hour_utc": ts.min(),
            "last_hour_utc": ts.max(),
            "missing_values": int(df.drop(columns="Start date").isna().sum().sum())}


def raw_data_version(raw_dir):
    """Short fingerprint of the raw files, logged with every MLflow run."""
    digest = hashlib.sha256()
    for path in sorted(Path(raw_dir).glob("*.csv")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def load_all(cfg):
    """Load and validate all five SMARD tables."""
    tables, checks = {}, []
    for key in TABLES:
        df = load_smard(cfg["paths"]["raw_dir"], cfg["files"][key], cfg["timezone"])
        checks.append(validate(df, key))
        tables[key] = df
    return tables, pd.DataFrame(checks)
