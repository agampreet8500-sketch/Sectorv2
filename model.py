"""Phase 3: logistic regression with walk-forward testing."""
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from backtest import (BENCHMARK, COST_RATE, SECTORS, TOP_N, pick_weights,
                      run_backtest, summarize)

FEATURES = ["mom_1", "mom_6", "vol_6", "rel_6"]
MIN_TRAIN = 60   # months of history before the first prediction
HOLDOUT = 36     # final months, reported separately


def make_dataset(monthly):
    """One row per (month, sector). 'beat' is what happens the NEXT month."""
    ret = monthly.pct_change()
    mom6 = monthly.pct_change(6)
    parts = {
        "mom_1": ret,
        "mom_6": mom6,
        "vol_6": ret.rolling(6).std(),
        "rel_6": mom6.sub(mom6[BENCHMARK], axis=0),
    }
    x = pd.DataFrame({k: v[SECTORS].stack(future_stack=True)
                      for k, v in parts.items()}).dropna()
    nxt = ret.shift(-1)
    beat = nxt[SECTORS].gt(nxt[BENCHMARK], axis=0).astype(float)
    beat = beat.where(nxt[SECTORS].notna())   # last month: outcome unknown
    x["beat"] = beat.stack(future_stack=True).reindex(x.index)
    return x


def walk_forward(monthly):
    """Each month, train only on outcomes already known, then predict."""
    data = make_dataset(monthly)
    dates = data.index.get_level_values(0)
    months = dates.unique()
    if len(months) <= MIN_TRAIN:
        raise ValueError("Not enough history to train the model.")
    probs = {}
    for t in months[MIN_TRAIN:]:
        train = data[dates < t]
        test = data.loc[t]
        model = make_pipeline(StandardScaler(), LogisticRegression())
        model.fit(train[FEATURES], train["beat"].astype(int))
        probs[t] = pd.Series(model.predict_proba(test[FEATURES])[:, 1],
                             index=test.index)
    return pd.DataFrame(probs).T[SECTORS], data


def evaluate(monthly, cost_rate=COST_RATE):
    probs, data = walk_forward(monthly)
    ranks = probs.rank(axis=1, ascending=False, method="first")
    ml_w = (ranks <= TOP_N).astype(float) / TOP_N
    mom_w = pick_weights(monthly).loc[probs.index]
    # All three start on the same date and pay the same cost rate
    ml, _ = run_backtest(monthly, cost_rate, ml_w)
    mom, _ = run_backtest(monthly, cost_rate, mom_w)
    returns = pd.DataFrame({"ML": ml["strategy"], "Momentum": mom["strategy"],
                            "SPY": ml["spy"]})

    scored = probs.stack().to_frame("p")
    scored["beat"] = data["beat"].reindex(scored.index).to_numpy()
    scored = scored.dropna()
    cut = returns.index[-HOLDOUT:][0]
    signal = scored.index.get_level_values(0)
    late = signal >= probs.index[-HOLDOUT - 1]
    scores, tables = {}, {}
    for name, mask, rmask in [
            ("Full test", slice(None), slice(None)),
            (f"Last {HOLDOUT} months", late, returns.index >= cut)]:
        d = scored.loc[mask]
        scores[name] = {
            "Accuracy": accuracy_score(d["beat"], d["p"] > 0.5),
            "Always-guess-majority accuracy":
                max(d["beat"].mean(), 1 - d["beat"].mean()),
            "ROC AUC (0.5 = coin flip)": roc_auc_score(d["beat"], d["p"]),
        }
        tables[name] = pd.DataFrame(
            {c: summarize(returns.loc[rmask, c]) for c in returns})
    return returns, probs, pd.DataFrame(scores), tables
