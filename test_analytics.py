import io
import pandas as pd
import pytest
from openpyxl import load_workbook
from test_backtest import fake_prices
from backtest import run_backtest
from analytics import research_run, metrics, wealth, sensitivity, workbook


def test_default_matches_original():
    p=fake_prices(40)
    orig,w=run_backtest(p)
    r,ww,_=research_run(p)
    pd.testing.assert_frame_equal(r,orig)
    pd.testing.assert_frame_equal(ww,w)


def test_period_and_initial_cost():
    p=fake_prices(60)
    start,end=p.index[25],p.index[48]
    r,w,_=research_run(p,9,2,.001,start,end)
    assert r.index[0]==start and r.index[-1]==end
    assert r.iloc[0].traded==pytest.approx(1)
    assert r.iloc[0].strategy==pytest.approx(.999*1.075-1)
    assert (w.gt(0).sum(axis=1)==2).all()


def test_wealth_starts_at_principal():
    r,_,_=research_run(fake_prices(60))
    result=wealth(r[["strategy","spy"]],10000)
    assert result.iloc[0].tolist()==[10000,10000]
    assert result.strategy.iloc[-1]==pytest.approx(10000*(1+metrics(r.strategy)["Total return"]))


def test_grid_common_period():
    p=fake_prices(60)
    grid=sensitivity(p,p.index[20],p.index[-1],.001)
    assert len(grid)==16
    assert grid.Months.nunique()==1


def test_workbook():
    r,w,s=research_run(fake_prices(60))
    summary=pd.DataFrame({"Momentum":metrics(r.strategy),"SPY":metrics(r.spy)})
    payload=workbook(r,w,s,summary,{"Trading cost (bps)":10},10000)
    book=load_workbook(io.BytesIO(payload))
    assert "Summary" in book.sheetnames and "Allocations" in book.sheetnames
    assert book["Assumptions"]["B2"].value==10
