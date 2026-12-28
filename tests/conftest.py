"""Skips a test when it needs a price file that isn't here (prices are not included in the public copy)."""
from pathlib import Path

import pytest

DATA = str(Path(__file__).parent.parent / "data")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    e = call.excinfo.value if call.excinfo else None
    if isinstance(e, FileNotFoundError) and str(e.filename).startswith(DATA):
        report.outcome, report.longrepr = "skipped", (str(item.path), 0, "Skipped: needs a price file")
