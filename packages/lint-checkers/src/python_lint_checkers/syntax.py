from pathlib import Path
from typing import Final

from astroid import nodes

FINAL_ANNOTATIONS: Final[frozenset[str]] = frozenset({"Final", "typing.Final"})
DEPENDENCY_DIRECTORIES: Final[frozenset[str]] = frozenset({".venv", "site-packages"})


def repository_root(module: nodes.Module) -> str | None:
    """Return the top-level repository directory holding a module, or None outside it or in a dependency."""

    if module.file is None:
        return None

    path = Path(module.file).resolve()
    root = Path.cwd().resolve()

    if not path.is_relative_to(root):
        return None

    parts = path.relative_to(root).parts

    return None if DEPENDENCY_DIRECTORIES & set(parts) else parts[0]


def is_final(annotation: nodes.NodeNG) -> bool:
    """Report whether an annotation is Final or Final[T]."""

    base = annotation.value if isinstance(annotation, nodes.Subscript) else annotation

    return base.as_string() in FINAL_ANNOTATIONS


def is_enum_member(node: nodes.NodeNG) -> bool:
    """Report whether an expression names an upper-case member of a CapWords class, as enum members read."""

    if not isinstance(node, nodes.Attribute) or not node.attrname.isupper():
        return False

    receiver = node.expr.as_string().rsplit(".", 1)[-1]

    return receiver[:1].isupper() and not receiver.isupper()


def assigned_names(statement: nodes.NodeNG) -> list[nodes.AssignName]:
    """List the plain names an assignment statement binds directly."""

    if isinstance(statement, nodes.Assign):
        return [target for target in statement.targets if isinstance(target, nodes.AssignName)]

    if isinstance(statement, nodes.AnnAssign) and isinstance(statement.target, nodes.AssignName):
        return [statement.target]

    return []
