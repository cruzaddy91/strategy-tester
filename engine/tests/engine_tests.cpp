/// @file engine_tests.cpp
/// @brief Small hand-worked cases. Every expected number below can be checked with a calculator.
#include <cmath>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

#include "engine.hpp"
#include "report.hpp"
#include "version.hpp"

using tester::Bar;
using tester::Costs;
using tester::run;

namespace {
int checks = 0, failures = 0;

void near(const std::string& what, double got, double want) {
  ++checks;
  if (std::abs(got - want) > 1e-12) {
    ++failures;
    std::cerr << "FAIL " << what << ", got " << got << ", wanted " << want << '\n';
  }
}

void throws(const std::string& what, const std::function<void()>& f) {
  ++checks;
  try {
    f();
  } catch (const std::invalid_argument&) {
    return;
  }
  ++failures;
  std::cerr << "FAIL " << what << " was accepted\n";
}

// Bars from open and close pairs, one hour apart.
std::vector<Bar> bars(const std::vector<std::pair<double, double>>& prices) {
  std::vector<Bar> out;
  for (const auto& [o, c] : prices)
    out.push_back({static_cast<std::int64_t>(out.size()) * 3600, o, std::max(o, c), std::min(o, c), c});
  return out;
}
const Costs free_trading{0, 0};
}  // namespace

int main() {
  const auto p = bars({{100, 100}, {110, 120}, {130, 140}, {150, 120}});

  // Flat all the way through.
  auto r = run(p, {0, 0, 0, 0}, {10, 5}, 8760);
  near("no trades, return", r.total_return, 0);
  near("no trades, fills", r.fills, 0);
  near("no trades, cost", r.costs_paid, 0);
  near("no trades, sharpe", r.sharpe, 0);

  // Buy decided at the first close (100) fills at the next open (110), not at 100.
  // Sell decided at the second close fills at the third open (130).
  r = run(p, {1, 0, 0, 0}, free_trading, 8760);
  near("next-open fill", r.total_return, 130.0 / 110.0 - 1);
  near("one round trip", r.round_trips, 1);
  near("it won", r.winning_trips, 1);
  near("held one bar of four", r.exposure, 0.25);
  near("value while holding", r.equity[1], 120.0 / 110.0);

  // The same trade at 1 percent a side keeps 99 percent twice.
  r = run(p, {1, 0, 0, 0}, {60, 40}, 8760);
  near("costs both ways", r.total_return, 0.99 * 130.0 / 110.0 * 0.99 - 1);
  near("cost total", r.costs_paid, 0.01 + 0.99 * 130.0 / 110.0 * 0.01);

  // Fee and slippage are charged the same way, so only their sum matters.
  near("fee equals slippage", run(p, {1, 0, 0, 0}, {100, 0}, 8760).total_return,
       run(p, {1, 0, 0, 0}, {0, 100}, 8760).total_return);

  // Still holding at the end closes at the last close (120) and pays to get out.
  r = run(p, {1, 1, 1, 1}, {100, 0}, 8760);
  near("forced exit", r.total_return, 0.99 * 120.0 / 110.0 * 0.99 - 1);
  near("two fills", r.fills, 2);
  near("drawdown from 140 to 120 after the exit cost", r.max_drawdown, 1 - 120.0 * 0.99 / 140.0);

  // Short from 110 to 130 loses 20 of every 110.
  r = run(p, {-1, 0, 0, 0}, free_trading, 8760);
  near("short", r.total_return, -20.0 / 110.0);
  near("short lost", r.winning_trips, 0);

  // Long 110 to 130, then reverse and short 130 to 150.
  r = run(p, {1, -1, 0, 0}, free_trading, 8760);
  near("reversal", r.total_return, 130.0 / 110.0 * (1 - 20.0 / 130.0) - 1);
  near("reversal trips", r.round_trips, 2);
  near("reversal wins", r.winning_trips, 1);

  // A final decision has no next open, so it must do nothing.
  near("last decision ignored", run(p, {0, 0, 0, 1}, {10, 5}, 8760).fills, 0);

  // Look-ahead guard. Rewriting the future must not change the past.
  auto future = p;
  future[3] = {future[3].time, 10, 10, 1, 1};
  const auto a = run(p, {1, 1, 1, 0}, {10, 5}, 8760), b = run(future, {1, 1, 1, 0}, {10, 5}, 8760);
  for (std::size_t i = 0; i < 3; ++i) near("past unchanged by the future", a.equity[i], b.equity[i]);

  throws("a target above 1", [&] { run(p, {2, 0, 0, 0}, free_trading, 8760); });
  throws("a missing target", [&] { run(p, {0, 0, 0}, free_trading, 8760); });
  throws("a target that is not a number", [&] { run(p, {std::nan(""), 0, 0, 0}, free_trading, 8760); });
  throws("a negative fee", [&] { run(p, {0, 0, 0, 0}, {-1, 0}, 8760); });
  auto bad = p;
  bad[2].time = bad[1].time;
  throws("a repeated time", [&] { run(bad, {0, 0, 0, 0}, free_trading, 8760); });
  bad = p;
  bad[1].open = 0;
  throws("a zero price", [&] { run(bad, {0, 0, 0, 0}, free_trading, 8760); });

  // Every report must say which version made it.
  const auto report = tester::to_json(a, {10, 5}, p);
  const auto stamp = "\"version\": \"" + std::string(tester::kVersion) + "\"";
  near("report carries the version", report.find(stamp) != std::string::npos, 1);

  std::cout << checks << " checks, " << failures << " failed\n";
  return failures ? 1 : 0;
}
