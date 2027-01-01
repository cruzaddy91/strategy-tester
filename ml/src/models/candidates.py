"""The strategies being compared. Each one is tuned on the last year of its own training window."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from features.build import HORIZON
from models.account import quick

EMBARGO = HORIZON + 1  # a label reaches this many hours ahead, so training stops this far short
BANDS = [(0.50, 0.50), (0.52, 0.49), (0.54, 0.49), (0.56, 0.50)]  # buy above the first, sell below the second


def logistic(alpha):
    return make_pipeline(StandardScaler(), LogisticRegression(alpha=alpha, max_iter=500))


def boosting(leaves, rate):
    return HistGradientBoostingClassifier(
        max_leaf_nodes=leaves, learning_rate=rate, max_iter=150, min_samples_leaf=500,
        l2_regularization=1.0, early_stopping=False, random_state=0,
    )


MODELS = {
    "logistic_regression": (logistic, [(1000.0,), (10.0,)]),
    "gradient_boosting": (boosting, [(4, 0.02), (4, 0.05), (15, 0.02), (15, 0.05)]),
}
AVERAGES = [24 * d for d in (10, 20, 50)]
NAMES = ["buy_and_hold", "moving_average", *MODELS]


def hold_between(probability: np.ndarray, buy: float, sell: float) -> np.ndarray:
    """Long after the probability reaches `buy`, out after it drops below `sell`, unchanged in between."""
    state = np.where(probability >= buy, 1.0, np.where(probability < sell, 0.0, np.nan))
    return pd.Series(state).ffill().fillna(0.0).to_numpy()


def before(index: pd.DatetimeIndex, cut: pd.Timestamp) -> np.ndarray:
    """Rows whose answer was already known at `cut`."""
    return index < cut - pd.Timedelta(hours=EMBARGO)


def targets(name, bars, x, y, start, end):
    """Tune and fit with data before `start`, then return the chosen settings and positions for start to end."""
    test = (bars.index >= start) & (bars.index < end)
    if name == "buy_and_hold":
        return {}, np.ones(test.sum())

    inner_start = start - pd.DateOffset(years=1)
    # Tuning scores stop at `start`, so no price from the test period is ever used.
    inner = (bars.index >= inner_start) & (bars.index < start)
    if name == "moving_average":
        rules = {n: (bars["close"] > bars["close"].rolling(n).mean()).to_numpy(float) for n in AVERAGES}
        best = max(AVERAGES, key=lambda n: quick(bars[inner], rules[n][inner])["sharpe"])
        return {"average_hours": best}, rules[best][test]

    make, grid = MODELS[name]
    usable = (x.notna().all(axis=1) & y.notna()).to_numpy()
    up = (y > 0).to_numpy()
    fit_rows = usable & before(bars.index, inner_start)
    options = []
    for settings in grid:
        model = make(*settings).fit(x[fit_rows], up[fit_rows])
        chance = model.predict_proba(x[inner])[:, 1]
        for band in BANDS:
            score = quick(bars[inner], hold_between(chance, *band))["sharpe"]
            options.append((score, settings, band))
    _, settings, band = max(options, key=lambda o: o[0])
    final_rows = usable & before(bars.index, start)
    model = make(*settings).fit(x[final_rows], up[final_rows])
    chance = model.predict_proba(x[test])[:, 1]
    return {"settings": list(settings), "buy_sell": list(band)}, hold_between(chance, *band)


def walk(name, bars, x, y, years):
    """Move forward one year at a time, refitting each time. Returns the bars, positions and settings used."""
    chosen, parts = {}, []
    for year in years:
        start, end = (pd.Timestamp(f"{v}-01-01", tz="UTC") for v in (year, year + 1))
        chosen[str(year)], part = targets(name, bars, x, y, start, end)
        parts.append(part)
    span = (bars.index.year >= years[0]) & (bars.index.year <= years[-1])
    return bars[span], np.concatenate(parts), chosen


