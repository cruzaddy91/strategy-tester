# Strategy tester

Replays a trading rule on past prices and charges what trading really costs. A C++ engine does the accounting. Python picks, tunes and watches the models.

**Research software, not investment advice.**

---

## Contents

| Section | Purpose |
| :-- | :-- |
| [Overview](#overview) | What it found |
| [Workflow](#workflow) | Build it and run it |
| [Architecture](#architecture) | How the pieces fit |
| [Limits](#limits) | What the results do not show |
| [References](#references) | Method, reports, data |

---

## Overview

| Field | Value |
| :-- | :-- |
| **Audience** | Traders and engineers who want to check a rule before using it |
| **Goal** | Find out whether an idea survives costs and dates it has never seen |
| **Owner** | Addy Cruz |
| **Status** | First version, January 2027. Built with AI coding tools, and my first C++ engine |

Four strategies traded Bitcoin on hourly prices at 0.15 percent per trade. I chose between them on 2019 to 2024, committed that choice, and only then scored 2025 and 2026, once.

| Strategy | $1 in 2019 to 2024, no costs | After costs | $1 in 2025 to 2026, after costs |
| :-- | --: | --: | --: |
| Buy and hold (the yardstick) | 25.29 | 25.21 | 0.52 |
| **Moving average rule (locked choice)** | 38.87 | 14.70 | **0.57** |
| Logistic regression | 32.80 | 14.02 | 0.51 |
| Gradient boosting | 45.79 | 5.61 | 0.79 |

- **Costs decide it.** Gradient boosting looked best with free trading and came last once trades cost money.
- **The locked choice lost money.** It fell 43 percent while Bitcoin fell 48 percent. I would not trade it.
- **Gradient boosting lost less in 2025 and 2026.** Switching to it now would be choosing with hindsight, so the choice stands.

---

## Workflow

Needs CMake, a C++20 compiler and [uv](https://docs.astral.sh/uv/).

```bash
cmake -S engine -B build && cmake --build build && ctest --test-dir build
cd ml && uv sync && uv run pytest -q
```

Run the engine on any market. Prices need the header `time,open,high,low,close`, and targets need `time,target`, where the target runs from -1 (short) to 1 (long).

```bash
build/strategy_tester --prices prices.csv --targets targets.csv --fee-bps 10 --slippage-bps 5
```

Rebuild the study. Download the two price files named in [docs/METHOD.md](docs/METHOD.md) into `data/raw/` first. Selection and the final score refuse to run again while `reports/final.json` exists.

```bash
cd ml/src
uv run python -m data.bars
uv run python -m models.select choose
uv run python -m models.select final
uv run python -m monitor.drift
```

---

## Architecture

```mermaid
flowchart LR
  A[One-minute prices] --> B[Hourly bars]
  B --> C[Inputs from closed bars only]
  C --> D[Tune and fit, one year at a time]
  D --> E[Target position for each hour]
  B --> F[C++ engine]
  E --> F
  F --> G[Results after costs]
  F -. must match .- H[Python copy of the accounting]
  C --> I[Drift check]
```

| Folder | Holds |
| :-- | :-- |
| `engine/` | C++ replay engine, command line tool and tests |
| `ml/src/data`, `features` | Hourly bars and model inputs |
| `ml/src/models` | Strategies, tuning, selection and the final score |
| `ml/src/monitor` | Check for a model going stale |
| `reports/` | Results as JSON |
| `VERSION` | The one version number, built into the program. Run `build/strategy_tester --version` to see it with the exact commit |

---

## Limits

- One market and one cost level. Results on stocks or futures could differ.
- Every order is assumed to fill at the next open plus a fixed slippage. Large orders would do worse.
- Bitcoin fell 48 percent over 2025 and 2026, and every strategy here is either long or out. Simply being out of the market helped.
- The final period has now been used. A new idea needs new dates.

---

## References

- [Method and decisions](docs/METHOD.md)
- [Selection results](reports/choice.json), [final results](reports/final.json), [drift check](reports/monitor.json)
- Prices from [ff137/bitstamp-btcusd-minute-data](https://github.com/ff137/bitstamp-btcusd-minute-data) (MIT license)
