import numpy as np
import pandas as pd
import pytest

from data.bars import to_hourly
from features.build import HORIZON, features, label
from models import candidates
from models.account import ENGINE, engine, quick


@pytest.fixture(scope="module")
def bars():
    """Four made-up years of hourly prices."""
    rng = np.random.default_rng(7)
    index = pd.date_range("2015-01-01", "2019-01-01", freq="h", tz="UTC", inclusive="left")
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.005, len(index))))
    open_ = np.concatenate([[100], close[:-1]]) * np.exp(rng.normal(0, 0.0005, len(index)))
    high, low = np.maximum(open_, close) * 1.001, np.minimum(open_, close) * 0.999
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": rng.uniform(1, 9, len(index))}, index
    )


def test_hours_are_built_from_their_own_minutes():
    minutes = pd.DataFrame({"timestamp": np.arange(120) * 60, "open": np.arange(120.0) + 1})
    minutes["close"], minutes["volume"] = minutes["open"] + 0.5, 2.0
    minutes["high"], minutes["low"] = minutes["open"] + 1, minutes["open"] - 1
    hours = to_hourly(minutes)
    assert hours.loc[3600].to_dict() == {"open": 61, "high": 121, "low": 60, "close": 120.5, "volume": 120}
    with pytest.raises(ValueError, match="missing minutes"):
        to_hourly(minutes.drop(index=5))


def test_features_ignore_the_future(bars):
    cut = 9000
    changed = bars.copy()
    changed.iloc[cut + 1:] *= 3
    pd.testing.assert_frame_equal(features(bars).iloc[: cut + 1], features(changed).iloc[: cut + 1])
    assert not features(bars).iloc[cut + 2].equals(features(changed).iloc[cut + 2])


def test_label_is_the_return_after_the_next_open(bars):
    want = np.log(bars["open"].iloc[101 + HORIZON] / bars["open"].iloc[101])
    assert label(bars).iloc[100] == pytest.approx(want)


def test_training_answers_are_known_before_the_test_starts(bars):
    start = pd.Timestamp("2018-01-01", tz="UTC")
    last = bars.index[candidates.before(bars.index, start)][-1]
    assert last + pd.Timedelta(hours=1 + HORIZON) < start


@pytest.mark.parametrize("name", candidates.NAMES)
def test_positions_ignore_prices_after_the_test_period_starts(bars, name):
    """Positions on the first test day must not change when everything after that day does."""
    start, end = pd.Timestamp("2018-01-01", tz="UTC"), pd.Timestamp("2018-03-01", tz="UTC")
    changed = bars.copy()
    changed.loc[start + pd.Timedelta(days=1):] *= np.linspace(1.5, 3, (bars.index >= start).sum() - 24)[:, None]
    got = [candidates.targets(name, b, features(b), label(b), start, end) for b in (bars, changed)]
    assert got[0][0] == got[1][0]
    np.testing.assert_array_equal(got[0][1][:24], got[1][1][:24])


def test_band_keeps_the_position_in_between():
    chance = np.array([0.50, 0.56, 0.52, 0.48, 0.52])
    np.testing.assert_array_equal(candidates.hold_between(chance, 0.55, 0.49), [0, 1, 1, 0, 0])


@pytest.mark.skipif(not ENGINE.exists(), reason="build the engine first")
@pytest.mark.parametrize("seed", range(4))
def test_engine_and_python_agree(bars, seed):
    part = bars.iloc[:3000]
    goals = np.repeat(np.random.default_rng(seed).choice([-1, 0, 0.5, 1], 300), 10)
    a, b = engine(part, goals), quick(part, goals)
    np.testing.assert_allclose(a.pop("equity"), b.pop("equity"), rtol=1e-9)
    assert a["fills"] == b["fills"]
    assert a["sharpe"] == pytest.approx(b["sharpe"], rel=1e-8)
    assert a["max_drawdown"] == pytest.approx(b["max_drawdown"], rel=1e-8)
