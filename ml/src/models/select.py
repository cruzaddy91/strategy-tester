"""Choose a strategy on 2019 to 2024, lock the choice, then score 2025 and 2026 once.

usage: python -m models.select choose
       python -m models.select final
"""

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from data.bars import ROOT, load
from features.build import features, label
from models.account import FEE_BPS, SLIPPAGE_BPS, engine, quick
from models.candidates import NAMES, walk

CHOOSE_YEARS, FINAL_YEARS = list(range(2019, 2025)), [2025, 2026]
CHOICE, FINAL = ROOT / "reports/choice.json", ROOT / "reports/final.json"


def score_one(name, years):
    bars = load()
    bars = bars[bars.index.year <= years[-1]]  # while choosing, the held-back years are not even kept
    span, goals, chosen = walk(name, bars, features(bars), label(bars), years)
    result, check = engine(span, goals), quick(span, goals)
    for key in ("total_return", "max_drawdown", "sharpe", "fills"):
        if not np.isclose(result[key], check[key], rtol=1e-8, atol=1e-8):
            raise RuntimeError(f"{name} {key}, C++ says {result[key]} and Python says {check[key]}")
    daily = result.pop("equity")[23::24]
    return result | {
        "return_without_costs": engine(span, goals, 0, 0)["total_return"],
        "return_at_double_costs": engine(span, goals, 2 * FEE_BPS, 2 * SLIPPAGE_BPS)["total_return"],
        "settings_by_year": chosen,
        "weekly_equity": [round(float(v), 4) for v in daily[6::7]],
    }


def score(years):
    with ProcessPoolExecutor(3) as pool:
        rows = dict(zip(NAMES, pool.map(score_one, NAMES, [years] * len(NAMES))))
    for name, r in rows.items():
        print(f"{name:20} return {r['total_return']:+9.1%}  worst drop {r['max_drawdown']:6.1%}"
              f"  sharpe {r['sharpe']:5.2f}  fills {r['fills']:5}  in market {r['exposure']:.0%}"
              f"  free {r['return_without_costs']:+9.1%}  double {r['return_at_double_costs']:+9.1%}")
    return rows


def main(step):
    if step == "choose":
        if FINAL.exists():
            sys.exit("The final score already exists, so the choice can no longer change.")
        rows = score(CHOOSE_YEARS)
        active = [n for n in NAMES if n != "buy_and_hold"]
        pick = max(active, key=lambda n: rows[n]["sharpe"])
        rule = "Highest yearly Sharpe after costs on 2019 to 2024, buy and hold excluded as the yardstick"
        CHOICE.write_text(json.dumps({"rule": rule, "choice": pick, "results": rows}, indent=1) + "\n")
        print("choice", pick)
    elif step == "final":
        if FINAL.exists():
            sys.exit("Already scored. The held-back years are scored once.")
        pick = json.loads(CHOICE.read_text())["choice"]
        print("locked choice", pick)
        rows = score(FINAL_YEARS)
        FINAL.write_text(json.dumps({"choice": pick, "results": rows}, indent=1) + "\n")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
