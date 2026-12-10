from astroid import nodes
from astroid.exceptions import InferenceError
from astroid.util import UninferableBase
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter

from python_lint_checkers.syntax import FINAL_ANNOTATIONS, repository_root


class TypingChecker(BaseChecker):
    """Pylint checker for string enum bases, classmethod return types and TypedDict construction."""

    name = "typing-rules"
    msgs = {
        "C9515": (
            "String enum subclasses StrEnum instead of %s.",
            "str-enum-base",
            "Application string enums subclass the shared enum base the shared-enum-base option names.",
        ),
        "C9516": (
            "Classmethod returning its own class is annotated with the class name instead of Self.",
            "classmethod-self-return",
            "A classmethod that returns a new instance of its own class is typed as Self.",
        ),
        "C9517": (
            "TypedDict built from a dict literal.",
            "typed-dict-literal",
            "A TypedDict value is built by calling its constructor with keyword arguments.",
        ),
    }

    options = (
        (
            "shared-enum-base",
            {
                "default": "",
                "type": "string",
                "metavar": "<qualified name>",
                "help": "Qualified name of the shared enum base application string enums subclass; "
                "empty turns str-enum-base off.",
            },
        ),
        (
            "shared-enum-exempt-roots",
            {
                "default": (),
                "type": "csv",
                "metavar": "<directories>",
                "help": "Top-level repository directories whose string enums keep StrEnum.",
            },
        ),
    )

    def visit_classdef(self, node: nodes.ClassDef) -> None:
        """Report an application string enum declared on StrEnum."""

        shared_base: str = self.linter.config.shared_enum_base
        exempt_roots: tuple[str, ...] = tuple(self.linter.config.shared_enum_exempt_roots)

        if not shared_base or node.qname() == shared_base or repository_root(node.root()) in exempt_roots:
            return

        if any(base.as_string() in ("StrEnum", "enum.StrEnum") for base in node.bases):
            self.add_message("str-enum-base", node=node, args=(shared_base,))

    def visit_functiondef(self, node: nodes.FunctionDef) -> None:
        """Report a classmethod building its own class whose return annotation names that class."""

        if not isinstance(node.parent, nodes.ClassDef) or node.returns is None:
            return

        if "builtins.classmethod" not in node.decoratornames() or is_enum(node.parent):
            return

        if node.parent.name in annotation_names(node.returns):
            self.add_message("classmethod-self-return", node=node.returns)

    visit_asyncfunctiondef = visit_functiondef

    def visit_annassign(self, node: nodes.AnnAssign) -> None:
        """Report a dict literal annotated as a TypedDict."""

        if isinstance(node.value, nodes.Dict) and infers_typed_dict(node.annotation):
            self.add_message("typed-dict-literal", node=node.value)

    def visit_return(self, node: nodes.Return) -> None:
        """Report a dict literal returned where the function declares a TypedDict."""

        function = node.frame()

        if not isinstance(node.value, nodes.Dict) or not isinstance(function, nodes.FunctionDef):
            return

        if function.returns is not None and infers_typed_dict(function.returns):
            self.add_message("typed-dict-literal", node=node.value)


def annotation_names(annotation: nodes.NodeNG) -> set[str]:
    """Collect the class names an annotation and the members of its unions spell."""

    if isinstance(annotation, nodes.BinOp) and annotation.op == "|":
        return annotation_names(annotation.left) | annotation_names(annotation.right)

    if isinstance(annotation, nodes.Name):
        return {annotation.name}

    if isinstance(annotation, nodes.Const) and isinstance(annotation.value, str):
        return {member.strip() for member in annotation.value.split("|")}

    return set()


def is_enum(class_node: nodes.ClassDef) -> bool:
    """Report whether a class is an enum, whose classmethods return existing members."""

    return any(ancestor.qname() == "enum.Enum" for ancestor in class_node.ancestors())


def infers_typed_dict(annotation: nodes.NodeNG) -> bool:
    """Report whether an annotation, inside Final or a union, resolves to a TypedDict class."""

    if isinstance(annotation, nodes.Subscript) and annotation.value.as_string() in FINAL_ANNOTATIONS:
        return infers_typed_dict(annotation.slice)

    if isinstance(annotation, nodes.BinOp) and annotation.op == "|":
        return infers_typed_dict(annotation.left) or infers_typed_dict(annotation.right)

    try:
        inferred = [value for value in annotation.infer() if not isinstance(value, UninferableBase)]
    except InferenceError:
        return False

    return any(isinstance(value, nodes.ClassDef) and is_typed_dict(value) for value in inferred)


def is_typed_dict(class_node: nodes.ClassDef) -> bool:
    """Report whether a class derives from TypedDict."""

    return any(ancestor.name == "TypedDict" for ancestor in class_node.ancestors())


def register(linter: PyLinter) -> None:
    """Register the typing checker with Pylint."""

    linter.register_checker(TypingChecker(linter))
