# How changes are made

1. Branch from `main`, named for the work, such as `feat/short-selling` or `fix/csv-header`.
2. Keep each commit to one change, with a [Conventional Commits](https://www.conventionalcommits.org/) message.
3. Open a pull request. Every check must pass before it merges.
4. Record the change in `CHANGELOG.md`. Releases are tagged `vMAJOR.MINOR.PATCH`.
5. Change the version in `VERSION` and `ml/pyproject.toml` together. The build writes it into the program.

## Rules for the C++ engine

- Warnings are errors, and static analysis must be clean.
- Tests run again under address and undefined behavior sanitizers.
- Bad input stops the run with a reason. It is never silently corrected.
- A bug fix starts with a test that fails.
