"""Phase 1: sector momentum backtest. Run with: python backtest.py"""
from pathlib import Path

import pandas as pd

SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB"]
BENCHMARK = "SPY"
START = "1998-12-22"   # first trading day of the sector ETFs
LOOKBACK = 6           # months of momentum
TOP_N = 3              # sectors held
COST_RATE = 0.001      # 0.10% of every dollar bought or sold (an assumption)
OUT = Path("output")


def download_prices() -> pd.DataFrame:
    """Daily adjusted closes (splits and dividends included) from Yahoo Finance."""
    local = Path("daily_prices.csv")
    if local.exists():                     # use a saved copy so results repeat
        saved = pd.read_csv(local, index_col=0, parse_dates=True)
        return saved[SECTORS + [BENCHMARK]].dropna(how="all")
    import yfinance as yf

    data = yf.download(SECTORS + [BENCHMARK], start=START,
                       auto_adjust=True, progress=False)
    prices = data["Close"]
    if prices.empty or prices.isna().all().any():
        raise RuntimeError("Download failed for one or more tickers. Try again.")
    return prices


def to_monthly(prices: pd.DataFrame, today=None) -> pd.DataFrame:
    """Last price of each COMPLETED month."""
    today = pd.Timestamp.today() if today is None else pd.Timestamp(today)
    prices = prices.sort_index()
    monthly = prices.resample("ME").last()
    monthly = monthly[monthly.index < today.normalize().replace(day=1)]
    if monthly.isna().any().any():
        raise ValueError("Missing monthly prices. Check the raw data.")
    return monthly


def pick_weights(monthly: pd.DataFrame) -> pd.DataFrame:
    """Target weights decided at each month-end, using only past prices."""
    sectors = monthly[SECTORS]
    momentum = (sectors / sectors.shift(LOOKBACK) - 1).dropna()
    ranks = momentum.rank(axis=1, ascending=False, method="first")
    return (ranks <= TOP_N).astype(float) / TOP_N


def run_backtest(monthly: pd.DataFrame, cost_rate: float = COST_RATE, weights=None):
    weights = pick_weights(monthly) if weights is None else weights
    returns = monthly.pct_change()
    held = pd.Series(0.0, index=SECTORS)   # start in cash
    rows = []

    # Decide at month-end t, earn the return of month t+1
    for signal_date, next_date in zip(weights.index[:-1], weights.index[1:]):
        target = weights.loc[signal_date]
        traded = (target - held).abs().sum()   # buys plus sells
        cost = traded * cost_rate
        month = returns.loc[next_date]
        gross = (target * month[SECTORS]).sum()
        net = (1 - cost) * (1 + gross) - 1
        spy = month[BENCHMARK]
        if not rows:                           # SPY pays to buy in once
            spy = (1 - cost_rate) * (1 + spy) - 1
        rows.append({"date": next_date, "strategy": net, "spy": spy,
                     "gross": gross, "cost": cost, "traded": traded})
        # Weights drift as prices move during the month
        held = target * (1 + month[SECTORS]) / (1 + gross)

    return pd.DataFrame(rows).set_index("date"), weights


def summarize(returns: pd.Series) -> dict:
    growth = (1 + returns).cumprod()
    peak = growth.cummax().clip(lower=1.0)   # the starting $1 counts as a peak
    return {
        "Total return": growth.iloc[-1] - 1,
        "Annualized return": growth.iloc[-1] ** (12 / len(returns)) - 1,
        "Annualized volatility": returns.std() * 12 ** 0.5,
        "Max drawdown (month-end)": (growth / peak - 1).min(),
    }


def main():
    OUT.mkdir(exist_ok=True)
    prices = download_prices()
    prices.to_csv(OUT / "daily_prices.csv")
    monthly = to_monthly(prices)
    results, weights = run_backtest(monthly)

    monthly.to_csv(OUT / "monthly_prices.csv")
    weights.to_csv(OUT / "monthly_allocations.csv")
    results.to_csv(OUT / "monthly_returns.csv")

    table = pd.DataFrame({"Strategy": summarize(results["strategy"]),
                          "SPY": summarize(results["spy"])})
    table.to_csv(OUT / "summary.csv")

    print(f"Test period: {results.index[0]:%b %Y} to {results.index[-1]:%b %Y}")
    print(table.map(lambda x: f"{x:.2%}"))
    latest = weights.iloc[-1]
    print(f"Latest signal ({weights.index[-1]:%b %Y}):",
          ", ".join(latest[latest > 0].index))


if __name__ == "__main__":
    main()
