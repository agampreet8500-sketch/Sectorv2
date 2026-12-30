"""Writes output/FINDINGS.md from your own run. python findings.py [--sample]"""
import sys

from backtest import OUT, download_prices, to_monthly
from model import evaluate
from report import sample_monthly


def md(df):
    lines = ["| Measure | " + " | ".join(df.columns) + " |",
             "|---" * (len(df.columns) + 1) + "|"]
    for name, row in df.iterrows():
        fmt = "{:.3f}" if "AUC" in name else "{:.1%}"
        lines.append(f"| {name} | " + " | ".join(fmt.format(v) for v in row) + " |")
    return "\n".join(lines)


def main():
    sample = "--sample" in sys.argv
    monthly = sample_monthly() if sample else to_monthly(download_prices())
    returns, _, scores, tables = evaluate(monthly)
    text = ["# Findings"]
    if sample:
        text.append("**SAMPLE DATA. Made-up prices, not results.**")
    text.append(f"Test period: {returns.index[0]:%b %Y} to {returns.index[-1]:%b %Y}")
    for name, table in tables.items():
        text += [f"## {name}", md(table)]
    text += ["## Model quality", md(scores)]
    full = tables["Full test"]
    ann = full.loc["Annualized return"]
    verdict = lambda a, b: "beat" if a > b else "did not beat"
    text += ["## Conclusion",
             f"Momentum {verdict(ann['Momentum'], ann['SPY'])} SPY and the ML "
             f"strategy {verdict(ann['ML'], ann['SPY'])} SPY on annualized return. "
             "Compare volatility and drawdown before calling either one better."]
    if not sample:
        years = len(returns) / 12
        text += ["## Resume bullets (check against the tables above)",
                 f"- Built a Python backtester for 9 sector ETFs over {years:.0f} years "
                 "with transaction costs and look-ahead bias tests",
                 f"- Compared 6-month momentum ({ann['Momentum']:.1%} annualized) with "
                 f"SPY ({ann['SPY']:.1%}), measuring volatility, drawdown and turnover",
                 "- Tested logistic regression with walk-forward validation "
                 f"(AUC {scores.loc['ROC AUC (0.5 = coin flip)', 'Full test']:.2f}, "
                 f"{ann['ML']:.1%} annualized)"]
    OUT.mkdir(exist_ok=True)
    path = OUT / ("FINDINGS_sample.md" if sample else "FINDINGS.md")
    path.write_text("\n\n".join(text) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    main()
