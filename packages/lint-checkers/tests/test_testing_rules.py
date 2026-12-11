import astroid
import pytest
from pylint.testutils import CheckerTestCase

from python_lint_checkers.testing_rules import PytestChecker


class TestPytestChecker(CheckerTestCase):
    """Test which pytest markers and parametrize calls the pytest checker reports."""

    CHECKER_CLASS = PytestChecker

    @pytest.mark.parametrize(
        "source",
        [
            "import pytest\n\n@pytest.mark.parametrize('value', [1, 2], ids=['one', 'two'])\n"
            "def test_value(value):\n"
            "    assert value\n",
            "import pytest\n\n@pytest.mark.parametrize('value', [pytest.param(1, id='one')])\n"
            "def test_value(value):\n"
            "    assert value\n",
            "import pytest\n\n@pytest.mark.slow\nasync def test_value():\n    assert True\n",
            "import pytest\n\n@pytest.mark.asyncio(loop_scope='function')\nasync def test_value():\n"
            "    assert True\n",
            "import pytest\n\n@pytest.mark.parametrize('value', [-1, 'two', None])\ndef test_value(value):\n"
            "    assert value\n",
            "import pytest\n\n@pytest.mark.parametrize(('value', 'kind'), [(1, Kind.ONE), (2, Kind.TWO)])\n"
            "def test_value(value, kind):\n    assert value\n",
            "import pytest\n\n@pytest.mark.parametrize('kind', Kind)\n"
            "def test_value(kind):\n    assert kind\n",
        ],
        ids=[
            "ids-keyword",
            "param-ids",
            "other-marker",
            "asyncio-loop-scope",
            "scalar-cases",
            "scalar-and-enum-tuples",
            "cases-from-a-name",
        ],
    )
    def test_conforming_test_passes(self, source: str) -> None:
        """Test that a test following the pytest rules is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source))

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            (
                "import pytest\n\n@pytest.mark.asyncio\nasync def test_value():\n    assert True\n",
                "asyncio-mark",
            ),
            (
                "import pytest\n\n@pytest.mark.parametrize('value', [{'a': 1}, {'a': 2}])\n"
                "def test_value(value):\n    assert value\n",
                "parametrize-without-ids",
            ),
            (
                "import pytest\n\n@pytest.mark.parametrize('value', [pytest.param(1, id='one'), [2]])\n"
                "def test_value(value):\n    assert value\n",
                "parametrize-without-ids",
            ),
            (
                "import pytest\n\n@pytest.mark.parametrize('value', [pytest.param({'a': 1})])\n"
                "def test_value(value):\n    assert value\n",
                "parametrize-without-ids",
            ),
            (
                "import pytest\n\n@pytest.mark.parametrize('app', [api.app, admin.app])\n"
                "def test_value(app):\n    assert app\n",
                "parametrize-without-ids",
            ),
        ],
        ids=[
            "asyncio-marker",
            "non-scalar-cases",
            "one-case-without-id",
            "param-without-id",
            "module-attributes",
        ],
    )
    def test_nonconforming_test_flags(self, source: str, message: str) -> None:
        """Test that a test breaking a pytest rule is reported once."""

        self.walk(astroid.parse(source))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]
