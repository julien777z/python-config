from pylint.checkers import BaseChecker
from pylint.lint import PyLinter


class AddedRulesChecker(BaseChecker):
    """Pylint checker standing in for a checker module added to the package."""

    name = "added-rules"
    msgs = {
        "C9999": (
            "Added rule reported.",
            "added-rule",
            "A rule from a checker module added to the package.",
        ),
    }


def register(linter: PyLinter) -> None:
    """Register the added checker with Pylint."""

    linter.register_checker(AddedRulesChecker(linter))
