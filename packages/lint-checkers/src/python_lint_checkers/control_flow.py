from typing import Final, TypeIs

from astroid import nodes
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter

from python_lint_checkers.syntax import is_enum_member

DISPATCH_OPERATORS: Final[frozenset[str]] = frozenset({"==", "is"})
MIN_DISPATCH_VALUES: Final[int] = 2


class ControlFlowChecker(BaseChecker):
    """Pylint checker for find-first loops and conditional dispatch on one subject."""

    name = "control-flow"
    msgs = {
        "C9518": (
            "Find-first loop instead of next() over a generator expression.",
            "find-first-loop",
            "A for loop whose body is one if that returns or breaks is next() over a generator expression.",
        ),
        "C9519": (
            "Conditionals dispatch on '%s' instead of a match statement.",
            "if-dispatch",
            "Conditionals testing one subject against several literal or enum values are a match statement.",
        ),
    }

    def visit_for(self, node: nodes.For) -> None:
        """Report a for loop whose whole body returns or breaks on the first matching item."""

        if node.orelse or len(node.body) != 1:
            return

        condition = node.body[0]

        if not isinstance(condition, nodes.If) or condition.orelse or len(condition.body) != 1:
            return

        exit_statement = condition.body[0]

        if not isinstance(exit_statement, (nodes.Return, nodes.Break)):
            return

        if any(next(part.nodes_of_class(nodes.Await), None) for part in (condition.test, exit_statement)):
            return

        self.add_message("find-first-loop", node=node)

    def visit_if(self, node: nodes.If) -> None:
        """Report an if/elif chain or a run of guard ifs that compare one subject with several values."""

        if is_elif(node):
            return

        chain_subjects = [dispatch_subject(branch.test) for branch in elif_chain(node)]

        if len(chain_subjects) >= MIN_DISPATCH_VALUES and is_single_subject(chain_subjects):
            self.add_message("if-dispatch", node=node, args=(chain_subjects[0],))

            return

        previous = node.previous_sibling()

        if previous is not None and is_guard_on(previous, dispatch_subject(node.test)):
            return

        guards: list[nodes.NodeNG] = [node]
        sibling = node.next_sibling()

        while sibling is not None and is_guard_on(sibling, dispatch_subject(node.test)):
            guards.append(sibling)
            sibling = sibling.next_sibling()

        if is_guard(node) and dispatch_subject(node.test) is not None and len(guards) >= MIN_DISPATCH_VALUES:
            self.add_message("if-dispatch", node=node, args=(dispatch_subject(node.test),))


def is_elif(node: nodes.If) -> bool:
    """Report whether an if node is the elif branch of another if."""

    return isinstance(node.parent, nodes.If) and node.parent.orelse == [node]


def elif_chain(node: nodes.If) -> list[nodes.If]:
    """List the if node and every elif branch chained under it."""

    chain = [node]

    while len(chain[-1].orelse) == 1 and isinstance(chain[-1].orelse[0], nodes.If):
        chain.append(chain[-1].orelse[0])

    return chain


def is_single_subject(subjects: list[str | None]) -> bool:
    """Report whether every test in a chain compares the same subject."""

    return subjects[0] is not None and all(subject == subjects[0] for subject in subjects)


def is_guard(node: nodes.NodeNG) -> TypeIs[nodes.If]:
    """Report whether a statement is an if without else whose body ends by returning or raising."""

    return (
        isinstance(node, nodes.If)
        and not node.orelse
        and isinstance(node.body[-1], (nodes.Return, nodes.Raise))
    )


def is_guard_on(node: nodes.NodeNG, subject: str | None) -> bool:
    """Report whether a statement is a guard comparing a given subject with one value."""

    return subject is not None and is_guard(node) and dispatch_subject(node.test) == subject


def dispatch_subject(test: nodes.NodeNG) -> str | None:
    """Return the subject a test compares with one literal or enum value by == or is."""

    if not isinstance(test, nodes.Compare) or len(test.ops) != 1:
        return None

    operator, right = test.ops[0]

    if operator not in DISPATCH_OPERATORS:
        return None

    if is_dispatch_value(right) and not is_dispatch_value(test.left):
        return test.left.as_string()

    if is_dispatch_value(test.left) and not is_dispatch_value(right):
        return right.as_string()

    return None


def is_dispatch_value(node: nodes.NodeNG) -> bool:
    """Report whether an expression is a literal or an enum member a case pattern can name."""

    if isinstance(node, nodes.Const):
        return True

    return is_enum_member(node)


def register(linter: PyLinter) -> None:
    """Register the control-flow checker with Pylint."""

    linter.register_checker(ControlFlowChecker(linter))
