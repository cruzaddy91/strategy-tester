import numpy as np
import pandas as pd

from monitor.drift import shift, verdict


def test_shift_is_small_for_the_same_values_and_large_for_moved_ones():
    rng = np.random.default_rng(1)
    old, same, moved = (pd.Series(rng.normal(m, 1, 20_000)) for m in (0, 0, 1))
    assert shift(old, same) < 0.01
    assert shift(old, moved) > 0.25


def test_retrain_rule():
    assert not verdict({"a": 0.3, "b": 0.1}, 0.52)["retrain"]
    assert verdict({"a": 0.3, "b": 0.3}, 0.52)["retrain"]
    assert verdict({"a": 0.0, "b": 0.0}, 0.49)["retrain"]
