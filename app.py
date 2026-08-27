"""
Options Strategy Risk Dashboard
--------------------------------
Pick a ticker + options strategy, and see:
  - Realized volatility / drawdown stats computed with gs_quant.timeseries
  - A multi-leg option strategy priced with a local Black-Scholes engine,
    using the ticker's own realized vol as the pricing input
  - Net Greeks and a payoff diagram at expiry

Run with:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

from src.data_source import get_price_history
from src.risk_stats import summary_stats, realized_vol, drawdown
from src.strategies import STRATEGY_NAMES, build_strategy
from src.options_pricer import price_strategy, strategy_payoff_curve

st.set_page_config(page_title="Options Strategy Risk Dashboard", layout="wide")

st.title("📊 Options Strategy Risk Dashboard")
st.caption(
    "Risk analytics powered by **gs_quant.timeseries** (Goldman Sachs' GS Quant toolkit). "
    "Option pricing uses a local Black-Scholes engine calibrated to the ticker's own realized "
    "volatility — see the README for why (gs-quant's live option pricing requires Marquee "
    "institutional credentials)."
)

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Setup")
    ticker = st.text_input("Ticker", value="AAPL").strip().upper()
    lookback_days = st.slider("Price history lookback (trading days)", 60, 504, 252, step=21)
    strategy_name = st.selectbox("Options strategy", STRATEGY_NAMES, index=0)
    expiry_days = st.slider("Days to expiry", 7, 180, 30, step=1)
    spacing_pct = st.slider("Strike spacing (% of spot per step)", 0.01, 0.15, 0.05, step=0.01)
    risk_free_rate = st.slider("Risk-free rate (%)", 0.0, 8.0, 4.5, step=0.25) / 100.0
    vol_window = st.selectbox("Realized vol window for pricing", [10, 21, 63], index=1)
    st.markdown("---")
    run = st.button("Run analysis", type="primary", use_container_width=True)

if not run and "prices" not in st.session_state:
    st.info("Set your parameters in the sidebar and click **Run analysis** to get started.")
    st.stop()

# ---------------------------------------------------------------- data + stats
prices, source = get_price_history(ticker, days=lookback_days)
if source == "synthetic":
    st.warning(
        f"Could not fetch live data for **{ticker}** (no network access or yfinance unavailable) — "
        "showing a seeded synthetic price path instead so the dashboard still works end to end."
    )

stats = summary_stats(prices)
spot = stats["last_price"]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Last price", f"${spot:,.2f}")
col2.metric("21d realized vol", f"{stats['realized_vol_21d_pct']:.1f}%")
col3.metric("63d realized vol", f"{stats['realized_vol_63d_pct']:.1f}%")
col4.metric("Max drawdown", f"{stats['max_drawdown_pct']:.1f}%")

st.subheader(f"{ticker} — price & realized volatility (gs_quant.timeseries)")
c1, c2 = st.columns(2)
with c1:
    st.line_chart(prices, height=260)
    st.caption("Daily close price" + (" (synthetic)" if source == "synthetic" else ""))
with c2:
    vol_series = realized_vol(prices, vol_window).dropna()
    st.line_chart(vol_series, height=260)
    st.caption(f"{vol_window}-day annualized realized volatility (%)")

with st.expander("Drawdown history"):
    st.area_chart(drawdown(prices), height=200)

# ---------------------------------------------------------------- strategy pricing
st.subheader(f"Strategy: {strategy_name}")

expiry_years = expiry_days / 365.0
sigma = stats[f"realized_vol_{vol_window}d_pct"] / 100.0
legs = build_strategy(strategy_name, spot, expiry_years, spacing_pct)
result = price_strategy(spot, risk_free_rate, sigma, legs)

leg_rows = []
for lr in result["legs"]:
    leg_rows.append(
        {
            "Leg": lr["leg"].label,
            "Strike": round(lr["leg"].strike, 2),
            "Price/contract": round(lr["price"], 2),
            "Premium (signed)": round(lr["premium"], 2),
            "Delta": round(lr["delta"], 3),
            "Gamma": round(lr["gamma"], 4),
            "Vega": round(lr["vega"], 3),
            "Theta/day": round(lr["theta"], 3),
        }
    )
st.dataframe(pd.DataFrame(leg_rows), use_container_width=True, hide_index=True)

t = result["totals"]
g1, g2, g3, g4, g5 = st.columns(5)
g1.metric("Net premium", f"${t['net_premium']:.2f}", help="Negative = net credit received")
g2.metric("Net Delta", f"{t['delta']:.3f}")
g3.metric("Net Gamma", f"{t['gamma']:.4f}")
g4.metric("Net Vega", f"{t['vega']:.3f}")
g5.metric("Net Theta/day", f"{t['theta']:.3f}")

# ---------------------------------------------------------------- payoff diagram
st.subheader("Payoff at expiry")
spot_range = np.linspace(spot * 0.7, spot * 1.3, 121)
leg_prices = [lr["price"] for lr in result["legs"]]
curve = strategy_payoff_curve(spot_range, legs, leg_prices)
payoff_df = pd.DataFrame({"Underlying price at expiry": spot_range, "Net P&L": curve}).set_index(
    "Underlying price at expiry"
)
st.line_chart(payoff_df, height=320)
st.caption(
    f"Assumes European exercise, no dividends, r={risk_free_rate*100:.2f}%, "
    f"σ={sigma*100:.1f}% (from {vol_window}d realized vol), {expiry_days} days to expiry."
)

st.session_state["prices"] = prices
