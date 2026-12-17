import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipelines.common import adapter  # noqa: E402


@pytest.fixture(autouse=True)
def no_retry_wait(monkeypatch):
    """A retry after no response waits generation.recovery.no_response.wait_s; tests note it instead."""
    waits = []
    monkeypatch.setattr(adapter, "_sleep", waits.append)
    return waits
