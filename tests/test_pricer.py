import math
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.options_pricer import bs_price, bs_greeks, OptionLeg, price_strategy
from src.strategies import build_strategy, STRATEGY_NAMES


def test_call_put_parity():
    spot, strike, t, r, sigma = 100, 100, 0.5, 0.03, 0.2
    call = bs_price(spot, strike, t, r, sigma, "call")
    put = bs_price(spot, strike, t, r, sigma, "put")
    lhs = call - put
    rhs = spot - strike * math.exp(-r * t)
    assert abs(lhs - rhs) < 1e-6, "put-call parity violated"


def test_call_delta_bounds():
    g = bs_greeks(100, 100, 0.5, 0.03, 0.2, "call")
    assert 0 <= g["delta"] <= 1


def test_put_delta_bounds():
    g = bs_greeks(100, 100, 0.5, 0.03, 0.2, "put")
    assert -1 <= g["delta"] <= 0


def test_all_strategies_build_and_price():
    spot = 150.0
    for name in STRATEGY_NAMES:
        legs = build_strategy(name, spot, expiry_years=30 / 365)
        assert len(legs) >= 2
        result = price_strategy(spot, r=0.045, sigma=0.25, legs=legs)
        assert "net_premium" in result["totals"]
        assert len(result["legs"]) == len(legs)


def test_straddle_is_delta_neutral_ish_atm():
    spot = 100.0
    legs = build_strategy("Long Straddle", spot, expiry_years=30 / 365)
    result = price_strategy(spot, r=0.03, sigma=0.25, legs=legs)
    # ATM straddle: call delta ~0.5, put delta ~-0.5 -> net near zero
    assert abs(result["totals"]["delta"]) < 0.15


if __name__ == "__main__":
    test_call_put_parity()
    test_call_delta_bounds()
    test_put_delta_bounds()
    test_all_strategies_build_and_price()
    test_straddle_is_delta_neutral_ish_atm()
    print("All tests passed.")
