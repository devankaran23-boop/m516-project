"""Checks that guard the three things most likely to silently break the results."""
import numpy as np
import pandas as pd
import pytest

from src.config import load_config
from src.data import load_all
from src.features import build_dataset
from src.models import walk_forward_splits


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def tables(cfg):
    return load_all(cfg)[0]


@pytest.fixture(scope="module")
def data(tables, cfg):
    return build_dataset(tables, cfg)


def test_every_table_has_unique_hourly_utc_timestamps(tables):
    for name, df in tables.items():
        ts = df["Start date"]
        assert str(ts.dt.tz) == "UTC", name
        assert ts.is_unique, f"{name}: repeated hours (clock change not handled)"
        assert (ts.diff().dropna() == pd.Timedelta(hours=1)).all(), f"{name}: gaps"


def test_lag_features_only_use_values_from_48_hours_earlier(data):
    actual = data.set_index("Start date")["share_actual"]
    earlier = data["Start date"] - pd.Timedelta(hours=48)
    known = earlier.isin(actual.index)
    assert known.mean() > 0.95
    expected = actual.loc[earlier[known]].to_numpy()
    assert np.allclose(data.loc[known, "share_lag48"].to_numpy(), expected)


def test_walk_forward_trains_only_on_earlier_months(data, cfg):
    splits = list(walk_forward_splits(data, cfg["train_only_months"]))
    assert len(splits) == 12
    for month, train, test in splits:
        assert data.loc[train, "Start date"].max() < data.loc[test, "Start date"].min(), month
