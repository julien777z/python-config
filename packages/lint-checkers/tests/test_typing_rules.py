from pathlib import Path

import astroid
import pytest
from pylint.testutils import CheckerTestCase, set_config

from python_lint_checkers.typing_rules import TypingChecker


class TestTypingChecker(CheckerTestCase):
    """Test which enum bases, classmethod returns and TypedDict values the typing checker reports."""

    CHECKER_CLASS = TypingChecker
    CONFIG = {"shared_enum_base": "app.module.BaseEnum", "shared_enum_exempt_roots": ("scripts",)}

    @pytest.mark.parametrize(
        ("source", "path"),
        [
            ("from enum import StrEnum\n\nclass BaseEnum(StrEnum):\n    pass\n", "app/module.py"),
            ("from enum import StrEnum\n\nclass Command(StrEnum):\n    RUN = 'run'\n", "scripts/module.py"),
            (
                "from typing import Self\n\nclass Report:\n    @classmethod\n    def build(cls) -> Self:\n"
                "        return cls()\n",
                "app/module.py",
            ),
            (
                "class Report:\n    @classmethod\n    def count(cls) -> int:\n        return 1\n",
                "app/module.py",
            ),
            (
                "class Report:\n    @staticmethod\n    def build() -> 'Report':\n        return Report()\n",
                "app/module.py",
            ),
            (
                "from typing import TypedDict\n\nclass Row(TypedDict):\n    name: str\n\n"
                "ROW = Row(name='a')\n",
                "app/module.py",
            ),
            ("VALUES: dict[str, int] = {'a': 1}\n", "app/module.py"),
            (
                "from enum import Enum\n\nclass Outcome(Enum):\n    PASSED = 1\n\n    @classmethod\n"
                "    def from_code(cls, code: int) -> 'Outcome':\n        return cls.PASSED\n",
                "app/module.py",
            ),
        ],
        ids=[
            "shared-enum-base",
            "exempt-root-enum",
            "classmethod-returning-self",
            "classmethod-returning-other-type",
            "staticmethod-naming-class",
            "typed-dict-constructor",
            "plain-dict-annotation",
            "enum-classmethod-returning-member",
        ],
    )
    def test_conforming_source_passes(self, source: str, path: str, repository_root: Path) -> None:
        """Test that source following the typing rules is not reported."""

        with self.assertNoMessages():
            self.walk(
                astroid.parse(
                    source,
                    module_name=path.removesuffix(".py").replace("/", "."),
                    path=str(repository_root / path),
                )
            )

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            ("from enum import StrEnum\n\nclass Shelf(StrEnum):\n    A = 'a'\n", "str-enum-base"),
            ("import enum\n\nclass Shelf(enum.StrEnum):\n    A = 'a'\n", "str-enum-base"),
            (
                "class Report:\n    @classmethod\n    def build(cls) -> 'Report':\n        return cls()\n",
                "classmethod-self-return",
            ),
            (
                "class Report:\n    @classmethod\n    def find(cls) -> 'Report | None':\n"
                "        return None\n",
                "classmethod-self-return",
            ),
            (
                "from typing import TypedDict\n\nclass Row(TypedDict):\n    name: str\n\n"
                "ROW: Row = {'name': 'a'}\n",
                "typed-dict-literal",
            ),
            (
                "from typing import TypedDict\n\nclass Row(TypedDict):\n    name: str\n\n"
                "def row() -> Row:\n    return {'name': 'a'}\n",
                "typed-dict-literal",
            ),
            (
                "from typing import Final, TypedDict\n\nclass Row(TypedDict):\n    name: str\n\n"
                "ROW: Final[Row] = {'name': 'a'}\n",
                "typed-dict-literal",
            ),
            (
                "from typing import TypedDict\n\nclass Row(TypedDict):\n    name: str\n\n"
                "def row() -> Row | None:\n    return {'name': 'a'}\n",
                "typed-dict-literal",
            ),
        ],
        ids=[
            "str-enum",
            "qualified-str-enum",
            "classmethod-naming-class",
            "classmethod-naming-optional-class",
            "annotated-dict-literal",
            "returned-dict-literal",
            "final-dict-literal",
            "optional-returned-dict-literal",
        ],
    )
    def test_nonconforming_source_flags(self, source: str, message: str, repository_root: Path) -> None:
        """Test that source breaking a typing rule is reported once."""

        self.walk(astroid.parse(source, path=str(repository_root / "app" / "module.py")))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]

    @set_config(shared_enum_base="")
    def test_unconfigured_enum_base_passes(self, repository_root: Path) -> None:
        """Test that a string enum is not reported when no shared enum base is configured."""

        source = "from enum import StrEnum\n\nclass Shelf(StrEnum):\n    A = 'a'\n"

        with self.assertNoMessages():
            self.walk(astroid.parse(source, path=str(repository_root / "app" / "module.py")))
