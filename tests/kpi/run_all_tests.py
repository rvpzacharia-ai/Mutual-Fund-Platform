"""
tests/kpi/run_all_tests.py
===========================
Sprint 2 -- Day 14
Unified test runner for all 20 KPI unit tests.
Uses Python built-in unittest -- no external dependencies needed.

Run from project root:
    .venv\\Scripts\\python.exe tests\\kpi\\run_all_tests.py
"""

import io
import sys
import unittest
from pathlib import Path

# Force UTF-8 output on Windows to avoid cp1252 encoding errors
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# Discover and load all test modules in this package
loader = unittest.TestLoader()
suite = loader.discover(
    start_dir=str(Path(__file__).parent),
    pattern="test_*.py",
)

print("=" * 65)
print("Sprint 2 -- KPI Formula Unit Tests")
print("=" * 65)

runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
result = runner.run(suite)

print()
print("=" * 65)
total = result.testsRun
passed = total - len(result.failures) - len(result.errors)
print(
    f"Total : {total}  |  Passed : {passed}  |  Failed : {len(result.failures)}  |  Errors : {len(result.errors)}"
)

if result.failures or result.errors:
    print("STATUS: FAIL")
    sys.exit(1)
else:
    print(f"STATUS: ALL {total} TESTS PASSED")
    sys.exit(0)
