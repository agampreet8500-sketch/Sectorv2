"""SectorLab — a reproducible historical sector research dashboard."""
import altair as alt
import pandas as pd
import numpy as np
import streamlit as st

from backtest import SECTORS, download_prices, to_monthly
from model import evaluate
from report import sample_monthly
from analytics import (research_run, metrics, wealth, drawdowns,
                       annual_returns, sensitivity, workbook)

st.set_page_config(page_title="SectorLab | Sector Research", layout="wide",
                   page_icon="📈", initial_sidebar_state="expanded")
st.markdown("""<style>
.block-container {padding-top:2.2rem; padding-bottom:3rem; max-width:1420px}
[data-testid="stSidebar"] {border-right:1px solid #263448}
[data-testid="stMetric"] {background:#141E2D;border:1px solid #263448;
 border-radius:12px;padding:16px 18px;min-height:108px}
[data-testid="stMetricLabel"] {color:#A9B7CA}
[data-testid="stMetricValue"] {font-size:1.65rem;font-weight:650}
[data-testid="stHorizontalBlock"] {gap:1rem}
h1 {letter-spacing:-.045em;font-weight:730 !important}
h2,h3 {letter-spacing:-.025em}
[data-testid="stTabs"] button {font-size:.95rem}
.smallmuted {color:#9CAFC2;font-size:.85rem}
.hero {display:flex;justify-content:space-between;align-items:center;
 padding:8px 0 20px; gap:20px}
.hero h1 {font-size:2.45rem;margin:0;color:#F4F7FB}
.hero p {color:#A8B7C9;margin:5px 0 0;font-size:.94rem}
.status {white-space:nowrap;color:#78E2C7;font-size:.8rem;
 padding:7px 10px;border:1px solid #255649;border-radius:6px}
@media(max-width:600px){.hero{display:block}.hero h1{font-size:2rem}.status{display:inline-block;margin-top:10px}}
</style>""", unsafe_allow_html=True)

NAMES = dict(zip(SECTORS, ["Technology", "Financials", "Energy", "Health care",
                         "Industrials", "Consumer discretionary", "Consumer staples",
                         "Utilities", "Materials"]))
COLORS = {"Momentum":"#48D6B5", "SPY":"#849BBE", "ML":"#E8AE65",
          "Configured momentum":"#48D6B5", "Baseline momentum":"#849BBE"}
PERCENT = ["Total return", "Annualized return", "Annualized volatility",
           "Max drawdown (month-end)", "Positive months", "Worst month"]

@st.cache_data(ttl=3600, show_spinner=False)
def real_data():
    return to_monthly(download_prices())

@st.cache_data(show_spinner=False)
def ml_data(monthly, cost):
    return evaluate(monthly, cost)

def line(frame, format, height=330, yname="Value"):
    long = frame.rename_axis("Date").reset_index().melt("Date", var_name="Portfolio", value_name="Value")
    domain = list(frame.columns)
    palette = [COLORS.get(c, "#AAB7C8") for c in domain]
    chart = alt.Chart(long).mark_line(strokeWidth=2.3).encode(
        x=alt.X("Date:T", title=None, axis=alt.Axis(format="%Y", grid=False, tickCount=7)),
        y=alt.Y("Value:Q", title=yname, axis=alt.Axis(format=format, gridOpacity=.17),
                scale=alt.Scale(zero=False)),
        color=alt.Color("Portfolio:N", scale=alt.Scale(domain=domain, range=palette),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("Date:T",format="%b %Y"),"Portfolio:N",alt.Tooltip("Value:Q",format=format)]
    ).properties(height=height).interactive()
    return chart

def formatted(frame):
    out = frame.astype(object).copy()
    for i in out.index:
        out.loc[i] = ["—" if pd.isna(v) else f"{v:.2f}" if i == "Sharpe ratio" else f"{v:.2%}" for v in frame.loc[i]]
    return out

with st.sidebar:
    st.markdown("## SectorLab")
    st.caption("Historical strategy research")
    use_sample = st.toggle("Synthetic demo data", value=False, help="Demonstration only; never substitutes silently for real prices.")
    upload = st.file_uploader("Optional adjusted price CSV", type="csv", help="Date index; columns: the nine sector symbols and SPY.")
    if use_sample:
        monthly = sample_monthly()
        source = "SYNTHETIC DEMO"
    else:
        try:
            with st.spinner("Loading completed month-end data…"):
                if upload is not None:
                    monthly = to_monthly(pd.read_csv(upload, index_col=0, parse_dates=True))
                    source = "UPLOADED DATA"
                else:
                    monthly = real_data()
                    source = "HISTORICAL ADJUSTED PRICES"
            monthly = monthly[SECTORS+["SPY"]]
            if len(monthly)<15 or not np.isfinite(monthly.to_numpy()).all() or (monthly<=0).any().any():
                raise ValueError("Insufficient or invalid prices.")
        except Exception as exc:
            st.error("Historical data could not be loaded. Upload your daily_prices.csv or explicitly enable synthetic demo data.")
            st.caption(str(exc))
            st.stop()
    st.divider()
    st.markdown("### Strategy settings")
    lookback = st.select_slider("Momentum lookback (months)", options=[3,6,9,12], value=6)
    n = st.slider("Sectors held", 1, 9, 3)
    cost_bps = st.slider("Trading cost per dollar (bps)", 0, 50, 10, 5)
    cost = cost_bps / 10000
    principal = st.number_input("Initial portfolio ($)", min_value=100.0, max_value=100000000.0, value=10000.0, step=1000.0)
    available = monthly.index[lookback+1:]
    dates = list(available.strftime("%Y-%m"))
    selected = st.select_slider("Return period", options=dates, value=(dates[0], dates[-1]))
    start = pd.Timestamp(selected[0]) + pd.offsets.MonthEnd(0)
    end = pd.Timestamp(selected[1]) + pd.offsets.MonthEnd(0)
    rf = st.number_input("Annual risk-free assumption (%)", min_value=0.0, max_value=15.0, value=0.0, step=.25)/100
    st.caption("Monthly rebalancing • equal weight • no leverage")

if use_sample:
    st.warning("Synthetic demo prices. These results are not evidence of market performance.")
try:
    results, weights, scores = research_run(monthly, lookback, n, cost, start, end)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

returns = results[["strategy", "spy"]].rename(columns={"strategy":"Momentum","spy":"SPY"})
summary = pd.DataFrame({c: metrics(returns[c], rf) for c in returns})
a,b = summary["Momentum"],summary["SPY"]
period = f"{returns.index[0]:%b %Y} – {returns.index[-1]:%b %Y}"
difference = a["Annualized return"] - b["Annualized return"]
direction = "outperformed" if difference>0 else "underperformed" if difference<0 else "matched"
st.markdown(f"""<div class="hero"><div><h1>Sector rotation research</h1>
<p>{period} · {len(returns)} monthly observations · 9 sector ETFs</p></div>
<div class="status">{source}</div></div>""",unsafe_allow_html=True)
st.caption("Research question: does cross-sector momentum deliver better risk-adjusted returns than a passive S&P 500 benchmark? Historical simulations, not investment recommendations.")
tabs = st.tabs(["Overview", "Sector signals", "Risk & performance", "Model research", "Strategy lab", "Methodology & export"])
with tabs[0]:
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Annualized return",f"{a['Annualized return']:.2%}",f"{difference*100:+.2f} pp vs SPY")
    c2.metric("Ending portfolio",f"${wealth(returns,principal).Momentum.iloc[-1]:,.0f}",f"${wealth(returns,principal).SPY.iloc[-1]:,.0f} SPY",delta_color="off")
    c3.metric("Sharpe ratio",f"{a['Sharpe ratio']:.2f}",f"{a['Sharpe ratio']-b['Sharpe ratio']:+.2f} vs SPY")
    c4.metric("Max drawdown",f"{a['Max drawdown (month-end)']:.1%}",f"{(a['Max drawdown (month-end)']-b['Max drawdown (month-end)'])*100:+.1f} pp vs SPY")
    st.subheader("Growth of the portfolio")
    st.altair_chart(line(wealth(returns,principal),"$,.0f",380,"Portfolio value ($)"),width="stretch")
    st.info(f"Over this test, momentum {direction} SPY by {abs(difference)*100:.2f} percentage points of annualized return. Compare risk and costs before interpreting the difference.")
    l,r = st.columns([1,1])
    with l:
        st.subheader("Performance at a glance")
        st.dataframe(formatted(summary),width="stretch")
    with r:
        st.subheader(f"Latest signal · {weights.index[-1]:%b %Y}")
        latest = weights.iloc[-1]
        chosen = pd.DataFrame({"Sector":[NAMES[x] for x in latest[latest>0].index],
                               "ETF":latest[latest>0].index,
                               "Target weight":latest[latest>0].values})
        st.dataframe(chosen.style.format({"Target weight":"{:.1%}"}),hide_index=True,width="stretch")
        st.caption("Illustrative allocation determined at the selected period's final month-end; next-month return may not be available.")

with tabs[1]:
    date = st.selectbox("Signal month",list(scores.index[::-1]),format_func=lambda x:x.strftime("%B %Y"))
    rank = scores.loc[date].sort_values(ascending=False).rename("Momentum").reset_index()
    rank.columns=["ETF","Momentum"]
    rank["Sector"]=rank.ETF.map(NAMES)
    rank["Selected"]=rank.ETF.map(weights.loc[date].gt(0)).map({True:"Selected",False:"Not selected"})
    st.subheader(f"{lookback}-month momentum ranking")
    bars=alt.Chart(rank).mark_bar(cornerRadiusEnd=4).encode(
        y=alt.Y("Sector:N",sort="-x",title=None),
        x=alt.X("Momentum:Q",axis=alt.Axis(format=".0%"),title="Trailing return"),
        color=alt.Color("Selected:N",scale=alt.Scale(domain=["Selected","Not selected"],range=["#48D6B5","#42536A"]),legend=None),
        tooltip=["ETF","Sector",alt.Tooltip("Momentum:Q",format=".2%"),"Selected"]).properties(height=330)
    st.altair_chart(bars,width="stretch")
    st.subheader("Allocation history")
    al=weights.rename_axis("Date").reset_index().melt("Date",var_name="ETF",value_name="Weight")
    al["Sector"]=al.ETF.map(NAMES)
    heat=alt.Chart(al).mark_rect().encode(x=alt.X("Date:T",title=None,axis=alt.Axis(format="%Y",tickCount=8)),
        y=alt.Y("Sector:N",title=None),color=alt.Color("Weight:Q",scale=alt.Scale(range=["#192637","#48D6B5"]),legend=alt.Legend(format=".0%")),
        tooltip=[alt.Tooltip("Date:T",format="%b %Y"),"ETF",alt.Tooltip("Weight:Q",format=".1%")]).properties(height=270)
    st.altair_chart(heat,width="stretch")
    st.dataframe(weights.sort_index(ascending=False).style.format("{:.1%}"),width="stretch")

with tabs[2]:
    st.subheader("Drawdown from historical peak")
    st.altair_chart(line(drawdowns(returns),".0%",300,"Drawdown"),width="stretch")
    st.subheader("Calendar-year returns")
    ar=annual_returns(returns).rename_axis("Year").reset_index().melt("Year",var_name="Portfolio",value_name="Return")
    st.altair_chart(alt.Chart(ar).mark_bar().encode(x=alt.X("Year:O",title=None),
        xOffset="Portfolio:N", y=alt.Y("Return:Q",axis=alt.Axis(format=".0%")),
        color=alt.Color("Portfolio:N",scale=alt.Scale(domain=list(returns.columns),range=[COLORS["Momentum"],COLORS["SPY"]])),
        tooltip=["Year","Portfolio",alt.Tooltip("Return:Q",format=".2%")]).properties(height=300),width="stretch")
    st.caption("First and last calendar years may be partial years.")
    st.subheader("Rolling 12-month performance")
    rolling=(1+returns).rolling(12).apply(np.prod,raw=True)-1
    st.altair_chart(line(rolling.dropna(),".0%",280,"Trailing return"),width="stretch") if len(rolling.dropna()) else st.caption("Select at least 12 months.")
    st.subheader("Trading activity")
    t1,t2,t3=st.columns(3)
    t1.metric("Annualized one-way turnover",f"{results.traded.mean()*6:.1%}")
    t2.metric("Mean monthly trading cost",f"{results.cost.mean()*10000:.1f} bps")
    t3.metric("Positive months",f"{a['Positive months']:.1%}")
    st.caption("One-way turnover is half of the gross buy-plus-sell amount, annualized; includes the initial purchase.")

with tabs[3]:
    st.subheader("Does machine learning add value?")
    st.caption("A logistic regression is retrained month by month using prior known outcomes. Features: trailing 1- and 6-month return, 6-month volatility and relative momentum. The ML baseline retains the original 6-month/top-3 strategy settings.")
    if st.checkbox("Run walk-forward model",value=False):
        try:
            with st.spinner("Running historical out-of-sample predictions…"):
                ml_returns, probs, quality, _ = ml_data(monthly,cost)
            rr=ml_returns.loc[(ml_returns.index>=start)&(ml_returns.index<=end)]
            if rr.empty:
                st.warning("No overlapping model test results for the selected dates.")
            else:
                rr=rr.rename(columns={"Momentum":"Baseline momentum"})
                c1,c2,c3=st.columns(3)
                auc=quality.loc["ROC AUC (0.5 = coin flip)","Full test"]
                c1.metric("ROC AUC · full model test",f"{auc:.3f}")
                c2.metric("Model test months",str(len(ml_returns)))
                c3.metric("ML return · selected window",f"{metrics(rr.ML,rf)['Annualized return']:.2%}")
                st.altair_chart(line(wealth(rr,principal),"$,.0f",335,"Portfolio value ($)"),width="stretch")
                st.dataframe(formatted(pd.DataFrame({c:metrics(rr[c],rf) for c in rr})),width="stretch")
                st.caption("Displayed wealth re-bases the ongoing original test to the selected window. It does not simulate a fresh purchase on that date. The diagnostics below cover the full model test and last 36 months, not the date filter.")
                st.dataframe(quality.style.format("{:.3f}"),width="stretch")
                st.info("An AUC near 0.50 implies little evidence of predictive ranking ability. Higher past returns alone are not proof of model skill.")
        except (ValueError, IndexError) as exc:
            st.error(f"Model unavailable for these data: {exc}")
    else:
        st.info("Enable the model when ready. Its chronological training is cached to keep the dashboard responsive.")

with tabs[4]:
    st.subheader("Parameter sensitivity")
    st.caption("Compare different signal lookbacks and numbers of holdings on one common date window. These results are exploratory, not a recommendation or evidence of future performance.")
    if st.checkbox("Run parameter grid",value=False):
        common_start=max(start,monthly.index[13])
        if common_start>=end:
            st.warning("Choose a longer period.")
        else:
            grid=sensitivity(monthly,common_start,end,cost)
            if not grid.empty:
                chart=alt.Chart(grid).mark_rect(cornerRadius=3).encode(
                    x=alt.X("Sectors:O",title="Sectors held"),y=alt.Y("Lookback:O",title="Lookback (months)"),
                    color=alt.Color("Excess CAGR:Q",scale=alt.Scale(range=["#9D4049","#27384F","#167B76"],domainMid=0),legend=alt.Legend(format=".1%")),
                    tooltip=["Lookback","Sectors","Months",alt.Tooltip("CAGR:Q",format=".2%"),alt.Tooltip("Excess CAGR:Q",format=".2%")])
                labels=alt.Chart(grid).mark_text(color="white",fontWeight="bold").encode(x="Sectors:O",y="Lookback:O",text=alt.Text("Excess CAGR:Q",format="+.1%"))
                st.altair_chart((chart+labels).properties(height=280),width="stretch")
                st.dataframe(grid.style.format({"CAGR":"{:.2%}","SPY CAGR":"{:.2%}","Excess CAGR":"{:+.2%}"}),hide_index=True,width="stretch")
                st.caption(f"Common return start: {common_start:%b %Y}. Keep a separate untouched test before selecting parameters.")

with tabs[5]:
    st.subheader("Research methodology")
    st.markdown("""- **Universe:** nine original sector ETFs; SPY benchmark. Newer XLC/XLRE are excluded for historical comparability.
- **Data:** adjusted daily closes (Yahoo Finance via yfinance or your supplied CSV), reduced to completed month-ends; synthetic demo separately labeled.
- **Signal:** trailing sector return; deterministic rank and equal allocation; hold the following month.
- **Execution:** estimated cost on each dollar traded, including entry; target weights drift during the holding month. Assumes execution at the same close used for the signal, which is a limitation.
- **Metrics:** CAGR and volatility annualized from monthly data; Sharpe uses a user-selected risk-free assumption; drawdown at month-ends misses intra-month losses.
- **Limitations:** sector classifications change, only nine sectors, no taxes, simplified trading costs, revised/free data, no guarantee of future outperformance. Parameter experiments can overfit.
- **Machine learning:** expanding walk-forward logistic regression; features constructed from past periods, outcomes measured next month. Recent 36 months shown separately; do not tune on that segment.""")
    st.subheader("Download the research workbook")
    meta={"Data mode":source,"Return period":period,"Lookback":lookback,
          "Holdings":n,"Trading cost (bps)":cost_bps,"Risk-free (%)":rf*100,
          "Initial portfolio ($)":principal,"Method":"Monthly equal-weight momentum; historical simulation"}
    st.download_button("Download Excel results",workbook(results,weights,scores,summary,meta,principal),
        file_name="sectorlab_research.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("Download monthly returns CSV",results.to_csv().encode(),file_name="sectorlab_monthly_returns.csv",mime="text/csv")
st.caption("SectorLab · Independent educational finance research · No trades are executed.")
