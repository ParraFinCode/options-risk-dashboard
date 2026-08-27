"""
strategies.py
-------------
Templates that build a list of OptionLeg objects for common structures,
given a spot price and a "moneyness spacing" (as a fraction of spot) so
strikes scale sensibly across any ticker/price level.
"""
from __future__ import annotations

from src.options_pricer import OptionLeg

STRATEGY_NAMES = [
    "Long Straddle",
    "Long Strangle",
    "Bull Call Spread",
    "Bear Put Spread",
    "Protective Collar",
    "Iron Condor",
]


def build_strategy(name: str, spot: float, expiry_years: float, spacing_pct: float = 0.05) -> list[OptionLeg]:
    step = spot * spacing_pct

    if name == "Long Straddle":
        k = round(spot, 2)
        return [
            OptionLeg("call", k, expiry_years, 1, "Long Call (ATM)"),
            OptionLeg("put", k, expiry_years, 1, "Long Put (ATM)"),
        ]

    if name == "Long Strangle":
        return [
            OptionLeg("call", round(spot + step, 2), expiry_years, 1, "Long Call (OTM)"),
            OptionLeg("put", round(spot - step, 2), expiry_years, 1, "Long Put (OTM)"),
        ]

    if name == "Bull Call Spread":
        return [
            OptionLeg("call", round(spot, 2), expiry_years, 1, "Long Call (ATM)"),
            OptionLeg("call", round(spot + 2 * step, 2), expiry_years, -1, "Short Call (OTM)"),
        ]

    if name == "Bear Put Spread":
        return [
            OptionLeg("put", round(spot, 2), expiry_years, 1, "Long Put (ATM)"),
            OptionLeg("put", round(spot - 2 * step, 2), expiry_years, -1, "Short Put (OTM)"),
        ]

    if name == "Protective Collar":
        # Long stock assumed separately; this prices the option overlay only.
        return [
            OptionLeg("put", round(spot - 2 * step, 2), expiry_years, 1, "Long Put (protection)"),
            OptionLeg("call", round(spot + 2 * step, 2), expiry_years, -1, "Short Call (financing)"),
        ]

    if name == "Iron Condor":
        return [
            OptionLeg("put", round(spot - 3 * step, 2), expiry_years, 1, "Long Put (far OTM)"),
            OptionLeg("put", round(spot - 1.5 * step, 2), expiry_years, -1, "Short Put"),
            OptionLeg("call", round(spot + 1.5 * step, 2), expiry_years, -1, "Short Call"),
            OptionLeg("call", round(spot + 3 * step, 2), expiry_years, 1, "Long Call (far OTM)"),
        ]

    raise ValueError(f"Unknown strategy: {name}")
