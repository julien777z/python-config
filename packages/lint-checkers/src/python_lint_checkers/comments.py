import re
import tokenize
from typing import Final

from pylint.checkers import BaseTokenChecker
from pylint.lint import PyLinter

SUPPRESSION_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\bnoqa\b|\btype:\s*ignore\b|\bpyright:\s*ignore\b"
    r"|\bpylint:\s*disable(?:-next)?\s*=\s*(?P<pylint_messages>[\w\s,-]*)"
)

ALLOWED_SUPPRESSIONS: Final[frozenset[str]] = frozenset({"broad-exception-caught", "W0718"})
SEPARATOR_PATTERN: Final[re.Pattern[str]] = re.compile(r"([-=*#~_+/])\1{3,}")
MAX_COMMENT_LINES: Final[int] = 2
LAYOUT_TOKENS: Final[frozenset[int]] = frozenset(
    {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.ENCODING}
)


class CommentChecker(BaseTokenChecker):
    """Pylint checker for inline suppressions and the comments the Python rules allow."""

    name = "comment-shape"
    msgs = {
        "C9503": (
            "Inline suppression comment.",
            "inline-suppression",
            "Fix what the checker reports instead of suppressing it; only a broad-exception-caught disable "
            "on an outermost catch-all is allowed.",
        ),
        "C9504": (
            "Decorative separator comment.",
            "decorative-comment",
            "Comments never carry separator rules such as '# -----'.",
        ),
        "C9505": (
            "Comment runs longer than two lines.",
            "comment-too-long",
            "A comment names a third-party quirk in one or two lines.",
        ),
        "C9506": (
            "Comment before the first statement of the file.",
            "comment-before-code",
            "A Python file begins with its imports, with no comment above them apart from a shebang.",
        ),
    }

    def process_tokens(self, tokens: list[tokenize.TokenInfo]) -> None:
        """Report the suppression, separator, long and leading comments among a module's tokens."""

        comment_run: list[tokenize.TokenInfo] = []
        reached_code = False

        for token in tokens:
            if token.type != tokenize.COMMENT:
                if token.type not in LAYOUT_TOKENS:
                    reached_code = True

                if token.type not in (tokenize.NL, tokenize.NEWLINE):
                    self.report_comment_run(comment_run)
                    comment_run = []

                continue

            self.check_comment(token)

            if not reached_code and not (token.start[0] == 1 and token.string.startswith("#!")):
                self.add_message("comment-before-code", line=token.start[0])

            if token.line.strip().startswith("#"):
                if comment_run and comment_run[-1].start[0] != token.start[0] - 1:
                    self.report_comment_run(comment_run)
                    comment_run = []

                comment_run.append(token)

        self.report_comment_run(comment_run)

    def check_comment(self, token: tokenize.TokenInfo) -> None:
        """Report a comment that suppresses a finding or draws a separator."""

        if SEPARATOR_PATTERN.search(token.string):
            self.add_message("decorative-comment", line=token.start[0])

        for suppression in SUPPRESSION_PATTERN.finditer(token.string):
            pylint_messages = suppression.group("pylint_messages")

            if pylint_messages is not None and is_allowed_pylint_disable(pylint_messages):
                continue

            self.add_message("inline-suppression", line=token.start[0])

            return

    def report_comment_run(self, comment_run: list[tokenize.TokenInfo]) -> None:
        """Report a run of consecutive comment-only lines longer than the rules allow."""

        if len(comment_run) > MAX_COMMENT_LINES:
            self.add_message("comment-too-long", line=comment_run[0].start[0])


def is_allowed_pylint_disable(pylint_messages: str) -> bool:
    """Report whether a pylint disable names only the catch-all the Python rules allow."""

    names = {name.strip() for name in pylint_messages.split(",") if name.strip()}

    return bool(names) and names <= ALLOWED_SUPPRESSIONS


def register(linter: PyLinter) -> None:
    """Register the comment checker with Pylint."""

    linter.register_checker(CommentChecker(linter))
