import re
from typing import Final

from astroid import nodes
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter

from python_lint_checkers.syntax import assigned_names, is_final

PATTERN_FUNCTIONS: Final[frozenset[str]] = frozenset(
    {"match", "search", "fullmatch", "sub", "subn", "split", "findall", "finditer"}
)

STATUS_KEYWORDS: Final[frozenset[str]] = frozenset({"status_code", "status"})
HTTP_STATUS_RANGE: Final[range] = range(100, 600)
CONSTANT_NAME_PATTERN: Final[re.Pattern[str]] = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+|[A-Z][A-Z0-9]+")
COLLABORATOR_FACTORIES: Final[frozenset[str]] = frozenset(
    {"ContextVar", "Lock", "RLock", "Semaphore", "BoundedSemaphore", "Event", "Condition"}
)


class ConstantChecker(BaseChecker):
    """Pylint checker for regular expressions, HTTP status literals and Final module constants."""

    name = "constants"
    msgs = {
        "C9520": (
            "Regular expression is not compiled once at module scope.",
            "uncompiled-regex",
            "A literal pattern is compiled once at module scope and used through the compiled pattern.",
        ),
        "C9521": (
            "HTTP status written as the integer %s instead of an HTTPStatus member.",
            "http-status-literal",
            "HTTP status codes are HTTPStatus members, never integer literals.",
        ),
        "C9522": (
            "Module constant '%s' is not annotated with Final.",
            "constant-without-final",
            "An UPPER_SNAKE_CASE module constant is annotated Final[T].",
        ),
    }

    def visit_call(self, node: nodes.Call) -> None:
        """Report a literal pattern passed to a re function and an HTTP status given as an integer."""

        self.check_regex(node)

        callee = node.func.attrname if isinstance(node.func, nodes.Attribute) else node.func.as_string()

        if callee.endswith("Response") and node.args and is_status_literal(node.args[0]):
            self.add_message("http-status-literal", node=node.args[0], args=(node.args[0].as_string(),))

        for keyword in node.keywords or []:
            if keyword.arg in STATUS_KEYWORDS and is_status_literal(keyword.value):
                self.add_message("http-status-literal", node=keyword.value, args=(keyword.value.as_string(),))

    def visit_compare(self, node: nodes.Compare) -> None:
        """Report a status_code attribute compared with an integer literal."""

        operands = [node.left, *(operand for _, operand in node.ops)]

        if not any(
            isinstance(operand, nodes.Attribute) and operand.attrname == "status_code" for operand in operands
        ):
            return

        for operand in operands:
            if is_status_literal(operand):
                self.add_message("http-status-literal", node=operand, args=(operand.as_string(),))

    def visit_module(self, node: nodes.Module) -> None:
        """Report module-level UPPER_SNAKE_CASE constants declared without Final."""

        for statement in node.body:
            for name, name_node in unannotated_constants(statement):
                self.add_message("constant-without-final", node=name_node, args=(name,))

    def check_regex(self, node: nodes.Call) -> None:
        """Report a re call given a literal pattern, or a literal compiled inside a function."""

        if not isinstance(node.func, nodes.Attribute) or node.func.expr.as_string() != "re" or not node.args:
            return

        pattern = node.args[0]

        if not (isinstance(pattern, nodes.Const) and isinstance(pattern.value, (str, bytes))):
            return

        compiled_in_function = node.func.attrname == "compile" and isinstance(
            node.frame(), (nodes.FunctionDef, nodes.Lambda)
        )

        if node.func.attrname in PATTERN_FUNCTIONS or compiled_in_function:
            self.add_message("uncompiled-regex", node=node)


def is_status_literal(node: nodes.NodeNG) -> bool:
    """Report whether an expression is an integer literal in the HTTP status range."""

    return (
        isinstance(node, nodes.Const)
        and isinstance(node.value, int)
        and not isinstance(node.value, bool)
        and node.value in HTTP_STATUS_RANGE
    )


def unannotated_constants(statement: nodes.NodeNG) -> list[tuple[str, nodes.NodeNG]]:
    """List the constant names a module-level statement binds without a Final annotation."""

    if isinstance(statement, nodes.AnnAssign) and is_final(statement.annotation):
        return []

    if not isinstance(statement, (nodes.Assign, nodes.AnnAssign)):
        return []

    targets = assigned_names(statement)

    if not targets or statement.value is None or is_runtime_collaborator(statement.value):
        return []

    return [(target.name, target) for target in targets if CONSTANT_NAME_PATTERN.fullmatch(target.name)]


def is_runtime_collaborator(value: nodes.NodeNG) -> bool:
    """Report whether a value builds a runtime collaborator, such as a context variable or a lock."""

    if not isinstance(value, nodes.Call):
        return False

    callee = value.func.attrname if isinstance(value.func, nodes.Attribute) else value.func.as_string()

    return callee in COLLABORATOR_FACTORIES


def register(linter: PyLinter) -> None:
    """Register the constants checker with Pylint."""

    linter.register_checker(ConstantChecker(linter))
