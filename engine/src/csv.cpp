/// @file csv.cpp
/// @brief Strict CSV parsing. Every error names the file and line.
#include "csv.hpp"

#include <array>
#include <charconv>
#include <fstream>
#include <stdexcept>
#include <string_view>

namespace tester {
namespace {

[[noreturn]] void fail(const std::string& path, std::size_t line, const std::string& why) {
  throw std::runtime_error(path + " line " + std::to_string(line) + ", " + why);
}

// Split a line into exactly N fields, or return false.
template <std::size_t N>
bool split(std::string_view line, std::array<std::string_view, N>& out) {
  if (!line.empty() && line.back() == '\r') line.remove_suffix(1);
  for (std::size_t i = 0; i < N; ++i) {
    const auto comma = line.find(',');
    if ((comma == std::string_view::npos) != (i + 1 == N)) return false;
    out[i] = line.substr(0, comma);
    if (comma != std::string_view::npos) line.remove_prefix(comma + 1);
  }
  return true;
}

std::int64_t to_time(std::string_view s, const std::string& path, std::size_t line) {
  std::int64_t v{};
  const auto [end, error] = std::from_chars(s.data(), s.data() + s.size(), v);
  if (error != std::errc{} || end != s.data() + s.size()) fail(path, line, "time is not a number");
  return v;
}

double to_number(std::string_view s, const std::string& path, std::size_t line) {
  // std::stod, because not every standard library ships from_chars for doubles yet.
  try {
    std::size_t used = 0;
    const double v = std::stod(std::string(s), &used);
    if (used == s.size()) return v;
  } catch (const std::exception&) {
    fail(path, line, "value is not a number");
  }
  fail(path, line, "value is not a number");
}

std::ifstream open(const std::string& path, const std::string& header) {
  std::ifstream in(path);
  if (!in) throw std::runtime_error("cannot open " + path);
  std::string first;
  std::getline(in, first);
  if (!first.empty() && first.back() == '\r') first.pop_back();
  if (first != header) fail(path, 1, "header must be " + header);
  return in;
}

}  // namespace

std::vector<Bar> read_bars(const std::string& path) {
  auto in = open(path, "time,open,high,low,close");
  std::vector<Bar> bars;
  std::string text;
  std::array<std::string_view, 5> f;
  for (std::size_t line = 2; std::getline(in, text); ++line) {
    if (!split(text, f)) fail(path, line, "expected 5 fields");
    bars.push_back({to_time(f[0], path, line), to_number(f[1], path, line),
                    to_number(f[2], path, line), to_number(f[3], path, line),
                    to_number(f[4], path, line)});
  }
  return bars;
}

std::vector<double> read_targets(const std::string& path, const std::vector<Bar>& bars) {
  auto in = open(path, "time,target");
  std::vector<double> targets;
  std::string text;
  std::array<std::string_view, 2> f;
  for (std::size_t line = 2; std::getline(in, text); ++line) {
    if (!split(text, f)) fail(path, line, "expected 2 fields");
    const std::size_t i = targets.size();
    if (i >= bars.size()) fail(path, line, "more targets than bars");
    if (to_time(f[0], path, line) != bars[i].time) fail(path, line, "time does not match the bar");
    targets.push_back(to_number(f[1], path, line));
  }
  if (targets.size() != bars.size()) throw std::runtime_error(path + " has fewer targets than bars");
  return targets;
}

}  // namespace tester
