"""Two ways to replay a strategy. The C++ engine gives every reported number.

`quick` is the same accounting in Python. It is used for tuning and to cross-check the engine.
"""

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
ENGINE = ROOT / "build/strategy_tester"
FEE_BPS, SLIPPAGE_BPS = 10.0, 5.0
HOURS_PER_YEAR = 8760


def quick(bars: pd.DataFrame, targets: np.ndarray, bps: float = FEE_BPS + SLIPPAGE_BPS) -> dict:
    rate, cash, units, held, fills = bps / 10_000, 1.0, 0.0, 0.0, 0
    opens, closes, goals = bars["open"].tolist(), bars["close"].tolist(), np.asarray(targets).tolist()
    equity = np.empty(len(opens))
    last = len(opens) - 1
    for i, (o, c) in enumerate(zip(opens, closes)):
        todo = []
        if i and goals[i - 1] != held:
            todo.append((goals[i - 1], o))
        if i == last and (todo[-1][0] if todo else held) != 0:
            todo.append((0.0, c))
        for goal, price in todo:
            before = cash + units * price
            after = before - abs(goal * before - units * price) * rate
            units = goal * after / price
            cash, held, fills = after - units * price, goal, fills + 1
        equity[i] = cash + units * c
    steps = np.diff(equity, prepend=1.0) / np.concatenate([[1.0], equity[:-1]])
    spread = steps.std(ddof=1)
    peak = np.maximum.accumulate(np.maximum(equity, 1.0))
    return {
        "total_return": equity[-1] - 1,
        "max_drawdown": float((1 - equity / peak).max()),
        "sharpe": float(steps.mean() / spread * np.sqrt(HOURS_PER_YEAR)) if spread > 0 else 0.0,
        "fills": fills,
        "equity": equity,
    }


def engine(bars: pd.DataFrame, targets: np.ndarray, fee=FEE_BPS, slippage=SLIPPAGE_BPS) -> dict:
    time = (bars.index - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(seconds=1)
    with tempfile.TemporaryDirectory() as folder:
        prices, goals, curve = (Path(folder) / n for n in ("prices.csv", "targets.csv", "equity.csv"))
        bars[["open", "high", "low", "close"]].set_axis(time).to_csv(prices, index_label="time")
        pd.Series(np.asarray(targets, float), index=time, name="target").to_csv(goals, index_label="time")
        run = subprocess.run(
            [ENGINE, "--prices", prices, "--targets", goals, "--equity", curve, "--fee-bps", str(fee),
             "--slippage-bps", str(slippage), "--bars-per-year", str(HOURS_PER_YEAR)],
            capture_output=True, text=True, check=False,
        )
        if run.returncode:
            raise RuntimeError(run.stderr.strip())
        return json.loads(run.stdout) | {"equity": pd.read_csv(curve)["equity"].to_numpy()}
