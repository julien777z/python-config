from pathlib import Path
from typing import Final

from astroid import nodes
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter

from python_lint_checkers.syntax import assigned_names

BLOCK_STATEMENTS: Final[tuple[type[nodes.NodeNG], ...]] = (
    nodes.If,
    nodes.For,
    nodes.AsyncFor,
    nodes.While,
    nodes.With,
    nodes.AsyncWith,
    nodes.Try,
    nodes.TryStar,
    nodes.Match,
)

DEFINITION_STATEMENTS: Final[tuple[type[nodes.NodeNG], ...]] = (
    nodes.FunctionDef,
    nodes.AsyncFunctionDef,
    nodes.ClassDef,
)


class LayoutChecker(BaseChecker):
    """Pylint checker for the blank lines and package initializers the Python rules lay out."""

    name = "file-layout"
    msgs = {
        "C9507": (
            "Missing blank line before a terminating statement.",
            "missing-blank-before-exit",
            "A return, raise or sys.exit() that follows other code in its block is set off by a blank line.",
        ),
        "C9508": (
            "Missing blank line after a docstring.",
            "missing-blank-after-docstring",
            "A blank line separates a docstring from the code that follows it.",
        ),
        "C9509": (
            "Missing blank line after a multi-line statement.",
            "missing-blank-after-multiline-statement",
            "Inside a function, a statement spanning several lines is followed by a blank line.",
        ),
        "C9510": (
            "Missing blank line after a block.",
            "missing-blank-after-block",
            "Inside a function, an if, for, while, with, try or match block is followed by a blank line.",
        ),
        "C9511": (
            "Package initializer holds more than imports and __all__.",
            "init-implementation",
            "An __init__.py holds only re-export imports and a literal __all__.",
        ),
    }

    def __init__(self, linter: PyLinter) -> None:
        """Create the checker with no module source read yet."""

        super().__init__(linter)

        self.lines: list[str] = []

    def visit_module(self, node: nodes.Module) -> None:
        """Read the module's source lines and report an initializer holding implementation."""

        source = node.stream()

        if source is None:
            return

        with source as stream:
            self.lines = stream.read().decode("utf-8").splitlines()

        if Path(node.file or "").name != "__init__.py":
            return

        for statement in node.body:
            if not is_initializer_statement(statement):
                self.add_message("init-implementation", node=statement)

    def visit_functiondef(self, node: nodes.FunctionDef | nodes.ClassDef) -> None:
        """Report a docstring that the following code touches."""

        if node.doc_node is None or not node.body:
            return

        if node.doc_node.end_lineno is not None and not self.is_blank(node.doc_node.end_lineno):
            self.add_message("missing-blank-after-docstring", node=node.doc_node)

    visit_asyncfunctiondef = visit_functiondef
    visit_classdef = visit_functiondef

    def visit_return(self, node: nodes.Return | nodes.Raise | nodes.Expr) -> None:
        """Report a terminating statement that directly follows other code in its block."""

        if node.previous_sibling() is None or node.lineno is None or self.has_blank_line_above(node.lineno):
            return

        self.add_message("missing-blank-before-exit", node=node)

    visit_raise = visit_return

    def visit_expr(self, node: nodes.Expr) -> None:
        """Report a sys.exit() call that directly follows other code, and a multi-line expression."""

        if isinstance(node.value, nodes.Call) and node.value.func.as_string() == "sys.exit":
            self.visit_return(node)

            return

        self.check_statement_end(node)

    def visit_assign(self, node: nodes.NodeNG) -> None:
        """Report a multi-line simple statement or block that the next statement touches."""

        self.check_statement_end(node)

    visit_annassign = visit_assign
    visit_augassign = visit_assign
    visit_assert = visit_assign
    visit_delete = visit_assign
    visit_import = visit_assign
    visit_importfrom = visit_assign
    visit_if = visit_assign
    visit_for = visit_assign
    visit_asyncfor = visit_assign
    visit_while = visit_assign
    visit_with = visit_assign
    visit_asyncwith = visit_assign
    visit_try = visit_assign
    visit_trystar = visit_assign
    visit_match = visit_assign

    def check_statement_end(self, node: nodes.NodeNG) -> None:
        """Report a function-body block or multi-line statement that the next statement touches."""

        if not isinstance(node.frame(), (nodes.FunctionDef, nodes.AsyncFunctionDef)):
            return

        if (
            node.next_sibling() is None
            or node.end_lineno is None
            or node.lineno is None
            or self.is_blank(node.end_lineno)
        ):
            return

        if isinstance(node, BLOCK_STATEMENTS):
            self.add_message("missing-blank-after-block", node=node)
        elif node.end_lineno > node.lineno and not isinstance(node, DEFINITION_STATEMENTS):
            self.add_message("missing-blank-after-multiline-statement", node=node)

    def is_blank(self, index: int) -> bool:
        """Report whether the zero-based source line at an index is blank or past the end."""

        return index >= len(self.lines) or not self.lines[index].strip()

    def has_blank_line_above(self, lineno: int) -> bool:
        """Report whether a blank line sits above a line once its leading comments are skipped."""

        index = lineno - 2

        while index >= 0 and self.lines[index].strip().startswith("#"):
            index -= 1

        return index < 0 or not self.lines[index].strip()


def is_initializer_statement(statement: nodes.NodeNG) -> bool:
    """Report whether a statement is an import or a literal __all__ declaration."""

    if isinstance(statement, (nodes.Import, nodes.ImportFrom)):
        return True

    if not isinstance(statement, (nodes.Assign, nodes.AnnAssign)):
        return False

    targets = assigned_names(statement)

    return (
        [target.name for target in targets] == ["__all__"]
        and isinstance(statement.value, (nodes.List, nodes.Tuple))
        and all(
            isinstance(element, nodes.Const) and isinstance(element.value, str)
            for element in statement.value.elts
        )
    )


def register(linter: PyLinter) -> None:
    """Register the layout checker with Pylint."""

    linter.register_checker(LayoutChecker(linter))
