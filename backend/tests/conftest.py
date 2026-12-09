"""Test-wide housekeeping.

The failed-attempt throttle lives in process memory, so without this reset a suite that asserts a good
many 401s would start seeing 429s partway through - which would be the throttle working, not a bug.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import throttle  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_throttle():
    throttle.attempts.reset()
    yield
    throttle.attempts.reset()
