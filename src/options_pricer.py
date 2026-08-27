"""
options_pricer.py
------------------
IMPORTANT - read this before assuming gs-quant is doing the pricing math:

gs_quant.instrument.EqOption is a *description* of an option trade. Getting
an actual price or Greeks out of it (`.price()`, `.greeks()`) routes through
Goldman Sachs's Marquee pricing service and requires an institutional
client_id/client_secret - not something available for a portfolio project.

So this module implements a standard closed-form Black-Scholes-Merton
pricer and analytic Greeks ourselves, in plain numpy/scipy. It's used
alongside gs_quant (which powers the realized-vol/risk-stats side of this
project in risk_stats.py) rather than pretending to be gs_quant itself.

If you have Marquee credentials, see `marquee_pricer.py` for a drop-in
replacement that prices the same strategies via gs_quant.instrument.EqOption
and gs_quant.risk instead of the formulas below.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import log, sqrt, exp
from typing import Literal

from scipy.stats import norm

OptionType = Literal["call", "put"]


@dataclass
class OptionLeg:
    option_type: OptionType
    strike: float
    expiry_years: float  # time to expiry, in years
    quantity: float = 1.0  # positive = long, negative = short
    label: str = ""

    def __post_init__(self):
        if not self.label:
            side = "Long" if self.quantity > 0 else "Short"
            self.label = f"{side} {abs(self.quantity):g}x {self.option_type.title()} K={self.strike:g}"


def _d1_d2(spot: float, strike: float, t: float, r: float, sigma: float) -> tuple[float, float]:
    if t <= 0 or sigma <= 0:
        # Degenerate case guards against div-by-zero at expiry
        t = max(t, 1e-6)
        sigma = max(sigma, 1e-6)
    d1 = (log(spot / strike) + (r + 0.5 * sigma**2) * t) / (sigma * sqrt(t))
    d2 = d1 - sigma * sqrt(t)
    return d1, d2


def bs_price(spot: float, strike: float, t: float, r: float, sigma: float, option_type: OptionType) -> float:
    """Black-Scholes-Merton price of a European option (no dividends)."""
    d1, d2 = _d1_d2(spot, strike, t, r, sigma)
    if option_type == "call":
        return spot * norm.cdf(d1) - strike * exp(-r * t) * norm.cdf(d2)
    else:
        return strike * exp(-r * t) * norm.cdf(-d2) - spot * norm.cdf(-d1)


def bs_greeks(spot: float, strike: float, t: float, r: float, sigma: float, option_type: OptionType) -> dict:
    """Analytic Greeks. Theta is per calendar day, vega per 1 vol point (1%)."""
    d1, d2 = _d1_d2(spot, strike, t, r, sigma)
    pdf_d1 = norm.pdf(d1)
    sign = 1 if option_type == "call" else -1

    delta = sign * norm.cdf(sign * d1)
    gamma = pdf_d1 / (spot * sigma * sqrt(t)) if t > 0 and sigma > 0 else 0.0
    vega = spot * pdf_d1 * sqrt(t) / 100.0  # per 1 vol point
    theta_annual = (
        -(spot * pdf_d1 * sigma) / (2 * sqrt(t))
        - sign * r * strike * exp(-r * t) * norm.cdf(sign * d2)
    )
    theta_per_day = theta_annual / 365.0
    rho = sign * strike * t * exp(-r * t) * norm.cdf(sign * d2) / 100.0  # per 1% rate move

    return {"delta": delta, "gamma": gamma, "vega": vega, "theta": theta_per_day, "rho": rho}


def payoff_at_expiry(spot_at_expiry, strike: float, option_type: OptionType, quantity: float, premium_paid: float):
    """Intrinsic P&L at expiry for one leg, net of premium paid/received."""
    if option_type == "call":
        intrinsic = max(spot_at_expiry - strike, 0.0)
    else:
        intrinsic = max(strike - spot_at_expiry, 0.0)
    return quantity * (intrinsic - premium_paid)


def price_leg(spot: float, r: float, sigma: float, leg: OptionLeg) -> dict:
    price = bs_price(spot, leg.strike, leg.expiry_years, r, sigma, leg.option_type)
    greeks = bs_greeks(spot, leg.strike, leg.expiry_years, r, sigma, leg.option_type)
    scaled_greeks = {k: v * leg.quantity for k, v in greeks.items()}
    return {
        "leg": leg,
        "price": price,  # price of ONE option, per share
        "premium": price * leg.quantity,  # signed: negative if short (you receive)
        **scaled_greeks,
    }


def price_strategy(spot: float, r: float, sigma: float, legs: list[OptionLeg]) -> dict:
    """Prices a multi-leg strategy and aggregates net Greeks/cost."""
    leg_results = [price_leg(spot, r, sigma, leg) for leg in legs]
    totals = {"net_premium": 0.0, "delta": 0.0, "gamma": 0.0, "vega": 0.0, "theta": 0.0, "rho": 0.0}
    for res in leg_results:
        totals["net_premium"] += res["premium"]
        for g in ("delta", "gamma", "vega", "theta", "rho"):
            totals[g] += res[g]
    return {"legs": leg_results, "totals": totals}


def strategy_payoff_curve(spot_range, legs: list[OptionLeg], leg_prices: list[float]):
    """Returns list of net P&L values across a range of underlying prices at expiry."""
    curve = []
    for s in spot_range:
        pnl = sum(
            payoff_at_expiry(s, leg.strike, leg.option_type, leg.quantity, price)
            for leg, price in zip(legs, leg_prices)
        )
        curve.append(pnl)
    return curve
