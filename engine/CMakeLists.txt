cmake_minimum_required(VERSION 3.20)
project(strategy_tester LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()
add_compile_options(-Wall -Wextra -Wpedantic -Wconversion -Werror)

# The header is made now so analysis tools can see it, then refreshed on every build.
set(GENERATED ${CMAKE_CURRENT_BINARY_DIR}/generated)
set(STAMP ${CMAKE_COMMAND} -DROOT=${CMAKE_CURRENT_SOURCE_DIR}/.. -DOUT=${GENERATED}
          -P ${CMAKE_CURRENT_SOURCE_DIR}/cmake/version.cmake)
execute_process(COMMAND ${STAMP} COMMAND_ERROR_IS_FATAL ANY)
add_custom_target(version_stamp COMMAND ${STAMP} BYPRODUCTS ${GENERATED}/version.hpp VERBATIM)

add_library(tester src/csv.cpp src/engine.cpp src/report.cpp)
target_include_directories(tester PUBLIC include ${GENERATED})
add_dependencies(tester version_stamp)

add_executable(strategy_tester src/main.cpp)
target_link_libraries(strategy_tester PRIVATE tester)

enable_testing()
add_executable(engine_tests tests/engine_tests.cpp)
target_link_libraries(engine_tests PRIVATE tester)
add_test(NAME engine_tests COMMAND engine_tests)

# The program must report the version written in the VERSION file.
file(STRINGS ${CMAKE_CURRENT_SOURCE_DIR}/../VERSION WANTED LIMIT_COUNT 1)
string(REPLACE "." "\\." WANTED ${WANTED})
add_test(NAME version_matches COMMAND strategy_tester --version)
set_tests_properties(version_matches PROPERTIES PASS_REGULAR_EXPRESSION "^strategy_tester ${WANTED} [0-9a-z-]+\n$")
