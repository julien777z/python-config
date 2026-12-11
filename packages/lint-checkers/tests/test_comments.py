import io
import tokenize

import pytest
from pylint.testutils import CheckerTestCase

from python_lint_checkers.comments import CommentChecker


class TestCommentChecker(CheckerTestCase):
    """Test which comments the comment checker reports."""

    CHECKER_CLASS = CommentChecker

    @pytest.mark.parametrize(
        "source",
        [
            "import os\n",
            "#!/usr/bin/env python3\nimport os\n",
            "import os\n\n# A provider quirk.\nvalue = 1\n",
            "import os\n\n# A provider quirk\n# on two lines.\nvalue = 1\n",
            "try:\n    run()\nexcept Exception:  # pylint: disable=broad-exception-caught\n    pass\n",
            "import os\n\nvalue = 1  # A trailing remark.\n",
            "import os\n\n# First remark.\n\n# Second remark.\n\n# Third remark.\nvalue = 1\n",
        ],
        ids=[
            "no-comment",
            "shebang",
            "one-line-comment",
            "two-line-comment",
            "broad-catch-disable",
            "trailing-comment",
            "separated-comments",
        ],
    )
    def test_allowed_passes(self, source: str) -> None:
        """Test that a comment the Python rules allow is not reported."""

        with self.assertNoMessages():
            self.checker.process_tokens(list(tokenize.generate_tokens(io.StringIO(source).readline)))

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            ("import os  # noqa: F401\n", "inline-suppression"),
            ("value: int = 'x'  # type: ignore[assignment]\n", "inline-suppression"),
            ("value: int = 'x'  # pyright: ignore[reportAssignmentType]\n", "inline-suppression"),
            ("import os  # pylint: disable=unused-import\n", "inline-suppression"),
            ("import os  # pylint: disable=broad-exception-caught,unused-import\n", "inline-suppression"),
            ("import os\n\n# ---------\nvalue = 1\n", "decorative-comment"),
            ("import os\n\n# First.\n# Second.\n# Third.\nvalue = 1\n", "comment-too-long"),
            ("# A leading remark.\nimport os\n", "comment-before-code"),
        ],
        ids=[
            "noqa",
            "type-ignore",
            "pyright-ignore",
            "pylint-disable",
            "pylint-disable-beyond-broad-catch",
            "separator",
            "three-line-block",
            "comment-above-imports",
        ],
    )
    def test_disallowed_flags(self, source: str, message: str) -> None:
        """Test that a comment the Python rules forbid is reported once."""

        self.checker.process_tokens(list(tokenize.generate_tokens(io.StringIO(source).readline)))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]
