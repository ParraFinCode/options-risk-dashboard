"""
risk_stats.py
-------------
Market risk analytics built directly on gs_quant.timeseries.

These functions operate purely on a local pandas Series of prices, so
they do not require a Marquee/GS session or API credentials - this is
the genuinely open, usable-by-anyone slice of the gs-quant toolkit.
"""
from __future__ import annotations

import pandas as pd
from gs_quant.timeseries import returns, volatility, Window
from gs_quant.timeseries.statistics import percentile


def compute_returns(prices: pd.Series) -> pd.Series:
    """Simple daily returns via gs_quant.timeseries.returns."""
    return returns(prices)


def realized_vol(prices: pd.Series, window: int = 21) -> pd.Series:
    """Annualized rolling realized volatility via gs_quant.timeseries.volatility.

    gs_quant's volatility() already annualizes (expressed in vol points, e.g. 25.3 = 25.3%).
    """
    return volatility(prices, Window(window, window))


def drawdown(prices: pd.Series) -> pd.Series:
    """Peak-to-trough drawdown series, in percent (negative values)."""
    running_max = prices.cummax()
    return (prices / running_max - 1.0) * 100.0


def summary_stats(prices: pd.Series) -> dict:
    """A compact risk summary for the dashboard header."""
    rets = compute_returns(prices).dropna()
    vol_21d = realized_vol(prices, 21).dropna()
    vol_63d = realized_vol(prices, 63).dropna()
    dd = drawdown(prices)

    last_price = float(prices.iloc[-1])
    ann_return = float(rets.mean() * 252 * 100) if len(rets) else float("nan")

    return {
        "last_price": last_price,
        "annualized_return_pct": ann_return,
        "realized_vol_21d_pct": float(vol_21d.iloc[-1]) if len(vol_21d) else float("nan"),
        "realized_vol_63d_pct": float(vol_63d.iloc[-1]) if len(vol_63d) else float("nan"),
        "vol_percentile_1y": (
            float(percentile(vol_21d, 50)) if len(vol_21d) else float("nan")
        ),
        "max_drawdown_pct": float(dd.min()) if len(dd) else float("nan"),
        "current_drawdown_pct": float(dd.iloc[-1]) if len(dd) else float("nan"),
    }
