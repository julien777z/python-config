import astroid
import pytest
from astroid import nodes
from pylint.testutils import CheckerTestCase, MessageTest

from python_lint_checkers.docstrings import DocstringChecker


class TestDocstringChecker(CheckerTestCase):
    """Test which docstrings the docstring checker reports."""

    CHECKER_CLASS = DocstringChecker

    @pytest.mark.parametrize(
        "source",
        [
            'def record():\n    """Return the record."""\n',
            'async def record():\n    """Return the record."""\n',
            'class Record:\n    """A stored record."""\n',
            'class Record:\n    def load(self):\n        """Load the record."""\n',
            'def record():\n    """\n    Return the record.\n    """\n',
            "def record():\n    return None\n",
            "class Record:\n    pass\n",
        ],
        ids=[
            "function",
            "async-function",
            "class",
            "method",
            "padded-single-line",
            "function-without-docstring",
            "class-without-docstring",
        ],
    )
    def test_single_line_or_missing_passes(self, source: str) -> None:
        """Test that a docstring holding one line, or no docstring, is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source))

    @pytest.mark.parametrize(
        "source",
        [
            'def record():\n    """Return the record.\n\n    It is stored.\n    """\n',
            'async def record():\n    """Return the record.\n\n    It is stored.\n    """\n',
            'class Record:\n    """A stored record.\n\n    It is stored.\n    """\n',
            'class Record:\n    def load(self):\n        """Load the record.\n\n        It is stored.\n'
            '        """\n',
        ],
        ids=["function", "async-function", "class", "method"],
    )
    def test_multi_line_flags(self, source: str) -> None:
        """Test that a function, method or class docstring spanning several lines is reported once."""

        module = astroid.parse(source)
        offender = next(
            node
            for node in module.nodes_of_class((nodes.FunctionDef, nodes.ClassDef))
            if node.doc_node is not None
        )

        with self.assertAddsMessages(
            MessageTest(msg_id="docstring-too-long", node=offender),
            ignore_position=True,
        ):
            self.walk(module)

    def test_module_level_flags(self) -> None:
        """Test that a module docstring is reported."""

        module = astroid.parse('"""A module."""\n\nimport os\n')

        with self.assertAddsMessages(
            MessageTest(msg_id="module-docstring", node=module.doc_node),
            ignore_position=True,
        ):
            self.walk(module)
