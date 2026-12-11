from typing import Final

from astroid import MANAGER, Instance, nodes
from astroid.exceptions import AstroidBuildingError, InferenceError
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter

from python_lint_checkers.syntax import repository_root

FIELD_FACTORIES: Final[frozenset[str]] = frozenset({"Field", "pydantic.Field"})
DESCRIPTION_ONLY_KEYWORDS: Final[frozenset[str]] = frozenset({"description", "default"})
VALIDATOR_WRAPPERS: Final[frozenset[str]] = frozenset(
    {"BeforeValidator", "AfterValidator", "PlainValidator", "WrapValidator"}
)

PYDANTIC_BASE_MODEL: Final[str] = "pydantic.main.BaseModel"
MODEL_DUMP_ATTRIBUTES: Final[frozenset[str]] = frozenset({"model_dump", "__dict__"})


class PydanticChecker(BaseChecker):
    """Pylint checker for Pydantic field declarations, validators, model bases and model copies."""

    name = "pydantic-rules"
    msgs = {
        "C9523": (
            "Field() only carries a description.",
            "description-only-field",
            "Field() carries a constraint or an alias; a field name says what it holds.",
        ),
        "C9524": (
            "Validator wraps an inline lambda.",
            "lambda-validator",
            "A validator calls a named transformer or a field factory's predicate, never an inline lambda.",
        ),
        "C9525": (
            "Model subclasses pydantic.BaseModel instead of %s.",
            "plain-pydantic-model",
            "Application models subclass the shared base model the shared-model-base option names.",
        ),
        "C9526": (
            "Model built from another model's dumped fields.",
            "model-dump-copy",
            "Owned models convert through a from_<source> classmethod, a merged model or a nested field.",
        ),
    }

    options = (
        (
            "shared-model-base",
            {
                "default": "",
                "type": "string",
                "metavar": "<qualified name>",
                "help": "Qualified name of the shared base model application models subclass; "
                "empty turns plain-pydantic-model off.",
            },
        ),
        (
            "shared-model-exempt-roots",
            {
                "default": (),
                "type": "csv",
                "metavar": "<directories>",
                "help": "Top-level repository directories whose models keep pydantic's base.",
            },
        ),
    )

    shared_dependencies: frozenset[str] = frozenset()

    def open(self) -> None:
        """Collect the shared base model's run-time dependencies afresh for each Pylint run."""

        shared_base: str = self.linter.config.shared_model_base

        self.shared_dependencies = (
            shared_model_dependencies(shared_base.rsplit(".", 1)[0]) if shared_base else frozenset()
        )

    def visit_call(self, node: nodes.Call) -> None:
        """Report description-only fields, lambda validators and models built from a dump."""

        callee = node.func.as_string()

        if callee in FIELD_FACTORIES and is_description_only(node):
            self.add_message("description-only-field", node=node)

        if callee.rsplit(".", 1)[-1] in VALIDATOR_WRAPPERS and any(
            isinstance(argument, nodes.Lambda) for argument in node.args
        ):
            self.add_message("lambda-validator", node=node)

        if is_model_dump_copy(node):
            self.add_message("model-dump-copy", node=node)

    def visit_classdef(self, node: nodes.ClassDef) -> None:
        """Report an application model declared directly on pydantic's BaseModel."""

        shared_base: str = self.linter.config.shared_model_base
        exempt_roots: tuple[str, ...] = tuple(self.linter.config.shared_model_exempt_roots)
        module = node.root()

        if not shared_base or repository_root(module) in exempt_roots:
            return

        if module.name in self.shared_dependencies:
            return

        if any(
            isinstance(base, nodes.NodeNG) and infers_class(base, PYDANTIC_BASE_MODEL) for base in node.bases
        ):
            self.add_message("plain-pydantic-model", node=node, args=(shared_base,))


def shared_model_dependencies(shared_module: str) -> frozenset[str]:
    """Collect the shared base model's module and the modules of its package it imports at run time."""

    shared_package = shared_module.split(".", 1)[0]
    pending = [shared_module]
    collected: set[str] = set()

    while pending:
        module_name = pending.pop()

        if module_name in collected:
            continue

        collected.add(module_name)

        try:
            module = MANAGER.ast_from_module_name(module_name)
        except AstroidBuildingError:
            continue

        pending.extend(runtime_imports(module, shared_package))

    return frozenset(collected)


def runtime_imports(module: nodes.Module, package: str) -> list[str]:
    """List the modules of a package a module imports at module scope outside TYPE_CHECKING."""

    imported: list[str] = []

    for statement in module.body:
        if (
            isinstance(statement, nodes.ImportFrom)
            and statement.modname is not None
            and is_within_package(statement.modname, package)
        ):
            imported.extend(imported_from(statement.modname, name) for name, _ in statement.names)
        elif isinstance(statement, nodes.Import):
            imported.extend(name for name, _ in statement.names if is_within_package(name, package))

    return imported


def imported_from(package: str, name: str) -> str:
    """Name the module a from-import of a name depends on: its submodule, else the package defining it."""

    try:
        MANAGER.ast_from_module_name(f"{package}.{name}")
    except AstroidBuildingError:
        return package

    return f"{package}.{name}"


def is_within_package(module_name: str, package: str) -> bool:
    """Report whether a module name is a package or one of its submodules."""

    return module_name == package or module_name.startswith(f"{package}.")


def is_description_only(node: nodes.Call) -> bool:
    """Report whether a Field() call carries a description and at most a default."""

    keywords = {keyword.arg for keyword in node.keywords or []}

    return "description" in keywords and keywords <= DESCRIPTION_ONLY_KEYWORDS and len(node.args) <= 1


def is_model_dump_copy(node: nodes.Call) -> bool:
    """Report whether a call builds a model from another model's model_dump() or __dict__."""

    if isinstance(node.func, nodes.Attribute) and node.func.attrname == "model_validate":
        return (
            bool(node.args)
            and is_dumped_owned_model(node.args[0])
            and infers_owned_model_class(node.func.expr)
        )

    return any(
        keyword.arg is None and is_dumped_owned_model(keyword.value) for keyword in node.keywords or []
    ) and infers_owned_model_class(node.func)


def is_dumped_owned_model(node: nodes.NodeNG) -> bool:
    """Report whether an expression dumps a model this repository owns through model_dump() or __dict__."""

    if isinstance(node, nodes.Call):
        node = node.func

    if not isinstance(node, nodes.Attribute) or node.attrname not in MODEL_DUMP_ATTRIBUTES:
        return False

    try:
        sources = [value for value in node.expr.infer() if isinstance(value, nodes.ClassDef | Instance)]
    except InferenceError:
        return True

    return all(is_owned(source) for source in sources)


def infers_owned_model_class(node: nodes.NodeNG) -> bool:
    """Report whether an expression resolves to a Pydantic model class this repository declares."""

    try:
        inferred = list(node.infer())
    except InferenceError:
        return False

    return any(
        isinstance(value, nodes.ClassDef)
        and is_owned(value)
        and any(ancestor.qname() == PYDANTIC_BASE_MODEL for ancestor in value.ancestors())
        for value in inferred
    )


def is_owned(declaration: nodes.ClassDef | Instance) -> bool:
    """Report whether a declaration belongs to this repository."""

    return repository_root(declaration.root()) is not None


def infers_class(node: nodes.NodeNG, qualified_name: str) -> bool:
    """Report whether an expression resolves to the class with a qualified name."""

    try:
        return any(
            isinstance(value, nodes.ClassDef) and value.qname() == qualified_name for value in node.infer()
        )
    except InferenceError:
        return False


def register(linter: PyLinter) -> None:
    """Register the Pydantic checker with Pylint."""

    linter.register_checker(PydanticChecker(linter))
