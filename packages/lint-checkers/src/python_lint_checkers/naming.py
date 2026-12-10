from pathlib import Path
from typing import Final

from astroid import nodes
from pylint.checkers import BaseChecker
from pylint.checkers.utils import has_known_bases
from pylint.lint import PyLinter

from python_lint_checkers.syntax import assigned_names, is_final

TYPED_DICT_SUFFIX: Final[str] = "TypedDict"
LOGGER_FACTORIES: Final[frozenset[str]] = frozenset({"logging.getLogger", "getLogger"})


class NamingChecker(BaseChecker):
    """Pylint checker for underscore names, module loggers and TypedDict-suffixed names."""

    name = "naming"
    msgs = {
        "C9512": (
            "Name '%s' starts with an underscore outside a nested definition.",
            "leading-underscore-name",
            "Only functions nested in functions and classes nested in classes start with an underscore.",
        ),
        "C9513": (
            "Module logger is not declared as logger = logging.getLogger(__name__).",
            "logger-name",
            "A module logger is named logger, takes __name__ and is not annotated Final.",
        ),
        "C9514": (
            "Name '%s' carries a TypedDict suffix.",
            "typed-dict-suffix",
            "A TypedDict is named for the shape it holds; an SDK's model class is passed over its twin.",
        ),
    }

    def visit_module(self, node: nodes.Module) -> None:
        """Report an underscore module file name and underscore module-level definitions."""

        if is_private_name(Path(node.file or "").stem):
            self.add_message("leading-underscore-name", node=node, args=(Path(node.file or "").name,))

        for statement in node.body:
            for name, name_node in defined_names(statement):
                if is_private_name(name):
                    self.add_message("leading-underscore-name", node=name_node, args=(name,))

            self.check_logger(statement)

    def visit_functiondef(self, node: nodes.FunctionDef) -> None:
        """Report an underscore method that does not override an ancestor's method."""

        if not isinstance(node.parent, nodes.ClassDef) or not is_private_name(node.name):
            return

        if overrides_ancestor(node.parent, node.name):
            return

        self.add_message("leading-underscore-name", node=node, args=(node.name,))

    visit_asyncfunctiondef = visit_functiondef

    def visit_classdef(self, node: nodes.ClassDef) -> None:
        """Report a class named with a TypedDict suffix."""

        if has_typed_dict_suffix(node.name):
            self.add_message("typed-dict-suffix", node=node, args=(node.name,))

    def visit_name(self, node: nodes.Name) -> None:
        """Report a reference to a TypedDict-suffixed name."""

        if has_typed_dict_suffix(node.name):
            self.add_message("typed-dict-suffix", node=node, args=(node.name,))

    def visit_attribute(self, node: nodes.Attribute) -> None:
        """Report an attribute access naming a TypedDict-suffixed name."""

        if has_typed_dict_suffix(node.attrname):
            self.add_message("typed-dict-suffix", node=node, args=(node.attrname,))

    def visit_importfrom(self, node: nodes.ImportFrom) -> None:
        """Report an import of a TypedDict-suffixed name."""

        for name, _ in node.names:
            if has_typed_dict_suffix(name):
                self.add_message("typed-dict-suffix", node=node, args=(name,))

    def check_logger(self, statement: nodes.NodeNG) -> None:
        """Report a module-level logger declared other than as logger = logging.getLogger(__name__)."""

        if not isinstance(statement, (nodes.Assign, nodes.AnnAssign)):
            return

        if (
            not isinstance(statement.value, nodes.Call)
            or statement.value.func.as_string() not in LOGGER_FACTORIES
        ):
            return

        targets = assigned_names(statement)

        if not targets:
            return

        target = targets[0]

        takes_module_name = [argument.as_string() for argument in statement.value.args] == ["__name__"]

        if (
            (isinstance(statement, nodes.AnnAssign) and is_final(statement.annotation))
            or target.name.isupper()
            or (takes_module_name and target.name != "logger")
        ):
            self.add_message("logger-name", node=statement)


def defined_names(statement: nodes.NodeNG) -> list[tuple[str, nodes.NodeNG]]:
    """List the names a module-level statement defines with the node that defines each."""

    if isinstance(statement, (nodes.FunctionDef, nodes.AsyncFunctionDef, nodes.ClassDef)):
        return [(statement.name, statement)]

    if isinstance(statement, nodes.Assign):
        return [
            (target.name, target)
            for assigned in statement.targets
            for target in assigned.nodes_of_class(nodes.AssignName)
        ]

    if isinstance(statement, nodes.AnnAssign) and isinstance(statement.target, nodes.AssignName):
        return [(statement.target.name, statement.target)]

    if isinstance(statement, nodes.TypeAlias):
        return [(statement.name.name, statement.name)]

    return []


def is_private_name(name: str) -> bool:
    """Report whether a name carries a leading underscore that is neither a dunder nor a sunder."""

    if name == "_" or not name.startswith("_"):
        return False

    return not name.endswith("_")


def overrides_ancestor(class_node: nodes.ClassDef, name: str) -> bool:
    """Report whether an ancestor of a class, or one that cannot be resolved, may define a name."""

    if not has_known_bases(class_node):
        return True

    return any(name in ancestor.locals for ancestor in class_node.ancestors())


def has_typed_dict_suffix(name: str) -> bool:
    """Report whether a name ends with the TypedDict suffix without being TypedDict itself."""

    return name.endswith(TYPED_DICT_SUFFIX) and name != TYPED_DICT_SUFFIX


def register(linter: PyLinter) -> None:
    """Register the naming checker with Pylint."""

    linter.register_checker(NamingChecker(linter))
