# SectorLab — Sector Rotation Research

An independent finance and data science research project, based on the original Sector Momentum Backtester. The platform compares historical equal-weight sector momentum with a passive SPY benchmark, and evaluates the original walk-forward logistic regression experiment.

## Run locally

From the extracted project folder, with Python 3.12 recommended:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

Go to http://localhost:8501 if your browser does not open. The default loads adjusted historical daily closes using the existing data pipeline. If data cannot be retrieved, upload your own appropriately licensed `daily_prices.csv` (dates in first column; XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB, SPY columns) or intentionally enable synthetic demo mode. Synthetic data is always marked as such.

## Deploy the upgrade to your existing Streamlit application

1. Make a backup of the current repository or create a branch first.
2. Copy the extracted project's contents into your local repository or upload the files to the GitHub repository's root, replacing matching names. Keep the hidden `.streamlit/config.toml` file; it sets the theme. Do not upload raw market data, private credentials or generated Excel files.
3. Commit the changes to the branch that the existing Streamlit app uses. On Streamlit Community Cloud, keep the entrypoint `app.py`. If the deployment does not automatically rebuild, reboot the app from its management page.
4. Open the deployed app and confirm historical source mode, settings, charts, exports and model results.

## Research features

- Configurable lookback, number of holdings, transaction-cost assumption, starting capital, test dates and risk-free assumption.
- Six views: overview, sector signals, risk and performance, model research, parameter sensitivity, methodology and export.
- A fresh backtest begins in cash before its selected return window; historical warm-up data is retained.
- Monthly return and allocation tables, date-selected rankings, allocation heatmaps, calendar-year returns, drawdowns, rolling return, turnover and Sharpe analysis.
- Strategy lab compares parameters on a common window; this is **exploratory**, not a way to claim out-of-sample model performance.
- Model research uses the original fixed six-month/top-three baseline; it compares the three model-era strategies on overlapping dates. Slicing model results rebases the ongoing simulation, rather than charging a new entrance cost.
- Excel export contains derived outputs and assumptions, not raw price data.

## Findings and limitations

See `FINDINGS.md` for the preserved findings from the *original* study. Those numbers apply to its historical data snapshot and fixed parameters, not every configuration of the updated app. The application recalculates its figures. The original data was not included in the public repository.

The original 2004–2026 common-period study reported lower annualized returns for both momentum and logistic regression than SPY; the model ROC AUC was about 0.50. These are hypothesis-test results, not a failed project. See `ORIGINAL_README.md` for the original methodology and `LEARNING.md` for explanations.

Assumptions include month-end timing, flat transaction cost, no taxes, nine original sector ETFs with evolving sector classifications, and adjusted prices. Monthly drawdown omits intramonth lows. Parameter searches risk overfitting. The dashboard simulates historical results and does not place trades.

## Verification

The original six tests plus five new analytical tests passed; the dashboard was also exercised through Streamlit's AppTest with synthetic inputs, including changed sector count, model mode and parameter grid. This upgrade was not independently rerun on the original historical CSV, which was not present in the public repo. Verify live data and figures after deploying.

Test environment: Python 3.12, pandas 2.2.3, numpy 2.3.5, scikit-learn 1.8.0, Streamlit 1.69.0, Altair 6.4.0, openpyxl 3.1.5, yfinance 1.9.0.

## Learning the source

- `backtest.py`: original price collection, ranking, portfolio rebalancing, costs and performance.
- `model.py`: original feature engineering and expanding walk-forward logistic regression.
- `analytics.py`: configurable signals, return-window selection, risk metrics, sensitivity grid and Excel export.
- `app.py`: the dashboard's widgets and chart construction.
- `test_backtest.py` and `test_analytics.py`: known-answer checks.
