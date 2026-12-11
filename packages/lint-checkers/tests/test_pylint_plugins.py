from pathlib import Path

import pytest
from astroid import MANAGER
from pylint.lint import Run
from pylint.reporters import CollectingReporter


def test_configured_plugins_report_each_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that Pylint loads every plugin and its options from a consumer's configuration file."""

    consumer = Path(__file__).parent / "fixtures" / "consumer"

    monkeypatch.chdir(consumer)

    # astroid caches modules and failed imports process-wide; start as a fresh Pylint process does.
    MANAGER.clear_cache()

    reporter = CollectingReporter()

    Run(["--rcfile=pylintrc.toml", "app_core", "scripts"], reporter=reporter, exit=False)

    assert sorted((message.path, message.line, message.symbol) for message in reporter.messages) == [
        ("app_core/records.py", 9, "logger-name"),
        ("app_core/records.py", 11, "constant-without-final"),
        ("app_core/records.py", 14, "str-enum-base"),
        ("app_core/records.py", 20, "plain-pydantic-model"),
        ("app_core/records.py", 26, "docstring-too-long"),
        ("app_core/records.py", 38, "find-first-loop"),
        ("app_core/records.py", 49, "missing-blank-before-exit"),
        ("app_core/records.py", 55, "awaited-response-argument"),
        ("app_core/records.py", 58, "comment-too-long"),
        ("app_core/records.py", 61, "asyncio-mark"),
    ]
