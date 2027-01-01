"""Turn one-minute prices into hourly bars.

usage: python -m data.bars
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW = [ROOT / "data/raw/hist.csv.gz", ROOT / "data/raw/latest.csv"]
HOURLY = ROOT / "data/processed/hourly.csv"
START, END = pd.Timestamp("2015-01-01", tz="UTC"), pd.Timestamp("2027-01-01", tz="UTC")


def to_hourly(minutes: pd.DataFrame) -> pd.DataFrame:
    """Combine minutes into hours. An hour with a missing minute stops the run."""
    if not minutes["timestamp"].is_monotonic_increasing or minutes["timestamp"].duplicated().any():
        raise ValueError("minutes must be in order with no repeats")
    hour = minutes["timestamp"] // 3600 * 3600
    bars = minutes.groupby(hour).agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"),
        volume=("volume", "sum"), minutes=("close", "size"),
    )
    bars.index.name = "time"
    short = bars.index[bars["minutes"] != 60]
    if len(short):
        raise ValueError(f"{len(short)} hours are missing minutes, first is {short[0]}")
    if (bars.index.to_series().diff().dropna() != 3600).any():
        raise ValueError("there is a gap between hours")
    return bars.drop(columns="minutes")


def load() -> pd.DataFrame:
    bars = pd.read_csv(HOURLY, index_col="time")
    bars.index = pd.to_datetime(bars.index, unit="s", utc=True)
    return bars


if __name__ == "__main__":
    minutes = pd.concat([pd.read_csv(p) for p in RAW], ignore_index=True)
    inside = minutes["timestamp"].between(START.timestamp(), END.timestamp(), inclusive="left")
    bars = to_hourly(minutes[inside])
    HOURLY.parent.mkdir(parents=True, exist_ok=True)
    bars.to_csv(HOURLY)
    quiet = (bars["volume"] == 0).mean()
    print(f"{len(bars)} hourly bars, {quiet:.2%} with no trades, saved to {HOURLY.relative_to(ROOT)}")
