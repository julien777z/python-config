from typing import Final

from astroid import nodes
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter

from python_lint_checkers.syntax import is_enum_member

MARK_NAMESPACES: Final[frozenset[str]] = frozenset({"pytest.mark", "mark"})
PARAMETRIZE_DECORATORS: Final[frozenset[str]] = frozenset({"pytest.mark.parametrize", "mark.parametrize"})
CASE_FACTORIES: Final[frozenset[str]] = frozenset({"pytest.param", "param"})
ARGVALUES_POSITION: Final[int] = 1
READABLE_SCALARS: Final[tuple[type, ...]] = (str, bytes, int, float, bool, type(None))


class PytestChecker(BaseChecker):
    """Pylint checker for pytest markers and parametrized case ids."""

    name = "testing-rules"
    msgs = {
        "C9531": (
            "Test is marked with pytest.mark.asyncio.",
            "asyncio-mark",
            "Automatic asyncio mode runs a bare async test, so no asyncio marker is added.",
        ),
        "C9532": (
            "Parametrized cases carry no readable ids.",
            "parametrize-without-ids",
            "Cases other than scalars and enum members get ids=, or a pytest.param id on each case.",
        ),
    }

    def visit_attribute(self, node: nodes.Attribute) -> None:
        """Report a bare pytest asyncio marker, which automatic asyncio mode makes redundant."""

        if node.attrname != "asyncio" or node.expr.as_string() not in MARK_NAMESPACES:
            return

        if (
            isinstance(node.parent, nodes.Call)
            and node.parent.func is node
            and (node.parent.args or node.parent.keywords)
        ):
            return

        self.add_message("asyncio-mark", node=node)

    def visit_call(self, node: nodes.Call) -> None:
        """Report a parametrize call whose cases carry no ids."""

        if node.func.as_string() not in PARAMETRIZE_DECORATORS:
            return

        keywords = {keyword.arg: keyword.value for keyword in node.keywords or []}

        if "ids" in keywords:
            return

        argvalues = (
            node.args[ARGVALUES_POSITION]
            if len(node.args) > ARGVALUES_POSITION
            else keywords.get("argvalues")
        )

        if not isinstance(argvalues, (nodes.List, nodes.Tuple)):
            return

        if all(isinstance(case, nodes.NodeNG) and is_readable_case(case) for case in argvalues.elts):
            return

        self.add_message("parametrize-without-ids", node=node)


def is_readable_case(case: nodes.NodeNG) -> bool:
    """Report whether a parametrized case gets a readable id, its own or the one pytest derives."""

    if isinstance(case, nodes.Call) and case.func.as_string() in CASE_FACTORIES:
        return any(keyword.arg == "id" for keyword in case.keywords or [])

    if isinstance(case, nodes.Tuple):
        return all(isinstance(value, nodes.NodeNG) and is_readable_value(value) for value in case.elts)

    return is_readable_value(case)


def is_readable_value(value: nodes.NodeNG) -> bool:
    """Report whether pytest derives a readable id from a case value: a scalar literal or an enum member."""

    if isinstance(value, nodes.UnaryOp) and value.op == "-":
        value = value.operand

    return (isinstance(value, nodes.Const) and isinstance(value.value, READABLE_SCALARS)) or is_enum_member(
        value
    )


def register(linter: PyLinter) -> None:
    """Register the testing checker with Pylint."""

    linter.register_checker(PytestChecker(linter))
