/// @file engine.cpp
/// @brief Input checks, fills, costs and the summary numbers.
#include "engine.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <string>

namespace tester {
namespace {

void check(const std::vector<Bar>& bars, const std::vector<double>& targets, const Costs& costs,
           double bars_per_year) {
  if (bars.size() < 2) throw std::invalid_argument("need at least two bars");
  if (bars.size() != targets.size()) throw std::invalid_argument("one target per bar is required");
  if (!(costs.fee_bps >= 0) || !(costs.slippage_bps >= 0) || !(costs.rate() < 1))
    throw std::invalid_argument("costs must be zero or more");
  if (!(bars_per_year > 0)) throw std::invalid_argument("bars per year must be positive");
  for (std::size_t i = 0; i < bars.size(); ++i) {
    const Bar& b = bars[i];
    const std::string where = " at row " + std::to_string(i + 1);
    for (const double price : {b.open, b.high, b.low, b.close})
      if (!std::isfinite(price) || price <= 0) throw std::invalid_argument("bad price" + where);
    if (b.high < std::max(b.open, b.close) || b.low > std::min(b.open, b.close))
      throw std::invalid_argument("high or low does not contain the open and close" + where);
    if (i > 0 && b.time <= bars[i - 1].time)
      throw std::invalid_argument("times must increase" + where);
    if (!(targets[i] >= -1 && targets[i] <= 1))
      throw std::invalid_argument("target must be between -1 and 1" + where);
  }
}

}  // namespace

Result run(const std::vector<Bar>& bars, const std::vector<double>& targets, const Costs& costs,
           double bars_per_year) {
  check(bars, targets, costs, bars_per_year);

  Result out;
  out.equity.reserve(bars.size());
  double cash = 1.0, units = 0.0, held = 0.0;  // held is the last target that was filled
  double trip_start = 0.0;                     // account value just before the open trip began
  std::size_t bars_held = 0;

  // Change the position at a price. Costs come out first, then what is left is invested.
  auto fill = [&](double target, double price) {
    const double before = cash + units * price;
    const double cost = std::abs(target * before - units * price) * costs.rate();
    const double after = before - cost;
    if (after <= 0) throw std::runtime_error("the account was wiped out");

    const bool closes = held != 0 && (target == 0 || (target > 0) != (held > 0));
    const bool opens = target != 0 && (held == 0 || closes);
    if (closes) {
      ++out.round_trips;
      // A reversal pays for closing the old trip and opening the new one in a single fill.
      const double closing_cost = std::abs(units * price) * costs.rate();
      if (before - closing_cost > trip_start) ++out.winning_trips;
      if (opens) trip_start = before - closing_cost;
    } else if (opens) {
      trip_start = before;
    }
    units = target * after / price;
    cash = after - units * price;
    out.costs_paid += cost;
    ++out.fills;
    held = target;
  };

  double peak = 1.0;
  for (std::size_t i = 0; i < bars.size(); ++i) {
    // The decision from the previous close is the newest one this open is allowed to know.
    if (i > 0 && targets[i - 1] != held) fill(targets[i - 1], bars[i].open);
    if (held != 0) ++bars_held;
    // Anything still open is closed at the last price, so every trip pays its exit cost.
    if (i + 1 == bars.size() && held != 0) fill(0.0, bars[i].close);

    const double value = cash + units * bars[i].close;
    if (value <= 0) throw std::runtime_error("the account was wiped out");
    out.equity.push_back(value);
    peak = std::max(peak, value);
    out.max_drawdown = std::max(out.max_drawdown, 1.0 - value / peak);
  }
  out.total_return = out.equity.back() - 1.0;
  out.exposure = static_cast<double>(bars_held) / static_cast<double>(bars.size());

  // Yearly Sharpe from simple per-bar returns, with the first bar measured from 1.0.
  const double n = static_cast<double>(out.equity.size());
  double sum = 0, previous = 1.0;
  std::vector<double> returns;
  returns.reserve(out.equity.size());
  for (const double value : out.equity) {
    returns.push_back(value / previous - 1.0);
    sum += returns.back();
    previous = value;
  }
  const double mean = sum / n;
  double squares = 0;
  for (const double r : returns) squares += (r - mean) * (r - mean);
  const double deviation = std::sqrt(squares / (n - 1));
  out.sharpe = deviation > 0 ? mean / deviation * std::sqrt(bars_per_year) : 0.0;
  return out;
}

}  // namespace tester
