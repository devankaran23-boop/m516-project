"""Stage 3 - the walk-forward split and the four forecasters."""
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

CATEGORICAL = ["hour", "dayofweek", "month"]


def walk_forward_splits(data, train_only_months):
    """Yield (test month, train rows, test rows).

    Each month is predicted by a model trained only on the months before it,
    exactly as the forecast would be used in practice.
    """
    months = data["period"].unique()
    for month in months[train_only_months:]:
        yield month, data["period"] < month, data["period"] == month


def make_forecasters(data, cfg):
    """Return {name: function(train_rows, test_rows) -> predictions}."""
    target = data[cfg["target"]]
    X = data[cfg["features"]]
    X_linear = pd.get_dummies(X, columns=CATEGORICAL, drop_first=True, dtype=float)

    def naive(train, test):
        # Same hour two days earlier: the newest actual value known at 18:30
        return data.loc[test, "share_lag48"]

    def official(train, test):
        # Grid operators' day-ahead forecast: the benchmark to beat
        return data.loc[test, "share_official"]

    def linear_regression(train, test):
        model = LinearRegression().fit(X_linear[train], target[train])
        return pd.Series(model.predict(X_linear[test]), index=data.index[test])

    def gradient_boosting(train, test):
        model = HistGradientBoostingRegressor(**cfg["gradient_boosting"])
        model.fit(X[train], target[train])
        return pd.Series(model.predict(X[test]), index=data.index[test])

    return {"naive": naive,
            "official": official,
            "linear_regression": linear_regression,
            "gradient_boosting": gradient_boosting}
