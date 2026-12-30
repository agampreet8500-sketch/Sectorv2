# Learning log

## Lesson 1: Data (download_prices, to_monthly)
- **DataFrame:** a table in Pandas. Here, rows are dates and columns are tickers.
- **Function:** a reusable block of code that starts with `def`.
- **resample("ME").last():** groups days by month and keeps the last price.
- **Adjusted price:** price corrected for dividends and splits.

**Exercise:** Open `output/monthly_prices.csv`. Calculate XLK's return for one month by hand: new / old - 1.

## Lesson 2: Signal (pick_weights)
- **shift(6):** looks 6 rows back.
- **Momentum:** price today / price 6 months ago - 1. From 100 to 112 is 12%.
- **rank:** orders sectors, 1 = strongest.
- **Weight:** share of the money in each holding. Top 3 get 1/3 each.

**Exercise:** Pick one month and find the top 3 yourself. Check them against `monthly_allocations.csv`.

## Lesson 3: Backtest (run_backtest)
- **for loop:** repeats the steps once per month.
- **Look-ahead bias:** using information you would not have had yet.
- **Portfolio return:** sum of weight x return.
- **Drift:** winners become a bigger share, so you trade to get back to 1/3.
- **Cost:** dollars traded x 0.10%. Net = (1 - cost) x (1 + gross) - 1.

**Exercise:** Set COST_RATE to 0 and then 0.005. What changes, and why? Set it back to 0.001.

## Lesson 4: Results (summarize)
- **Total return:** multiply every (1 + monthly return), then subtract 1.
- **Annualized return:** ending growth ^ (12 / months) - 1.
- **Volatility:** standard deviation of monthly returns x square root of 12.
- **Max drawdown:** worst fall from a previous high.

**Exercise:** A portfolio falls 50% and then rises 50%. What is the total return?

## Interview prep
1. How did you avoid look-ahead bias?
2. Why compare with SPY?
3. Why can frequent trading hurt returns?
4. Your strategy has a higher return but a bigger drawdown. Is it better?
5. Why should you avoid trying many settings and reporting only the best one?

## Lesson 5: Risk, Excel and dashboard (report.py, app.py)
- **Sharpe ratio:** (annual average return - risk-free rate) / annual volatility. Reward per unit of risk.
- **Turnover:** share of the portfolio replaced per year (buys plus sells, divided by 2).
- **Streamlit:** turns a Python script into a web page.

**Exercise:** Change the yellow risk-free cell to 4%. Which Sharpe ratio drops more, and why?

## Lesson 6: Machine learning (model.py)
- **Feature:** an input the model uses. **Target:** what it predicts.
- **Logistic regression:** turns a weighted sum of features into a probability from 0 to 1.
- **StandardScaler:** puts features on a similar scale, using training data only.
- **Walk-forward:** train on the past, predict the next month, move forward, repeat.
- **ROC AUC:** how well probabilities rank winners above losers. 0.5 is a coin flip.

**Exercise:** Why would a random train/test split be wrong for this project?

## More interview prep
6. Why can a model be over 50% accurate and still be useless?
7. What would make you distrust a great backtest result?

## SectorLab upgrade — learning exercises

1. Read `research_run()` in analytics.py. Explain why the return window starts one month after its first signal and why we retain prices before the selected start.
2. Make a tiny fictional dataset of three sector returns. Rank them, manually calculate a two-sector equal-weight return, and verify it against your own Python function.
3. Change the number of sectors held and inspect the weights. Explain why more sectors do not necessarily produce a higher return.
4. Compare a 0 bps cost run with a 10 bps run. Explain gross turnover, transaction costs, and the way holdings drift.
5. Read `metrics()`. Calculate a Sharpe ratio from a short list of monthly returns. Explain why CAGR and arithmetic returns are different.
6. Explain why the original model's ROC AUC around 0.50 is not predictive evidence. Describe the difference between walk-forward evaluation and an ordinary random train/test split.
7. In the strategy lab, explain why the highest in-sample return is not a reliable next-month strategy. Propose a separate validation period.
8. Download your workbook and reproduce one return, allocation and drawdown formula independently in Excel.
