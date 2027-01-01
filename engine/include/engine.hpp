/// @file engine.hpp
/// @brief The replay engine. Decisions are made at the close of one bar and filled at the open of the next.
#pragma once
#include <cstdint>
#include <vector>

namespace tester {

struct Bar {
  std::int64_t time;  // bar start, seconds since 1970 in UTC
  double open, high, low, close;
};

struct Costs {
  double fee_bps = 10.0;      // charged on every dollar traded, 1 bps is 0.01 percent
  double slippage_bps = 5.0;  // worse price than the open, charged the same way
  double rate() const { return (fee_bps + slippage_bps) / 10'000.0; }
};

struct Result {
  std::vector<double> equity;  // account value at each bar's close, starting from 1.0
  double total_return = 0;
  double max_drawdown = 0;     // largest fall from a previous high, as a positive fraction
  double sharpe = 0;           // yearly, from per-bar returns, zero interest rate
  double exposure = 0;         // share of bars spent holding a position
  double costs_paid = 0;       // in units of the starting account
  int fills = 0;               // times the position changed
  int round_trips = 0;
  int winning_trips = 0;
};

// targets[i] is the share of the account to hold after bar i closes, from -1 (short) to 1 (long).
// Throws std::invalid_argument on bad input, because a quiet wrong answer is worse than a stop.
Result run(const std::vector<Bar>& bars, const std::vector<double>& targets, const Costs& costs,
           double bars_per_year);

}  // namespace tester
