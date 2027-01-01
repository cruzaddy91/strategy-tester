"""Model inputs and the answer to predict. Every input uses only bars that have already closed."""

import numpy as np
import pandas as pd

HORIZON = 24  # hours held when scoring a prediction
WARMUP = 24 * 50  # hours before the longest average is full


def features(bars: pd.DataFrame) -> pd.DataFrame:
    close = np.log(bars["close"])
    hourly = close.diff()
    # A flat stretch has no volatility. Leave it blank so the row is skipped.
    vol_day = hourly.rolling(24).std().replace(0, np.nan)
    vol_week = hourly.rolling(168).std().replace(0, np.nan)
    out = pd.DataFrame(index=bars.index)
    for hours in (1, 4, 12, 24, 72, 168):
        # Divide by recent volatility so a move means the same thing in calm and wild years.
        out[f"return_{hours}h"] = (close - close.shift(hours)) / (vol_week * np.sqrt(hours))
    for days in (10, 50):
        average = close.rolling(24 * days).mean()
        out[f"above_{days}d_average"] = (close - average) / (vol_week * np.sqrt(24 * days))
    out["volatility_change"] = np.log(vol_day / vol_week)
    out["volatility"] = np.log(vol_week)
    volume = bars["volume"].rolling(24).mean() / bars["volume"].rolling(168).mean()
    out["volume_change"] = np.log(volume.clip(lower=1e-3))
    hour = bars.index.hour
    out["hour_sin"], out["hour_cos"] = np.sin(2 * np.pi * hour / 24), np.cos(2 * np.pi * hour / 24)
    out["weekend"] = (bars.index.dayofweek >= 5).astype(float)
    return out.replace([np.inf, -np.inf], np.nan)


def label(bars: pd.DataFrame) -> pd.Series:
    """Return from the next open to the open HORIZON hours later. That is what a real fill would earn."""
    start = bars["open"].shift(-1)
    return np.log(bars["open"].shift(-1 - HORIZON) / start)
