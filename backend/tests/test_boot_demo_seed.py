"""The container's start command must not bring demo shops back unless the host asks for them.

Runs the real CMD from the Dockerfile with stand-in programs on PATH, so the shell condition itself is
what gets tested.
"""
import json
import os
import subprocess
from pathlib import Path

import pytest

DOCKERFILE = Path(__file__).resolve().parents[2] / "Dockerfile"


def boot(tmp_path, **env):
    line = next(l for l in DOCKERFILE.read_text().splitlines() if l.startswith("CMD ["))
    calls = tmp_path / "calls"
    for name in ("alembic", "python", "uvicorn"):
        stub = tmp_path / name
        stub.write_text(f'#!/bin/sh\necho "{name} $*" >> "{calls}"\n')
        stub.chmod(0o755)
    subprocess.run(json.loads(line[4:]), check=True,
                   env={"PATH": f"{tmp_path}{os.pathsep}/usr/bin:/bin", **env})
    return calls.read_text()


@pytest.mark.parametrize("env", [
    {"APP_ENV": "staging"},
    {"APP_ENV": "staging", "SEED_DEMO_DATA": "off"},
    {"APP_ENV": "production", "SEED_DEMO_DATA": "on"},
    {"SEED_DEMO_DATA": "on"},
])
def test_demo_shops_are_not_seeded(tmp_path, env):
    calls = boot(tmp_path, **env)
    assert "scenario_open_city" not in calls
    assert "uvicorn server:app" in calls  # the site still comes up


def test_a_host_that_asks_for_demo_shops_gets_them(tmp_path):
    calls = boot(tmp_path, APP_ENV="staging", SEED_DEMO_DATA="on")
    assert calls.count("scenario_open_city.py") == 2
