# Write version.hpp from the VERSION file and the current commit.
# Runs on every build, and the header only changes when the version or commit does.
file(STRINGS "${ROOT}/VERSION" VERSION LIMIT_COUNT 1)
if(NOT VERSION MATCHES "^[0-9]+\\.[0-9]+\\.[0-9]+$")
  message(FATAL_ERROR "VERSION must look like 1.2.3")
endif()
execute_process(COMMAND git rev-parse --short=12 HEAD WORKING_DIRECTORY "${ROOT}"
                OUTPUT_VARIABLE COMMIT OUTPUT_STRIP_TRAILING_WHITESPACE ERROR_QUIET RESULT_VARIABLE failed)
if(failed)
  set(COMMIT "no-commit")
else()
  execute_process(COMMAND git status --porcelain --untracked-files=no WORKING_DIRECTORY "${ROOT}"
                  OUTPUT_VARIABLE changes)
  if(changes)
    string(APPEND COMMIT "-modified")
  endif()
endif()
configure_file("${ROOT}/engine/include/version.hpp.in" "${OUT}/version.hpp" @ONLY)
