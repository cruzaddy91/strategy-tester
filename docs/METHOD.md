# Method and decisions

## Data

Bitstamp one-minute Bitcoin prices in US dollars, from [ff137/bitstamp-btcusd-minute-data](https://github.com/ff137/bitstamp-btcusd-minute-data) (MIT license). Save the two files into `data/raw/`.

| File there | Save as |
| :-- | :-- |
| `data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz` | `hist.csv.gz` |
| `data/updates/btcusd_bitstamp_1min_latest.csv` | `latest.csv` |

They become 105,192 hourly bars for 2015 through 2026. An hour with a missing minute stops the build. The source fills quiet minutes with flat prices, and 0.11 percent of hours had no trades at all.

## Accounting

- A decision made at the close of one hour fills at the open of the next.
- Every dollar traded pays 0.10 percent in fees and 0.05 percent in slippage. Both are assumptions, not a quote from a broker. The reports also show zero cost and double cost.
- A position still open at the end is closed at the last price and pays its exit cost.
- Two versions of this accounting, one in C++ and one in Python, must agree on every reported run or the run stops.

## Choosing a strategy

1. Each year from 2019 to 2024 is traded by a model fitted only on earlier data. Settings are tuned on the year just before.
2. Training stops 25 hours before each boundary, because a training answer looks 25 hours ahead.
3. The winner is the highest yearly Sharpe ratio after costs. Buy and hold is the yardstick and cannot win.
4. The choice was committed to git before 2025 and 2026 were scored. The code refuses to score them twice.

The moving average rule won with a Sharpe ratio of 1.18, against 1.14 for buy and hold, 1.05 for logistic regression and 0.80 for gradient boosting. The gaps are small, so this is a weak preference, not proof of skill.

## Guarding against a peek at the future

- Changing every later price must leave earlier inputs, positions and account values unchanged. Tests check all three.
- As a trial, the engine was edited to trade on the current bar's decision. 12 of its 30 checks failed, so the tests do catch it.

## When to retrain

The drift check compares the last 90 days of each input with the training data. It says to retrain when two inputs have moved further than in any earlier quarter, or when direction calls are right less than half the time.

The first version used one textbook cutoff for all inputs. It fired in all 28 quarters from 2018 to 2024, which made it useless. Judging each input by its own history flags 5 of the 32 quarters from 2018 to 2025.

The moving average rule has nothing to retrain, so the check follows the logistic regression model.
