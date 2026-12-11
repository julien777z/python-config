from pathlib import Path

import astroid
import pytest
from pylint.testutils import CheckerTestCase, set_config

from python_lint_checkers.pydantic_rules import PydanticChecker


class TestPydanticChecker(CheckerTestCase):
    """Test which fields, validators, model bases and model copies the Pydantic checker reports."""

    CHECKER_CLASS = PydanticChecker

    @pytest.mark.parametrize(
        "source",
        [
            "from pydantic import Field\n\nlimit = Field(ge=0)\n",
            "from pydantic import Field\n\nname = Field(alias='displayName', description='x')\n",
            "from pydantic import BeforeValidator\n\nvalidator = BeforeValidator(str.strip)\n",
            "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n",
            "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n\n"
            "payload = json.dumps(Row(name='a').model_dump())\n",
            "from pydantic import BaseModel\n\ncopy = BaseModel.model_validate(source.model_dump())\n",
            "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n\n"
            "source = BaseModel()\ncopy = Row.model_validate(source.model_dump())\n",
            "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n\n"
            "source = object()\ncopy = Row.model_validate(source.__dict__)\n",
        ],
        ids=[
            "constraint-field",
            "alias-field",
            "named-validator",
            "no-shared-base-configured",
            "dump-leaving-model-layer",
            "dependency-model-target",
            "dependency-instance-dump",
            "builtin-instance-dump",
        ],
    )
    def test_conforming_source_passes(self, source: str, repository_root: Path) -> None:
        """Test that source following the Pydantic rules is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source, path=str(repository_root / "app" / "module.py")))

    @pytest.mark.parametrize(
        ("source", "message"),
        [
            ("from pydantic import Field\n\nname = Field(description='Name')\n", "description-only-field"),
            (
                "from pydantic import Field\n\nname = Field(None, description='Name')\n",
                "description-only-field",
            ),
            (
                "from pydantic import BeforeValidator\n\nvalidator = BeforeValidator(lambda value: value)\n",
                "lambda-validator",
            ),
            (
                "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n\n"
                "copy = Row(**source.model_dump())\n",
                "model-dump-copy",
            ),
            (
                "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n\n"
                "copy = Row.model_validate(source.model_dump())\n",
                "model-dump-copy",
            ),
            (
                "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n\n"
                "row = Row(name='a')\ncopy = Row.model_validate(row.model_dump())\n",
                "model-dump-copy",
            ),
        ],
        ids=[
            "description-field",
            "description-with-default",
            "lambda-validator",
            "unpacked-dump",
            "validated-dump",
            "validated-instance-dump",
        ],
    )
    def test_nonconforming_source_flags(self, source: str, message: str, repository_root: Path) -> None:
        """Test that source breaking a Pydantic rule is reported under that rule alone."""

        self.walk(astroid.parse(source, path=str(repository_root / "app" / "module.py")))

        assert [reported.msg_id for reported in self.linter.release_messages()] == [message]

    @set_config(shared_model_base="app_core.models.BaseModel", shared_model_exempt_roots="scripts,tests")
    @pytest.mark.parametrize(
        ("source", "path", "module_name"),
        [
            (
                "from app_core.models import BaseModel\n\nclass Row(BaseModel):\n    name: str\n",
                "app/module.py",
                "app.module",
            ),
            (
                "import pydantic\n\nclass BaseModel(pydantic.BaseModel):\n    pass\n",
                "app_core/models.py",
                "app_core.models",
            ),
            (
                "from pydantic import BaseModel\n\nclass Command(BaseModel):\n    name: str\n",
                "scripts/module.py",
                "scripts.module",
            ),
            (
                "from pydantic import BaseModel\n\nclass Probe(BaseModel):\n    name: str\n",
                "tests/module.py",
                "tests.module",
            ),
        ],
        ids=["shared-base-subclass", "shared-base-module", "exempt-tooling-root", "exempt-test-root"],
    )
    def test_shared_base_model_passes(
        self, source: str, path: str, module_name: str, repository_root: Path
    ) -> None:
        """Test that a model on the configured shared base, or in an exempt root, is not reported."""

        with self.assertNoMessages():
            self.walk(astroid.parse(source, module_name=module_name, path=str(repository_root / path)))

    @set_config(shared_model_base="app_core.models.BaseModel", shared_model_exempt_roots="scripts,tests")
    def test_plain_model_flags(self, repository_root: Path) -> None:
        """Test that an application model on pydantic's BaseModel is reported once a shared base is set."""

        source = "from pydantic import BaseModel\n\nclass Row(BaseModel):\n    name: str\n"

        self.walk(astroid.parse(source, path=str(repository_root / "app" / "module.py")))

        assert [reported.msg_id for reported in self.linter.release_messages()] == ["plain-pydantic-model"]
