"""Checks on made-up prices, where the right answers are known. Run: pytest"""
import numpy as np
import pandas as pd
import pytest

from backtest import (BENCHMARK, SECTORS, pick_weights, run_backtest,
                      summarize, to_monthly)


def fake_prices(months=12):
    """Each sector grows at a fixed rate: XLK 0%, XLF 1%, ... XLB 8%."""
    dates = pd.date_range("2000-01-31", periods=months, freq="ME")
    rates = {t: i / 100 for i, t in enumerate(SECTORS)} | {BENCHMARK: 0.02}
    return pd.DataFrame({t: 100 * (1 + r) ** np.arange(months)
                         for t, r in rates.items()}, index=dates)


def test_picks_three_strongest():
    w = pick_weights(fake_prices()).iloc[0]
    assert set(w[w > 0].index) == {"XLP", "XLU", "XLB"}
    assert w.sum() == pytest.approx(1)


def test_returns_and_costs_by_hand():
    res, _ = run_backtest(fake_prices(), cost_rate=0.001)
    # Average of 6%, 7%, 8% is 7%. First month buys 100%, so cost is 0.1%
    assert res["strategy"].iloc[0] == pytest.approx(0.999 * 1.07 - 1)
    # Second month only rebalances the drift
    drifted = np.array([1.06, 1.07, 1.08]) / 3 / 1.07
    traded = np.abs(1 / 3 - drifted).sum()
    assert res["strategy"].iloc[1] == pytest.approx((1 - traded * 0.001) * 1.07 - 1)


def test_no_look_ahead():
    rng = np.random.default_rng(1)
    base = fake_prices(36) * rng.uniform(0.8, 1.2, (36, 10))
    changed = base.copy()
    changed.iloc[25:] *= rng.uniform(0.5, 1.5, (11, 10))
    cut = base.index[24]
    pd.testing.assert_frame_equal(run_backtest(base)[0].loc[:cut],
                                  run_backtest(changed)[0].loc[:cut])
    pd.testing.assert_frame_equal(pick_weights(base).loc[:cut],
                                  pick_weights(changed).loc[:cut])


def test_partial_month_dropped():
    days = pd.bdate_range("2024-01-01", "2024-03-15")
    daily = pd.DataFrame(100.0, index=days, columns=SECTORS + [BENCHMARK])
    assert to_monthly(daily, today="2024-03-16").index[-1] == pd.Timestamp("2024-02-29")


def test_drawdown_and_total_return():
    s = summarize(pd.Series([-0.5, 1.0]))
    assert s["Max drawdown (month-end)"] == pytest.approx(-0.5)
    assert s["Total return"] == pytest.approx(0)


def test_model_has_no_look_ahead():
    from model import walk_forward
    rng = np.random.default_rng(3)
    base = fake_prices(90) * rng.uniform(0.8, 1.2, (90, 10))
    changed = base.copy()
    changed.iloc[80:] *= rng.uniform(0.5, 1.5, (10, 10))
    cut = base.index[79]
    pd.testing.assert_frame_equal(walk_forward(base)[0].loc[:cut],
                                  walk_forward(changed)[0].loc[:cut])
