import sys
from collections.abc import Iterable
from functools import partial
from importlib import import_module
from pathlib import Path
from typing import Final

import pytest
from pylint.lint import PyLinter

import python_lint_checkers

ALL_PLUGIN: Final = "python_lint_checkers.all"
ADDED_PLUGIN: Final = "python_lint_checkers.added_rules"
ADDED_PLUGIN_DIRECTORY: Final = Path(__file__).parent / "fixtures" / "added_plugin"


def registered_checker_names(plugin_names: Iterable[str]) -> set[str]:
    """Return the names of the checkers a fresh linter registers after loading the plugins."""

    linter = PyLinter()

    linter.load_plugin_modules(plugin_names)

    return {checker.name for checker in linter.get_checkers()}


def test_all_plugin_registers_every_checker_module(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that the all plugin registers the checkers of every plugin module, including an added one."""

    monkeypatch.setattr(
        python_lint_checkers, "__path__", [*python_lint_checkers.__path__, str(ADDED_PLUGIN_DIRECTORY)]
    )

    request.addfinalizer(partial(sys.modules.pop, ADDED_PLUGIN, None))

    package_directory = Path(python_lint_checkers.__file__).parent
    plugin_names = [
        f"python_lint_checkers.{path.stem}"
        for path in package_directory.glob("*.py")
        if path.stem != "all" and hasattr(import_module(f"python_lint_checkers.{path.stem}"), "register")
    ]

    expected = registered_checker_names([*plugin_names, ADDED_PLUGIN])

    assert "added-rules" in expected
    assert registered_checker_names([ALL_PLUGIN]) == expected


@pytest.mark.parametrize(
    "plugin_names",
    [[ALL_PLUGIN, "python_lint_checkers.comments"], ["python_lint_checkers.comments", ALL_PLUGIN]],
    ids=["all-first", "single-first"],
)
def test_all_plugin_beside_a_single_plugin_registers_it_once(plugin_names: list[str]) -> None:
    """Test that listing the all plugin beside a single plugin registers that plugin's checker once."""

    linter = PyLinter()

    linter.load_plugin_modules(plugin_names)

    assert [checker.name for checker in linter.get_checkers()].count("comment-shape") == 1
