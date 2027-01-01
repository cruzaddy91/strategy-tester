/// @file report.cpp
/// @brief Output formats. Each report names the version that made it.
#include "report.hpp"

#include <fstream>
#include <iomanip>
#include <sstream>
#include <stdexcept>

#include "version.hpp"

namespace tester {

std::string to_json(const Result& r, const Costs& c, const std::vector<Bar>& bars) {
  std::ostringstream o;
  o << std::setprecision(12) << "{\"version\": \"" << kVersion
    << "\", \"commit\": \"" << kCommit << "\", \"bars\": " << bars.size() << ", \"first_time\": " << bars.front().time
    << ", \"last_time\": " << bars.back().time << ", \"fee_bps\": " << c.fee_bps
    << ", \"slippage_bps\": " << c.slippage_bps << ", \"total_return\": " << r.total_return
    << ", \"max_drawdown\": " << r.max_drawdown << ", \"sharpe\": " << r.sharpe
    << ", \"exposure\": " << r.exposure << ", \"costs_paid\": " << r.costs_paid
    << ", \"fills\": " << r.fills << ", \"round_trips\": " << r.round_trips
    << ", \"winning_trips\": " << r.winning_trips << "}\n";
  return o.str();
}

void write_equity(const std::string& path, const Result& r, const std::vector<Bar>& bars) {
  std::ofstream out(path);
  out << "time,equity\n" << std::setprecision(12);
  for (std::size_t i = 0; i < bars.size(); ++i) out << bars[i].time << ',' << r.equity[i] << '\n';
  out.close();
  if (!out) throw std::runtime_error("cannot write " + path);
}

}  // namespace tester
