import astroid
import pytest
from pylint.testutils import CheckerTestCase

from python_lint_checkers.naming import NamingChecker


class TestNamingChecker(CheckerTestCase):
    """Test which names the naming checker reports."""

    CHECKER_CLASS = NamingChecker

    @pytest.mark.parametrize(
        "source",
        [
            "def load():\n    def _format():\n        return 1\n\n    return _format()\n",
            "class Report:\n    class _Row:\n        pass\n",
            "class Report:\n    def __init__(self):\n        pass\n",
            "from enum import Enum\n\nclass Shelf(Enum):\n    _ignore_ = ['A']\n",
            "import logging\n\nlogger = logging.getLogger(__name__)\n",
            "import logging\n\nlogger: logging.Logger = logging.getLogger(__name__)\n",
            "import logging\n\naudit = logging.getLogger('audit')\n",
            "from typing import TypedDict\n\nclass WidgetUpdate(TypedDict):\n    name: str\n",
            "import string\n\nclass Template(string.Formatter):\n    def _vformat(self, *parts):\n"
            "        return parts\n",
            "from missing_package import Base\n\nclass Plugin(Base):\n    def _hook(self):\n"
            "        return None\n",
            "from missing_package import Base\n\nclass LocalBase(Base):\n    pass\n\n"
            "class Plugin(LocalBase):\n    def _hook(self):\n        return None\n",
        ],
        ids=[
            "nested-function",
            "nested-class",
            "dunder-method",
            "enum-sunder",
            "module-logger",
            "annotated-module-logger",
            "named-channel-logger",
            "typed-dict-shape-name",
            "third-party-override",
            "unresolved-base-override",
            "unresolved-grandparent-override",
        ],
    )
    def test_allowed_name_passes(self, source: str) -> None:
        """Test that a name the Python rules allow is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source, path="module.py"))

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            ("def _load():\n    return 1\n", "leading-underscore-name"),
            ("class _Report:\n    pass\n", "leading-underscore-name"),
            ("_LIMIT = 3\n", "leading-underscore-name"),
            ("class Report:\n    def _load(self):\n        return 1\n", "leading-underscore-name"),
            (
                "class Base:\n    pass\n\nclass Report(Base):\n    def _load(self):\n        return 1\n",
                "leading-underscore-name",
            ),
            ("import logging\n\nLOGGER = logging.getLogger(__name__)\n", "logger-name"),
            (
                "import logging\nfrom typing import Final\n\nlogger: Final = logging.getLogger(__name__)\n",
                "logger-name",
            ),
            ("import logging\n\nlog = logging.getLogger(__name__)\n", "logger-name"),
            (
                "from typing import TypedDict\n\nclass WidgetTypedDict(TypedDict):\n    name: str\n",
                "typed-dict-suffix",
            ),
        ],
        ids=[
            "module-function",
            "module-class",
            "module-constant",
            "method",
            "method-on-subclass",
            "upper-case-logger",
            "final-logger",
            "misnamed-logger",
            "typed-dict-suffix",
        ],
    )
    def test_disallowed_name_flags(self, source: str, message: str) -> None:
        """Test that a name the Python rules forbid is reported once."""

        self.walk(astroid.parse(source, path="module.py"))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]

    def test_underscore_module_file_flags(self) -> None:
        """Test that a module file named with a leading underscore is reported."""

        self.walk(astroid.parse("import os\n", path="_helpers.py"))

        assert [reported.msg_id for reported in self.linter.release_messages()] == ["leading-underscore-name"]
