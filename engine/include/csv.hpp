/// @file csv.hpp
/// @brief Reads price and target files, and stops on anything malformed.
#pragma once
#include <string>
#include <vector>

#include "engine.hpp"

namespace tester {

// Header must be exactly time,open,high,low,close.
std::vector<Bar> read_bars(const std::string& path);

// Header must be exactly time,target. Every time must match the bar on the same line.
std::vector<double> read_targets(const std::string& path, const std::vector<Bar>& bars);

}  // namespace tester
