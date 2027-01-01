import numpy as np
import pandas as pd

from monitor.drift import past_shifts, quarters_flagged, shift, verdict


def test_shift_is_small_for_the_same_values_and_large_for_moved_ones():
    rng = np.random.default_rng(1)
    old, same, moved = (pd.Series(rng.normal(m, 1, 20_000)) for m in (0, 0, 1))
    assert shift(old, same) < 0.01
    assert shift(old, moved) > 0.25


def test_retrain_rule():
    limits = {"a": 0.25, "b": 2.0}
    assert not verdict({"a": 0.3, "b": 1.0}, limits, 0.52)["retrain"]  # b is a slow input, 1.0 is normal
    assert verdict({"a": 0.3, "b": 2.1}, limits, 0.52)["retrain"]
    assert verdict({"a": 0.0, "b": 0.0}, limits, 0.49)["retrain"]


def test_a_quarter_is_judged_only_by_earlier_ones():
    quarters = pd.date_range("2018-01-01", periods=4, freq="QS", tz="UTC")
    past = pd.DataFrame({"a": [1, 2, 1, 1], "b": [1, 2, 1, 9]}, index=quarters)
    assert quarters_flagged(past, "2018") == (1, 4)


def test_past_shifts_stop_before_the_end():
    index = pd.date_range("2015-01-01", "2017-01-01", freq="h", tz="UTC", inclusive="left")
    x = pd.DataFrame({"a": np.random.default_rng(2).normal(size=len(index))}, index)
    past = past_shifts(x, pd.Timestamp("2016-07-01", tz="UTC"))
    assert [str(t.date()) for t in past.index] == ["2016-01-01", "2016-04-01"]
