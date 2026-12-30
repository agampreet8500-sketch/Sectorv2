# Sector Momentum Backtester

Does holding the three strongest sector ETFs beat holding SPY?

## Run it
    pip install -r requirements.txt
    pytest
    python backtest.py
    python report.py
    python findings.py
    streamlit run app.py

Results are saved in `output/`.

## Method
- Data: Yahoo Finance adjusted daily closes, reduced to completed month-ends
- Signal: trailing 6-month return at month-end
- Portfolio: top 3 of 9 sectors, equal weight, held the following month
- Costs: 0.10% of each dollar traded (assumed), including the first purchase
- Look-ahead control: a signal from month t only earns month t+1's return

## Limitations
- Assumes you trade at the same month-end close used to compute the signal
- No taxes; costs are a flat estimate
- Free data can contain errors and can be revised
- Drawdown is measured at month-ends, so drops within a month are missed
- The nine-ETF list leaves out newer sector funds (XLRE, XLC), and sector
  definitions have changed over time
- A past pattern may not continue

## Findings
Run `python findings.py`; it writes `output/FINDINGS.md`.

## Machine learning
- Target: does a sector beat SPY next month?
- Features: 1-month return, 6-month return, 6-month volatility, 6-month return vs SPY
- Walk-forward: retrained monthly on past outcomes only, after 60 months of history
- No settings are tuned. The last 36 months are also reported on their own.
- Limitations: few independent observations, sectors move together, weak signals
  are likely, and changing settings after seeing the last 36 months would spoil that test
