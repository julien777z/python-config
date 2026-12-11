import astroid
import pytest
from pylint.testutils import CheckerTestCase

from python_lint_checkers.fastapi_rules import FastApiChecker


class TestFastApiChecker(CheckerTestCase):
    """Test which responses, route decorators and routers the FastAPI checker reports."""

    CHECKER_CLASS = FastApiChecker

    @pytest.mark.parametrize(
        "source",
        [
            "async def show():\n    data = await load()\n\n    return ApiEnvelope(data=data)\n",
            "async def show():\n    return SuccessResponse(handler=lambda: None)\n",
            "@invoices_router.get('/invoices')\nasync def list_invoices():\n    return 1\n",
            "@invoices_router.get('/invoices', response_model=Page)\nasync def list_invoices():\n"
            "    return 1\n",
            "from fastapi import APIRouter\n\ninvoices_router = APIRouter(prefix='/invoices')\n",
            "async def show():\n    return build_response(data=await load())\n",
        ],
        ids=[
            "awaited-before-response",
            "lambda-inside-response",
            "bare-route",
            "route-with-response-model",
            "surface-router",
            "non-response-callee",
        ],
    )
    def test_conforming_source_passes(self, source: str) -> None:
        """Test that source following the FastAPI rules is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source))

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            ("async def show():\n    return ApiEnvelope(data=await load())\n", "awaited-response-argument"),
            ("async def show():\n    return SuccessResponse([await load()])\n", "awaited-response-argument"),
            (
                "@invoices_router.get('/invoices', summary='List')\nasync def list_invoices():\n"
                "    return 1\n",
                "route-metadata",
            ),
            ("@app.post('/x', name='x')\nasync def create_x():\n    return 1\n", "route-metadata"),
            ("from fastapi import APIRouter\n\nrouter = APIRouter()\n", "router-name"),
            (
                "from fastapi import APIRouter\n\ninvoices_router = APIRouter()\n"
                "reports_router = APIRouter()\n",
                "multiple-routers",
            ),
        ],
        ids=[
            "awaited-keyword",
            "awaited-inside-list",
            "route-summary",
            "app-route-name",
            "unnamed-router",
            "two-routers",
        ],
    )
    def test_nonconforming_source_flags(self, source: str, message: str) -> None:
        """Test that source breaking a FastAPI rule is reported once."""

        self.walk(astroid.parse(source))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]
