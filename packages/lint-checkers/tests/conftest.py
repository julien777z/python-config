from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def repository_root(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Run each test from the workspace root, the directory the checkers read repository paths against."""

    root = request.config.rootpath

    monkeypatch.chdir(root)

    return root
