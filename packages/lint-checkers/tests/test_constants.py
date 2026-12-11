import astroid
import pytest
from pylint.testutils import CheckerTestCase

from python_lint_checkers.constants import ConstantChecker


class TestConstantChecker(CheckerTestCase):
    """Test which patterns, statuses and constants the constants checker reports."""

    CHECKER_CLASS = ConstantChecker

    @pytest.mark.parametrize(
        "source",
        [
            "import re\nfrom typing import Final\n\nPATTERN: Final = re.compile('a+')\n",
            "import re\n\ndef find(pattern, text):\n    return re.search(pattern, text)\n",
            "from http import HTTPStatus\n\nraise_error(status_code=HTTPStatus.NOT_FOUND)\n",
            "call(status_code=7)\n",
            "assert response.status_code == HTTPStatus.OK\n",
            "assert response.count == 200\n",
            "from typing import Final\n\nLIMIT: Final[int] = 3\n",
            "from contextvars import ContextVar\n\nCURRENT_USER = ContextVar('current_user')\n",
            "limit = 3\n",
            "def load():\n    LIMIT = 3\n    return LIMIT\n",
        ],
        ids=[
            "module-compiled-pattern",
            "variable-pattern",
            "http-status-member",
            "integer-outside-status-range",
            "status-code-against-member",
            "other-attribute-against-integer",
            "final-constant",
            "runtime-collaborator",
            "lower-case-name",
            "function-local",
        ],
    )
    def test_conforming_source_passes(self, source: str) -> None:
        """Test that source following the constant rules is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source))

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            ("import re\n\nre.sub('a+', 'b', text)\n", "uncompiled-regex"),
            ("import re\n\ndef find(text):\n    return re.fullmatch(r'\\d+', text)\n", "uncompiled-regex"),
            ("import re\n\ndef find(text):\n    return re.compile('a').match(text)\n", "uncompiled-regex"),
            ("raise_error(status_code=404)\n", "http-status-literal"),
            ("Response(status=201)\n", "http-status-literal"),
            ("assert response.status_code == 200\n", "http-status-literal"),
            ("httpx.Response(404, json={})\n", "http-status-literal"),
            ("LIMIT = 3\n", "constant-without-final"),
            ("NAMES: tuple[str, ...] = ('a',)\n", "constant-without-final"),
            ("from pathlib import Path\n\nDEFAULT_ROOT = Path('/srv')\n", "constant-without-final"),
        ],
        ids=[
            "module-level-sub",
            "function-fullmatch",
            "function-compile",
            "status-code-keyword",
            "status-keyword",
            "status-code-comparison",
            "positional-response-status",
            "bare-constant",
            "annotated-without-final",
            "class-built-constant",
        ],
    )
    def test_nonconforming_source_flags(self, source: str, message: str) -> None:
        """Test that source breaking a constant rule is reported once."""

        self.walk(astroid.parse(source))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]
