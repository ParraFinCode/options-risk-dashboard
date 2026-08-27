"""
data_source.py
---------------
Provides daily close price history for a ticker.

Tries yfinance first (real market data). If it's unavailable (no network,
not installed, rate-limited, etc.) it falls back to a seeded Geometric
Brownian Motion path so the rest of the dashboard always has something
sensible to work with. This keeps local dev / demoing painless without
making the fallback invisible - callers get a flag telling them which
source was used.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Per-ticker starting price / annual drift / annual vol assumptions used
# only for the synthetic fallback. Loosely realistic, not calibrated.
_SYNTHETIC_PARAMS = {
    "AAPL": (190.0, 0.12, 0.28),
    "MSFT": (420.0, 0.13, 0.24),
    "SPY": (560.0, 0.09, 0.15),
    "TSLA": (250.0, 0.05, 0.55),
    "NVDA": (130.0, 0.20, 0.50),
}
_DEFAULT_PARAMS = (100.0, 0.08, 0.30)


def _synthetic_series(ticker: str, days: int, seed: int = 42) -> pd.Series:
    s0, mu, sigma = _SYNTHETIC_PARAMS.get(ticker.upper(), _DEFAULT_PARAMS)
    rng = np.random.default_rng(abs(hash(ticker.upper())) % (2**32) + seed)
    dt = 1 / 252
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    shocks = rng.normal((mu - 0.5 * sigma**2) * dt, sigma * np.sqrt(dt), size=len(dates))
    path = s0 * np.exp(np.cumsum(shocks))
    return pd.Series(path, index=dates, name=ticker.upper())


def get_price_history(ticker: str, days: int = 252) -> tuple[pd.Series, str]:
    """
    Returns (price_series, source) where source is 'yfinance' or 'synthetic'.
    """
    try:
        import yfinance as yf  # local import: optional dependency

        hist = yf.Ticker(ticker).history(period=f"{max(days, 30)}d", auto_adjust=True)
        if hist is None or hist.empty or "Close" not in hist:
            raise ValueError("empty history")
        series = hist["Close"].tail(days)
        series.index = pd.to_datetime(series.index.tz_localize(None) if series.index.tz else series.index)
        series.name = ticker.upper()
        return series, "yfinance"
    except Exception:
        return _synthetic_series(ticker, days), "synthetic"
