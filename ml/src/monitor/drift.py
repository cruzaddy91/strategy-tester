"""Check whether a model is going stale.

Retrain when two or more inputs have shifted further than in any earlier quarter, or when 90 days of
direction calls are right less than half the time.

The first version used the textbook cutoff of 0.25 for every input. It fired in all 28 quarters from 2018
to 2024, because slow inputs such as a 50-day average always look different over 90 days. Each input is
now measured against its own history.

usage: python -m monitor.drift
"""

import json

import numpy as np
import pandas as pd

from data.bars import ROOT, load
from features.build import features, label
from models.candidates import MODELS, before

INPUTS_LIMIT, ACCURACY_LIMIT, RECENT_DAYS = 2, 0.50, 90
FIRST_QUARTER = "2016-01-01"  # leaves a year of data before the first comparison
CLOCK = ["hour_sin", "hour_cos", "weekend"]  # the calendar cannot drift


def shift(old: pd.Series, new: pd.Series, bins: int = 10) -> float:
    """Population stability index. 0 means the same spread of values, above 0.25 is a strong shift."""
    edges = np.quantile(old, np.linspace(0, 1, bins + 1)[1:-1])
    a, b = (np.bincount(np.searchsorted(edges, v), minlength=bins) / len(v) for v in (old, new))
    a, b = np.clip(a, 1e-4, None), np.clip(b, 1e-4, None)
    return float(((b - a) * np.log(b / a)).sum())


def past_shifts(x: pd.DataFrame, end: pd.Timestamp) -> pd.DataFrame:
    """Shift of every input in each full quarter before `end`, against all data before that quarter."""
    rows = {}
    for start in pd.date_range(pd.Timestamp(FIRST_QUARTER, tz="UTC"), end, freq="QS"):
        stop = start + pd.Timedelta(days=RECENT_DAYS)
        if stop <= end:
            old, new = x[x.index < start], x[(x.index >= start) & (x.index < stop)]
            rows[start] = {c: shift(old[c], new[c]) for c in x}
    return pd.DataFrame(rows).T


def quarters_flagged(past: pd.DataFrame, first: str) -> tuple[int, int]:
    """How often the input rule would have fired, each quarter judged only by the quarters before it."""
    limits = past.cummax().shift(1)
    fired = ((past > limits).sum(axis=1) >= INPUTS_LIMIT)[first:]
    return int(fired.sum()), len(fired)


def verdict(shifts: dict, limits: dict, accuracy: float) -> dict:
    moved = sorted(k for k, v in shifts.items() if v > limits[k])
    return {"shifted_inputs": moved, "accuracy": accuracy,
            "retrain": len(moved) >= INPUTS_LIMIT or accuracy < ACCURACY_LIMIT}


if __name__ == "__main__":
    final = json.loads((ROOT / "reports/final.json").read_text())
    # A moving average has nothing to retrain, so the logistic model stands in when it was the choice.
    name = final["choice"] if final["choice"] in MODELS else "logistic_regression"
    settings = final["results"][name]["settings_by_year"]["2026"]["settings"]
    bars = load()
    x, y = features(bars), label(bars)
    start = pd.Timestamp("2026-01-01", tz="UTC")
    usable = (x.notna().all(axis=1) & y.notna()).to_numpy()
    fit = usable & before(bars.index, start)
    recent = usable & (bars.index >= bars.index[-1] - pd.Timedelta(days=RECENT_DAYS))
    model = MODELS[name][0](*settings).fit(x[fit], (y > 0)[fit])
    inputs = x.drop(columns=CLOCK).dropna()
    past = past_shifts(inputs, start)
    shifts = {c: round(shift(x.loc[fit, c], x.loc[recent, c]), 3) for c in inputs}
    limits = past.max().round(3).to_dict()
    fired, quarters = quarters_flagged(past, "2018")
    accuracy = round(float(((model.predict_proba(x[recent])[:, 1] >= 0.5) == (y > 0)[recent]).mean()), 3)
    report = {"model": name, "trained_through": "2025", "recent_days": RECENT_DAYS, "shift": shifts}
    report |= {"limit": limits, "past_quarters": quarters, "past_quarters_flagged": fired}
    report |= verdict(shifts, limits, accuracy)
    (ROOT / "reports/monitor.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))
