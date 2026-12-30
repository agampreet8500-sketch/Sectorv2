"""Phase 2: Excel workbook. python report.py  (add --sample for made-up data)"""
import sys

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.formula import ArrayFormula

from backtest import (BENCHMARK, OUT, SECTORS, download_prices, run_backtest,
                      to_monthly)


def sample_monthly():
    """MADE-UP prices for previewing the layout. Not market data."""
    rng = np.random.default_rng(42)
    dates = pd.date_range("2015-01-31", "2025-12-31", freq="ME")
    market = rng.normal(0.007, 0.035, (len(dates), 1))
    rets = market + rng.normal(0, 0.025, (len(dates), 10))
    rets[:, -1] = market[:, 0]
    return pd.DataFrame(100 * np.cumprod(1 + rets, axis=0), index=dates,
                        columns=SECTORS + [BENCHMARK])


def style(ws):
    for row in ws.iter_rows():
        for c in row:
            c.font = Font(name="Arial", bold=c.row == 1, color=c.font.color)
    ws.freeze_panes = "B2"
    for col in "ABCDEFGHIJKL":
        ws.column_dimensions[col].width = 16
    ws.column_dimensions["A"].width = 26


def table(wb, name, df, fmt):
    ws = wb.create_sheet(name)
    ws.append(["Month"] + list(df.columns))
    for date, row in df.iterrows():
        ws.append([date.date()] + [float(v) for v in row])
        ws.cell(ws.max_row, 1).number_format = "mmm yyyy"
        for c in ws[ws.max_row][1:]:
            c.number_format = fmt
    style(ws)
    return ws


def build(monthly, path, label):
    results, weights = run_backtest(monthly)
    wb = Workbook()
    s = wb.active
    s.title = "Summary"
    table(wb, "Prices", monthly, "0.00")
    table(wb, "Allocations", weights, "0.0%")
    r = table(wb, "Returns", results[["strategy", "spy", "traded"]], "0.00%")
    n = len(results) + 1
    for i, h in enumerate(["Strategy $1", "SPY $1", "Strategy drawdown",
                           "SPY drawdown"], start=5):
        r.cell(1, i, h).font = Font(name="Arial", bold=True)
    for k in range(2, n + 1):
        p = k - 1
        r[f"E{k}"] = f"=1+B{k}" if k == 2 else f"=E{p}*(1+B{k})"
        r[f"F{k}"] = f"=1+C{k}" if k == 2 else f"=F{p}*(1+C{k})"
        r[f"G{k}"] = f"=E{k}/MAX(1,MAX(E$2:E{k}))-1"
        r[f"H{k}"] = f"=F{k}/MAX(1,MAX(F$2:F{k}))-1"
        for col, fmt in zip("EFGH", ["0.00", "0.00", "0.0%", "0.0%"]):
            r[f"{col}{k}"].number_format = fmt
            r[f"{col}{k}"].font = Font(name="Arial")

    s.append(["Measure", "Strategy", "SPY"])
    rows = [
        ("Total return", "={g}{n}-1"),
        ("Annualized return", "={g}{n}^(12/COUNT(Returns!B2:B{n}))-1"),
        ("Annualized volatility", "=STDEV(Returns!{x}2:{x}{n})*SQRT(12)"),
        ("Sharpe ratio",
         "=(AVERAGE(Returns!{x}2:{x}{n})*12-$B$8)/STDEV(Returns!{x}2:{x}{n})/SQRT(12)"),
        ("Max drawdown", "=MIN(Returns!{d}2:{d}{n})"),
    ]
    for name, f in rows:
        s.append([name] + [f.format(g=f"Returns!{g}", x=x, d=d, n=n)
                           for g, x, d in (("E", "B", "G"), ("F", "C", "H"))])
    s.append(["Annual one-way turnover", f"=AVERAGE(Returns!D2:D{n})*6", 0])
    s.append(["Risk-free rate (edit)", 0])
    s["A10"] = label
    s["A11"] = "Yellow cell is editable. 0% risk-free is a simplifying assumption."
    for row in (2, 3, 4, 6, 7, 8):
        for c in s[row][1:]:
            c.number_format = "0.0%"
    s["B5"].number_format = s["C5"].number_format = "0.00"
    s["B8"].fill = PatternFill("solid", fgColor="FFFF00")
    s["B8"].font = Font(color="0000FF")
    style(s)

    chart = LineChart()
    chart.title, chart.width, chart.height = "Growth of $1", 24, 11
    chart.add_data(Reference(r, min_col=5, max_col=6, min_row=1, max_row=n),
                   titles_from_data=True)
    chart.set_categories(Reference(r, min_col=1, min_row=2, max_row=n))
    chart.roundedCorners = False
    chart.title.overlay = chart.legend.overlay = False
    chart.x_axis.delete = chart.y_axis.delete = False
    chart.x_axis.number_format = "yyyy"
    chart.x_axis.tickLblSkip = chart.x_axis.tickMarkSkip = 12
    s.add_chart(chart, "A13")
    from model import evaluate
    ml, probs, _, _ = evaluate(monthly)
    m = table(wb, "ML Returns", ml, "0.00%")
    table(wb, "ML Probabilities", probs, "0.0%")
    c, end = wb.create_sheet("ML Comparison"), m.max_row
    c.append(["Measure", "ML", "Momentum", "SPY"])
    for name, f in [
            ("Annualized return",
             "=PRODUCT('ML Returns'!{x}$2:{x}${n}+1)^(12/{k})-1"),
            ("Annualized volatility", "=STDEV('ML Returns'!{x}2:{x}{n})*SQRT(12)")]:
        c.append([name])
        for col, x in zip("BCD", "BCD"):
            cell = f"{col}{c.max_row}"
            text = f.format(x=x, n=end, k=end - 1)
            if "PRODUCT" in text:
                c[cell] = ArrayFormula(cell, text)
            else:
                c[cell] = text
            c[cell].number_format = "0.0%"
    c.append([label])
    style(c)
    path.parent.mkdir(exist_ok=True)
    wb.save(path)


if __name__ == "__main__":
    if "--sample" in sys.argv:
        build(sample_monthly(), OUT / "sample_analysis.xlsx",
              "SAMPLE: made-up prices, not real results")
    else:
        build(to_monthly(download_prices()), OUT / "momentum_analysis.xlsx",
              "Source: Yahoo Finance adjusted closes")
    print("Workbook saved in", OUT)
