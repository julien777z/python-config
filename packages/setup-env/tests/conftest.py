import os
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run git without the host's configuration or an inherited repository."""

    for variable in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(variable)

    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", os.path.sep)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Create a git repository holding an empty project."""

    (tmp_path / "pyproject.toml").touch()
    subprocess.run(["/usr/bin/env", "git", "init", "-q"], cwd=tmp_path, check=True)

    return tmp_path


@pytest.fixture
def commit_example(tmp_path: Path) -> Callable[[str], None]:
    """Commit versions of the project's example file."""

    def _commit(text: str) -> None:
        """Commit one version."""

        (tmp_path / ".env.example").write_text(text, encoding="utf-8")

        subprocess.run(["/usr/bin/env", "git", "add", ".env.example"], cwd=tmp_path, check=True)
        subprocess.run(
            [
                "/usr/bin/env",
                "git",
                "-c",
                "user.name=Example",
                "-c",
                "user.email=example@example.com",
                "commit",
                "-q",
                "-m",
                "Example",
            ],
            cwd=tmp_path,
            check=True,
        )

    return _commit
