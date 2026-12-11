from importlib import import_module
from pkgutil import iter_modules

from pylint.lint import PyLinter

import python_lint_checkers


def register(linter: PyLinter) -> None:
    """Load every plugin module in the package into Pylint."""

    plugin_names = [
        module_info.name
        for module_info in iter_modules(python_lint_checkers.__path__, f"{python_lint_checkers.__name__}.")
        if module_info.name != __name__ and hasattr(import_module(module_info.name), "register")
    ]

    linter.load_plugin_modules(plugin_names)
