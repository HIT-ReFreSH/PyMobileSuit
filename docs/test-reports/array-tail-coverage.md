# Array tail argument regression report

Environment: macOS arm64, Python 3.12.14, pytest 9.2.0, coverage.py 7.17.5.
Baseline: upstream main `3c40ee8eb5468b1f9779f91434a26a30ee90e655`.

Run from the repository root after installing the package dependencies,
`pytest`, and `pytest-cov`:

```sh
PYTHONPATH=src python -m pytest src/test/MobileSuit/Core/test_SuitBuildUtils_array_tail.py -q
PYTHONPATH=src python -m pytest src/test -q --cov=ReFreSH --cov-branch --cov-report=term-missing --cov-report=html
```

| Test run | Passed | Failed |
| --- | ---: | ---: |
| New regression tests against the unmodified baseline | 3 | 6 |
| New regression tests after the fix | 9 | 0 |
| Existing upstream suite before the fix | 27 | 2 |
| Complete suite including the new tests after the fix | 36 | 2 |

The same two existing failures are in
`src/test/MobileSuit/Core/test_SuitContext2.py`. They call `SuitContext()`
without the required `sp` argument and refer to methods and status constants
absent from the current API. This change does not alter that unrelated file.
The full suite therefore still exits unsuccessfully; these results are not
a claim that the complete suite passes.

Coverage below is from the complete suite, including the existing tests.
The focused nine-test run alone covers 76.19% of this module's statements
and 50.00% of its branches.

| Scope | Statements | Branches | Combined coverage.py total |
| --- | ---: | ---: | ---: |
| `SuitBuildUtils.py` | 97/105 (92.38%) | 30/36 (83.33%) | 90.07% |
| All `ReFreSH` modules | 1234/2270 (54.36%) | 77/484 (15.91%) | 47.60% |

All executable lines changed in `GetArgsInternal` are covered. The new tests
check a list-only command, one and two fixed arguments, empty tails, string
and integer lists, `typing.List`, conversion failure, and execution through
`SuitMethodShell` using real parsing and dependency-injection services.
