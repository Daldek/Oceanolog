"""Pytest configuration and shared fixtures of Oceanolog's tests."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from szkarpawa.nogat_formulas import register_profiles

# The Hypothesis profiles of Nogat CMP-6.9: `gate` (50 derandomized examples) unless
# HYPOTHESIS_PROFILE names `ci` (1,000) or `nightly` (20,000).
register_profiles()


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Isolate every test from the settings of the developer's machine.

    The variables ``OCEANOLOG_*`` and ``NOGAT_*`` are removed and ``NOGAT_CONFIG``
    names a file that does not exist, so no test reads the user's ``nogat.toml``; the
    key files are looked for in the test's own directory.
    """
    for name in list(os.environ):
        if name.startswith(("OCEANOLOG_", "NOGAT_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("NOGAT_CONFIG", str(tmp_path / "absent.toml"))
    for name in ("XDG_CONFIG_HOME", "LOCALAPPDATA"):  # the key files
        monkeypatch.setenv(name, str(tmp_path / "config"))
