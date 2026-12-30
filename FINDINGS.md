# Findings

Test period: Jul 2004 to Nov 2026

## Full test

| Measure | ML | Momentum | SPY |
|---|---|---|---|
| Total return | 378.4% | 504.3% | 861.1% |
| Annualized return | 7.2% | 8.4% | 10.6% |
| Annualized volatility | 16.6% | 14.2% | 14.7% |
| Max drawdown (month-end) | -49.7% | -44.8% | -50.8% |

## Last 36 months

| Measure | ML | Momentum | SPY |
|---|---|---|---|
| Total return | 63.9% | 19.7% | 66.5% |
| Annualized return | 17.9% | 6.2% | 18.5% |
| Annualized volatility | 14.2% | 12.2% | 11.8% |
| Max drawdown (month-end) | -8.2% | -11.7% | -7.6% |

## Model quality

| Measure | Full test | Last 36 months |
|---|---|---|
| Accuracy | 49.0% | 49.1% |
| Always-guess-majority accuracy | 51.1% | 53.7% |
| ROC AUC (0.5 = coin flip) | 0.496 | 0.443 |

## Conclusion

Momentum did not beat SPY and the ML strategy did not beat SPY on annualized return. Compare volatility and drawdown before calling either one better.

## Resume bullets (check against the tables above)

- Built a Python backtester for 9 sector ETFs over 22 years with transaction costs and look-ahead bias tests

- Compared 6-month momentum (8.4% annualized) with SPY (10.6%), measuring volatility, drawdown and turnover

- Tested logistic regression with walk-forward validation (AUC 0.50, 7.2% annualized)
