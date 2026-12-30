"""Explainable research utilities for SectorLab.

Signals are computed from prices available at month-end. Backtests hold them
in the following month. This module does not place trades.
"""
import io
import numpy as np
import pandas as pd
from backtest import SECTORS, BENCHMARK, run_backtest, summarize


def momentum_scores(monthly, lookback):
    """Trailing price return, in decimal units, for each eligible sector."""
    if lookback < 1:
        raise ValueError("Lookback must be positive")
    return monthly[SECTORS].pct_change(lookback, fill_method=None).dropna()


def target_weights(scores, top_n):
    """Create equal-weight allocations, breaking ties by the fixed ETF order."""
    if not 1 <= top_n <= len(SECTORS):
        raise ValueError("Invalid number of sectors")
    ranks = scores.rank(axis=1, ascending=False, method="first")
    return (ranks <= top_n).astype(float) / top_n


def research_run(monthly, lookback=6, top_n=3, cost=0.001,
                 start=None, end=None):
    """Start in cash before the requested return window, retaining warm-up data."""
    scores = momentum_scores(monthly, lookback)
    weights = target_weights(scores, top_n)
    if start is not None:
        weights = weights.loc[weights.index >= pd.Timestamp(start) - pd.offsets.MonthEnd(1)]
    if end is not None:
        weights = weights.loc[weights.index <= pd.Timestamp(end)]
    if len(weights) < 3:
        raise ValueError("Select at least two return months after the lookback.")
    returns, weights = run_backtest(monthly, cost, weights)
    return returns, weights, scores.loc[weights.index]


def metrics(returns, riskfree=0):
    """CAGR is geometric; Sharpe uses arithmetic monthly excess returns."""
    r = returns.dropna()
    if r.empty:
        return {}
    basic = summarize(r)
    monthly_rf = (1 + riskfree) ** (1 / 12) - 1
    vol = r.std()
    basic["Sharpe ratio"] = (r.mean() - monthly_rf) / vol * np.sqrt(12) if vol > 0 else np.nan
    basic["Positive months"] = (r > 0).mean()
    basic["Worst month"] = r.min()
    return basic


def wealth(returns, principal=10000):
    """Include the starting investment so the first month is visible."""
    base = pd.DataFrame([dict.fromkeys(returns.columns, principal)],
                        index=[returns.index[0] - pd.offsets.MonthEnd(1)])
    return pd.concat([base, (1 + returns).cumprod() * principal])


def drawdowns(returns):
    values = wealth(returns, 1)
    return values / values.cummax() - 1


def annual_returns(returns):
    return (1 + returns).groupby(returns.index.year).prod() - 1


def sensitivity(monthly, start, end, cost, lookbacks=(3, 6, 9, 12), holdings=(1, 2, 3, 5)):
    """Exploratory grid on a shared window, not a tuned out-of-sample model."""
    rows = []
    for lookback in lookbacks:
        for n in holdings:
            try:
                r, _, _ = research_run(monthly, lookback, n, cost, start, end)
                rows.append({"Lookback": lookback, "Sectors": n,
                             "CAGR": metrics(r.strategy)["Annualized return"],
                             "SPY CAGR": metrics(r.spy)["Annualized return"],
                             "Months": len(r)})
            except ValueError:
                continue
    p = pd.DataFrame(rows)
    if not p.empty:
        p["Excess CAGR"] = p["CAGR"] - p["SPY CAGR"]
    return p


def workbook(results, weights, scores, summary, metadata, principal):
    """Export derived research outputs; do not embed licensed raw prices."""
    buffer = io.BytesIO()
    tables = {"Summary": summary, "Monthly returns": results,
              "Allocations": weights, "Momentum signals": scores,
              "Portfolio value": wealth(results[["strategy", "spy"]], principal),
              "Assumptions": pd.DataFrame({"Setting": list(metadata), "Value": list(metadata.values())})}
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, frame in tables.items():
            frame.to_excel(writer, sheet_name=name, index=name != "Assumptions")
            ws = writer.sheets[name]
            from openpyxl.styles import Font, PatternFill
            ws.freeze_panes = "B2"
            ws.auto_filter.ref = ws.dimensions
            for cell in ws[1]:
                cell.fill = PatternFill("solid", fgColor="183148")
                cell.font = Font(color="FFFFFF", bold=True)
            for column in ws.columns:
                width = min(55, max(14, max(len(str(c.value or "")) for c in column) + 2))
                ws.column_dimensions[column[0].column_letter].width = width
            for row in ws.iter_rows(min_row=2, min_col=2):
                for cell in row:
                    if isinstance(cell.value, (int, float)) and name != "Assumptions":
                        cell.number_format = ("#,##0.00" if name == "Portfolio value" or
                            (name == "Summary" and ws.cell(cell.row,1).value == "Sharpe ratio") else "0.00%")
    return buffer.getvalue()
