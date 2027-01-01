/// @file report.hpp
/// @brief Turns a result into JSON and an account value file.
#pragma once
#include <string>
#include <vector>

#include "engine.hpp"

namespace tester {

std::string to_json(const Result& result, const Costs& costs, const std::vector<Bar>& bars);
void write_equity(const std::string& path, const Result& result, const std::vector<Bar>& bars);

}  // namespace tester
