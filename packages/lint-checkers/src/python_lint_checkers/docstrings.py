from astroid import nodes
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter


class DocstringChecker(BaseChecker):
    """Pylint checker that keeps docstrings to one line and modules free of them."""

    name = "docstring-shape"
    msgs = {
        "C9501": (
            "Docstring spans more than one line.",
            "docstring-too-long",
            "A function, method or class docstring is a single line naming what the symbol is or does.",
        ),
        "C9502": (
            "Module has a docstring.",
            "module-docstring",
            "Python files never start with a module docstring.",
        ),
    }

    def visit_module(self, node: nodes.Module) -> None:
        """Report a module that carries a docstring."""

        if node.doc_node is not None:
            self.add_message("module-docstring", node=node.doc_node)

    def visit_functiondef(self, node: nodes.FunctionDef | nodes.ClassDef) -> None:
        """Report a function, method or class whose docstring spans more than one line."""

        if node.doc_node is None or "\n" not in node.doc_node.value.strip():
            return

        self.add_message("docstring-too-long", node=node)

    visit_asyncfunctiondef = visit_functiondef
    visit_classdef = visit_functiondef


def register(linter: PyLinter) -> None:
    """Register the docstring checker with Pylint."""

    linter.register_checker(DocstringChecker(linter))
