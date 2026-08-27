# Options Strategy Risk Dashboard

An interactive dashboard for exploring multi-leg options strategies, built
on top of [GS Quant](https://github.com/goldmansachs/gs-quant) — Goldman
Sachs' open-source Python toolkit for quantitative finance.

Pick a ticker and a strategy (straddle, strangle, vertical spreads, collar,
iron condor), and see:

- Realized volatility, drawdown, and return stats — computed with
  `gs_quant.timeseries`
- The strategy priced leg-by-leg, with net Greeks (delta / gamma / vega / theta)
- A payoff diagram at expiry

## Honest note on what gs-quant is doing here

`gs_quant` splits cleanly into two tiers:

1. **Open, no-credentials-needed** — `gs_quant.timeseries` (returns,
   realized volatility, percentiles, drawdown, econometrics, etc). This
   runs on any local pandas `Series` and powers the risk-stats half of this
   dashboard (`src/risk_stats.py`).
2. **Marquee-API-gated** — actually pricing an `EqOption` instrument or
   pulling live Greeks (`.price()`, `.calc()`) routes through Goldman's
   Marquee risk engine and requires an institutional `client_id`/`client_secret`.

Since (2) isn't available outside GS's institutional clients, the option
pricing in this project (`src/options_pricer.py`) is a **standard
closed-form Black-Scholes-Merton pricer we wrote ourselves**, fed by the
ticker's own realized volatility from gs-quant. It is *not* gs-quant's
pricing engine, and the code says so.

If you do have Marquee credentials, `src/marquee_pricer.py` shows how to
swap in real `gs_quant.instrument.EqOption` + `gs_quant.risk` pricing for
the same strategies instead.

## Project layout

```
options_risk_dashboard/
├── app.py                  # Streamlit UI
├── src/
│   ├── data_source.py       # price history: yfinance, falls back to seeded synthetic GBM
│   ├── risk_stats.py        # gs_quant.timeseries-based analytics
│   ├── options_pricer.py    # local Black-Scholes pricer + Greeks + payoff curves
│   ├── strategies.py        # strategy templates (straddle, strangle, spreads, collar, condor)
│   └── marquee_pricer.py    # optional: real gs-quant Marquee pricing (needs GS credentials)
└── tests/
    └── test_pricer.py       # put-call parity, delta bounds, strategy sanity checks
```

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

No API keys are needed to run the dashboard. If `yfinance` can't reach the
network (or the ticker isn't found), it falls back to a seeded synthetic
price path so the app still works end-to-end — a warning banner tells you
when that's happening.

## Run tests

```bash
python3 tests/test_pricer.py
```

## Ideas for extending this

- Swap the constant-vol Black-Scholes assumption for a local vol surface
  fit to real listed option quotes (e.g. via a small options-chain API)
- Add `gs_quant.timeseries` correlation/beta analytics for a two-asset
  spread or pairs-trade strategy
- Wire in `marquee_pricer.py` for real desk-grade pricing if you get
  institutional GS access
- Add a Monte Carlo P&L distribution (not just the expiry payoff diagram)
  using the realized vol as the simulation input
