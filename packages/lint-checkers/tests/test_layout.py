import astroid
import pytest
from pylint.testutils import CheckerTestCase

from python_lint_checkers.layout import LayoutChecker


class TestLayoutChecker(CheckerTestCase):
    """Test which blank-line and initializer layouts the layout checker reports."""

    CHECKER_CLASS = LayoutChecker

    @pytest.mark.parametrize(
        ("source", "path"),
        [
            ("def load():\n    return 1\n", "module.py"),
            ("def load():\n    value = 1\n\n    return value\n", "module.py"),
            ("def load():\n    value = 1\n    # A provider quirk.\n\n    return value\n", "module.py"),
            ("def load():\n    value = 1\n\n    # A provider quirk.\n    return value\n", "module.py"),
            ("def load():\n    if ready:\n        return 1\n\n    return 2\n", "module.py"),
            ('def load():\n    """Load."""\n\n    return 1\n', "module.py"),
            ("def load():\n    value = call(\n        1,\n    )\n\n    return value\n", "module.py"),
            ("def load():\n    for item in items:\n        use(item)\n\n    done()\n", "module.py"),
            ("def load():\n    use(1)\n    use(2)\n", "module.py"),
            ("TABLE = {\n    1: 2,\n}\nOTHER = 3\n", "module.py"),
            ("def load():\n    if ready:\n        use(1)\n    else:\n        use(2)\n", "module.py"),
            ("from .names import name\n\n__all__ = ['name']\n", "package/__init__.py"),
            ("from typing import Final\n\n__all__: Final[list[str]] = ['name']\n", "package/__init__.py"),
            ("import sys\n\ndef load():\n    use()\n\n    sys.exit(1)\n", "module.py"),
        ],
        ids=[
            "first-statement-return",
            "blank-before-return",
            "comment-between-blank-and-return",
            "comment-directly-above-return",
            "return-first-in-nested-block",
            "blank-after-docstring",
            "blank-after-multi-line-call",
            "blank-after-loop",
            "single-line-statements",
            "module-constant-table",
            "if-else-ending-function",
            "initializer-with-all",
            "initializer-with-final-all",
            "blank-before-sys-exit",
        ],
    )
    def test_laid_out_source_passes(self, source: str, path: str) -> None:
        """Test that source laid out as the Python rules require is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source, path=path))

    @pytest.mark.parametrize(
        ("source", "path", "message"),
        [
            ("def load():\n    value = 1\n    return value\n", "module.py", "missing-blank-before-exit"),
            (
                "def load():\n    value = 1\n    raise ValueError(value)\n",
                "module.py",
                "missing-blank-before-exit",
            ),
            (
                "import sys\n\ndef load():\n    use()\n    sys.exit(1)\n",
                "module.py",
                "missing-blank-before-exit",
            ),
            (
                "def load():\n    value = 1\n    # A provider quirk.\n    return value\n",
                "module.py",
                "missing-blank-before-exit",
            ),
            ('def load():\n    """Load."""\n    use()\n', "module.py", "missing-blank-after-docstring"),
            (
                "def load():\n    value = call(\n        1,\n    )\n    use(value)\n",
                "module.py",
                "missing-blank-after-multiline-statement",
            ),
            (
                "def load():\n    for item in items:\n        use(item)\n    done()\n",
                "module.py",
                "missing-blank-after-block",
            ),
            (
                "def load():\n    with lock:\n        use()\n    done()\n",
                "module.py",
                "missing-blank-after-block",
            ),
            ("import os\n\nVALUE = os.sep\n", "package/__init__.py", "init-implementation"),
        ],
        ids=[
            "return-after-code",
            "raise-after-code",
            "sys-exit-after-code",
            "return-after-comment-after-code",
            "code-after-docstring",
            "code-after-multi-line-call",
            "code-after-loop",
            "code-after-with",
            "initializer-assignment",
        ],
    )
    def test_crowded_source_flags(self, source: str, path: str, message: str) -> None:
        """Test that a missing blank line or an initializer holding code is reported once."""

        self.walk(astroid.parse(source, path=path))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]
