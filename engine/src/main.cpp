/// @file main.cpp
/// @brief Command line entry point.
#include <exception>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>

#include "csv.hpp"
#include "engine.hpp"
#include "report.hpp"
#include "version.hpp"

int main(int argc, char** argv) {
  const std::string usage =
      "usage: strategy_tester --prices FILE --targets FILE [--equity FILE]\n"
      "                       [--fee-bps 10] [--slippage-bps 5] [--bars-per-year 8760]\n"
      "       strategy_tester --version\n";
  if (argc == 2 && std::string(argv[1]) == "--version") {
    std::cout << tester::kIdent.substr(4) << '\n';
    return 0;
  }
  std::map<std::string, std::string> args{{"--prices", ""},       {"--targets", ""},
                                          {"--equity", ""},       {"--fee-bps", "10"},
                                          {"--slippage-bps", "5"}, {"--bars-per-year", "8760"}};
  try {
    for (int i = 1; i < argc; i += 2) {
      const auto found = args.find(argv[i]);
      if (found == args.end() || i + 1 == argc) throw std::invalid_argument("unknown or unfinished option");
      found->second = argv[i + 1];
    }
    if (args["--prices"].empty() || args["--targets"].empty())
      throw std::invalid_argument("--prices and --targets are required");
  } catch (const std::exception& e) {
    std::cerr << e.what() << '\n' << usage;
    return 2;
  }
  try {
    const auto bars = tester::read_bars(args["--prices"]);
    const auto targets = tester::read_targets(args["--targets"], bars);
    const tester::Costs costs{std::stod(args["--fee-bps"]), std::stod(args["--slippage-bps"])};
    const auto result = tester::run(bars, targets, costs, std::stod(args["--bars-per-year"]));
    if (!args["--equity"].empty()) tester::write_equity(args["--equity"], result, bars);
    std::cout << tester::to_json(result, costs, bars);
  } catch (const std::exception& e) {
    std::cerr << "error, " << e.what() << '\n';
    return 1;
  }
}
