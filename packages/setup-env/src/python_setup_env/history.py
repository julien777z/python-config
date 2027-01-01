import re
from pathlib import Path
from subprocess import CalledProcessError, run
from typing import Final

from python_setup_env.dotenv import parse_env_text

REMOVED_LINE_PATTERN: Final[re.Pattern[str]] = re.compile(r"^-(?!--)(?P<line>.*)$", re.MULTILINE)


def read_past_example_values(root: Path) -> dict[str, frozenset[str]]:
    """Return the values each setting held in earlier committed versions of the example file."""

    try:
        history = run(
            [
                "/usr/bin/env",
                "git",
                "log",
                "--format=",
                "--patch",
                "--no-color",
                "--no-ext-diff",
                "--no-textconv",
                "--",
                ".env.example",
            ],
            cwd=root,
            capture_output=True,
            check=True,
            encoding="utf-8",
        ).stdout
    except CalledProcessError:
        return {}

    values: dict[str, set[str]] = {}

    for removed in REMOVED_LINE_PATTERN.finditer(history):
        for name, value in parse_env_text(removed.group("line")).items():
            values.setdefault(name, set()).add(value)

    return {name: frozenset(past) for name, past in values.items()}
