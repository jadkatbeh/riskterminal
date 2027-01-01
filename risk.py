
from statistics import NormalDist
import numpy as np
import pandas as pd
from matplotlib.cbook import get_sample_data


def sample():
    prices = pd.read_csv(
        get_sample_data("Stocks.csv", asfileobj=False),
        comment="#",
        index_col="Date",
        parse_dates=True,
    )
    return prices.loc[:"2021", ["IBM", "AAPL", "MSFT", "ADBE"]].dropna()


def portfolio(prices, weights):
    w = np.asarray(weights, dtype=float)
    if w.shape != (prices.shape[1],) or not np.isclose(w.sum(), 1) or (w < 0).any():
        raise ValueError("Long-only weights must total 100%.")
    if not prices.index.is_unique or not prices.index.is_monotonic_increasing:
        raise ValueError("Dates must be unique and increasing.")
    if not np.isfinite(prices.values).all() or (prices <= 0).any().any():
        raise ValueError("Prices must be finite and positive.")
    return prices.pct_change(fill_method=None).iloc[1:] @ w


def forecasts(r, window, confidence):
    # The last forecast has no realized loss yet.
    if len(r) <= window or window < 2 or not 0 < confidence < 1:
        raise ValueError("Need more returns than the window and valid confidence.")
    loss = -r.reset_index(drop=True).reindex(range(len(r) + 1))
    past = loss.shift().rolling(window)
    frame = pd.DataFrame(
        {
            "Loss": loss,
            "Historical": past.quantile(confidence),
            "Gaussian": past.mean() + NormalDist().inv_cdf(confidence) * past.std(),
        }
    )
    frame = frame.iloc[window:].copy()
    latest = frame.iloc[-1, 1:].copy()
    tail = -r.iloc[-window:]
    latest["Historical ES"] = tail[tail >= latest.Historical].mean()
    scored = frame.iloc[:-1].copy()
    scored.index = r.index[window:]
    return scored, latest


def simulate(r, periods, paths=10000, seed=42):
    logs = np.log1p(r)
    shocks = np.random.default_rng(seed).normal(
        logs.mean(), logs.std(), (paths, periods)
    )
    return np.exp(np.cumsum(shocks, axis=1))


def stress(r):
    rows = {}
    for name, start, end in [
        ("Financial crisis", "2008-09", "2009-02"),
        ("Pandemic selloff", "2020-02", "2020-03"),
        ("2022 first half", "2022-01", "2022-06"),
    ]:
        months = r.index.to_period("M")
        span = pd.period_range(start, end, freq="M")
        if span.isin(months).all() and months.max() > span[-1]:
            rows[name] = (1 + r[months.isin(span)]).prod() - 1
    return pd.Series(rows, dtype=float)
