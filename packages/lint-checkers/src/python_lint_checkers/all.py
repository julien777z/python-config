from importlib import import_module
from pkgutil import iter_modules
from typing import Protocol, runtime_checkable

from pylint.lint import PyLinter

import python_lint_checkers


@runtime_checkable
class PylintPlugin(Protocol):
    """Module Pylint loads as a plugin through its register function."""

    def register(self, linter: PyLinter) -> None:
        """Register the module's checkers with Pylint."""


def register(linter: PyLinter) -> None:
    """Load every plugin module in the package into Pylint."""

    plugin_names = [
        module_info.name
        for module_info in iter_modules(python_lint_checkers.__path__, f"{python_lint_checkers.__name__}.")
        if module_info.name != __name__ and isinstance(import_module(module_info.name), PylintPlugin)
    ]

    linter.load_plugin_modules(plugin_names)
