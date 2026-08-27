"""
marquee_pricer.py
------------------
OPTIONAL module - only usable if you have a Goldman Sachs Marquee
client_id/client_secret (institutional GS clients only).

This shows how the same strategies built in strategies.py would be priced
by gs-quant's *actual* engine instead of the local Black-Scholes pricer in
options_pricer.py. Not wired into app.py by default since most users of
this project won't have credentials - swap it in yourself if you do.

Usage (requires credentials):
    from gs_quant.session import GsSession, Environment
    GsSession.use(Environment.PROD, client_id="...", client_secret="...")

    from src.marquee_pricer import price_strategy_marquee
    result = price_strategy_marquee("AAPL UN", legs)
"""
from __future__ import annotations

from gs_quant.common import OptionType, OptionStyle
from gs_quant.instrument import EqOption
from gs_quant.risk import EqDelta, EqGamma, EqVega
from gs_quant.markets.portfolio import Portfolio

from src.options_pricer import OptionLeg


def _to_eq_option(underlier: str, leg: OptionLeg) -> EqOption:
    return EqOption(
        underlier=underlier,
        expiration_date=f"{int(leg.expiry_years * 365)}d",
        strike_price=leg.strike,
        option_type=OptionType.Call if leg.option_type == "call" else OptionType.Put,
        option_style=OptionStyle.European,
        number_of_options=leg.quantity,
    )


def price_strategy_marquee(underlier: str, legs: list[OptionLeg]) -> dict:
    """Requires an active GsSession (see module docstring)."""
    portfolio = Portfolio([_to_eq_option(underlier, leg) for leg in legs])
    portfolio.resolve()

    prices = portfolio.price()
    greeks = portfolio.calc((EqDelta, EqGamma, EqVega))

    return {"prices": prices, "greeks": greeks}
