"""Check whether a model is going stale.

Rule, set before looking at any result. Retrain when two or more inputs have shifted strongly, or when
90 days of direction calls are right less than half the time.

usage: python -m monitor.drift
"""

import json

import numpy as np
import pandas as pd

from data.bars import ROOT, load
from features.build import features, label
from models.candidates import MODELS, before

SHIFT_LIMIT, INPUTS_LIMIT, ACCURACY_LIMIT, RECENT_DAYS = 0.25, 2, 0.50, 90
CLOCK = ["hour_sin", "hour_cos", "weekend"]  # the calendar cannot drift


def shift(old: pd.Series, new: pd.Series, bins: int = 10) -> float:
    """Population stability index. 0 means the same spread of values, above 0.25 is a strong shift."""
    edges = np.quantile(old, np.linspace(0, 1, bins + 1)[1:-1])
    a, b = (np.bincount(np.searchsorted(edges, v), minlength=bins) / len(v) for v in (old, new))
    a, b = np.clip(a, 1e-4, None), np.clip(b, 1e-4, None)
    return float(((b - a) * np.log(b / a)).sum())


def verdict(shifts: dict, accuracy: float) -> dict:
    moved = sorted(k for k, v in shifts.items() if v > SHIFT_LIMIT)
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
    shifts = {c: round(shift(x.loc[fit, c], x.loc[recent, c]), 3) for c in x if c not in CLOCK}
    accuracy = round(float(((model.predict_proba(x[recent])[:, 1] >= 0.5) == (y > 0)[recent]).mean()), 3)
    report = {"model": name, "trained_through": "2025", "recent_days": RECENT_DAYS, "shift": shifts}
    report |= verdict(shifts, accuracy)
    (ROOT / "reports/monitor.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))
