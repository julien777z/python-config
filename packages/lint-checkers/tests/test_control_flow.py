import astroid
import pytest
from pylint.testutils import CheckerTestCase

from python_lint_checkers.control_flow import ControlFlowChecker


class TestControlFlowChecker(CheckerTestCase):
    """Test which loops and conditionals the control-flow checker reports."""

    CHECKER_CLASS = ControlFlowChecker

    @pytest.mark.parametrize(
        "source",
        [
            "def find(items):\n    for item in items:\n        use(item)\n        if item:\n"
            "            return item\n",
            "def find(items):\n    for item in items:\n        if item:\n            return item\n"
            "    else:\n        return None\n",
            "async def find(items):\n    for item in items:\n        if await ready(item):\n"
            "            return item\n",
            "def find(items):\n    for item in items:\n        if item:\n            use(item)\n",
            "def pick(value):\n    if value == 1:\n        return 'a'\n\n    return 'b'\n",
            "def pick(value, other):\n    if value == 1:\n        return 'a'\n    if other == 2:\n"
            "        return 'b'\n",
            "def pick(value):\n    if value > 1:\n        return 'a'\n    elif value > 2:\n"
            "        return 'b'\n",
            "def pick(value):\n    if value is None:\n        return 'a'\n    if value == other:\n"
            "        return 'b'\n",
        ],
        ids=[
            "loop-body-does-more",
            "loop-with-else",
            "awaited-condition",
            "no-early-exit",
            "single-guard",
            "guards-on-different-subjects",
            "ordering-comparisons",
            "comparison-with-variable",
        ],
    )
    def test_conforming_source_passes(self, source: str) -> None:
        """Test that control flow the Python rules allow is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source))

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            (
                "def find(items):\n    for item in items:\n        if item.ready:\n            return item\n",
                "find-first-loop",
            ),
            (
                "def find(items):\n    for item in items:\n        if item.ready:\n            break\n",
                "find-first-loop",
            ),
            (
                "def pick(value):\n    if value == 1:\n        return 'a'\n    elif value == 2:\n"
                "        return 'b'\n",
                "if-dispatch",
            ),
            (
                "def pick(shelf):\n    if shelf is Shelf.FICTION:\n        return 'a'\n"
                "    if shelf is Shelf.REFERENCE:\n        return 'b'\n    return None\n",
                "if-dispatch",
            ),
            (
                "def pick(value):\n    if value == 'a':\n        raise ValueError(value)\n\n"
                "    if value == 'b':\n        raise KeyError(value)\n",
                "if-dispatch",
            ),
            (
                "def pick(settings):\n    if settings.ENVIRONMENT == 'prod':\n        return 'a'\n"
                "    elif settings.ENVIRONMENT == 'dev':\n        return 'b'\n",
                "if-dispatch",
            ),
        ],
        ids=[
            "return-first-match",
            "break-on-first-match",
            "elif-chain",
            "enum-guards",
            "raising-guards",
            "setting-subject",
        ],
    )
    def test_nonconforming_source_flags(self, source: str, message: str) -> None:
        """Test that a find-first loop or a dispatch on one subject is reported once."""

        self.walk(astroid.parse(source))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]
