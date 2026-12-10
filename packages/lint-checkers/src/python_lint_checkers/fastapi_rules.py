from typing import Final, TypeIs

from astroid import nodes
from pylint.checkers import BaseChecker
from pylint.lint import PyLinter

from python_lint_checkers.syntax import assigned_names

RESPONSE_SUFFIXES: Final[tuple[str, ...]] = ("Response", "Envelope")
ROUTE_METHODS: Final[frozenset[str]] = frozenset(
    {"get", "post", "put", "patch", "delete", "head", "options", "api_route"}
)

ROUTE_METADATA_KEYWORDS: Final[frozenset[str]] = frozenset({"name", "summary", "description"})
ROUTER_FACTORIES: Final[frozenset[str]] = frozenset({"APIRouter", "fastapi.APIRouter"})
ROUTER_SUFFIX: Final[str] = "_router"


class FastApiChecker(BaseChecker):
    """Pylint checker for response construction, route metadata and router declarations."""

    name = "fastapi-rules"
    msgs = {
        "C9527": (
            "Awaited call inside response construction.",
            "awaited-response-argument",
            "A handler awaits its data first and then builds the response from it.",
        ),
        "C9528": (
            "Route decorator passes '%s'.",
            "route-metadata",
            "Route decorators take no name, summary or description; FastAPI reads the handler docstring.",
        ),
        "C9529": (
            "Router '%s' is not named <surface>_router.",
            "router-name",
            "A router is named for the surface it serves, such as invoices_router.",
        ),
        "C9530": (
            "Module declares more than one router.",
            "multiple-routers",
            "A module declares one APIRouter; several surfaces become a package with one module per router.",
        ),
    }

    def visit_call(self, node: nodes.Call) -> None:
        """Report an awaited call passed into a response or envelope constructor."""

        callee = node.func.attrname if isinstance(node.func, nodes.Attribute) else node.func.as_string()

        if not callee.endswith(RESPONSE_SUFFIXES):
            return

        arguments = [*node.args, *(keyword.value for keyword in node.keywords or [])]

        if any(contains_await(argument) for argument in arguments):
            self.add_message("awaited-response-argument", node=node)

    def visit_functiondef(self, node: nodes.FunctionDef) -> None:
        """Report a route decorator that passes name, summary or description."""

        for decorator in node.decorators.nodes if node.decorators else []:
            if not is_route_decorator(decorator):
                continue

            for keyword in decorator.keywords or []:
                if keyword.arg in ROUTE_METADATA_KEYWORDS:
                    self.add_message("route-metadata", node=keyword, args=(keyword.arg,))

    visit_asyncfunctiondef = visit_functiondef

    def visit_module(self, node: nodes.Module) -> None:
        """Report misnamed routers and every router after a module's first."""

        routers = [
            target
            for statement in node.body
            if isinstance(statement, (nodes.Assign, nodes.AnnAssign))
            and isinstance(statement.value, nodes.Call)
            and statement.value.func.as_string() in ROUTER_FACTORIES
            for target in assigned_names(statement)
        ]

        for router in routers:
            if not router.name.endswith(ROUTER_SUFFIX) or router.name == ROUTER_SUFFIX:
                self.add_message("router-name", node=router, args=(router.name,))

        for router in routers[1:]:
            self.add_message("multiple-routers", node=router)


def contains_await(node: nodes.NodeNG) -> bool:
    """Report whether an expression awaits outside any nested function it holds."""

    if isinstance(node, nodes.Await):
        return True

    if isinstance(node, (nodes.Lambda, nodes.FunctionDef)):
        return False

    return any(contains_await(child) for child in node.get_children())


def is_route_decorator(decorator: nodes.NodeNG) -> TypeIs[nodes.Call]:
    """Report whether a decorator registers a route on a router or an app."""

    if not isinstance(decorator, nodes.Call) or not isinstance(decorator.func, nodes.Attribute):
        return False

    receiver = decorator.func.expr.as_string()

    return decorator.func.attrname in ROUTE_METHODS and (receiver.endswith("router") or receiver == "app")


def register(linter: PyLinter) -> None:
    """Register the FastAPI checker with Pylint."""

    linter.register_checker(FastApiChecker(linter))
