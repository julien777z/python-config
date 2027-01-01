from pathlib import Path

import pytest
from pydantic import ValidationError

from python_setup_env.models.config import SetupEnvConfig
from python_setup_env.project import find_project_root, read_setup_env_config


class TestProject:
    """Test how the command finds its project and reads its table."""

    def test_nearest_manifest_wins(self, tmp_path: Path) -> None:
        """Test that the closest pyproject.toml above the starting directory names the project."""

        member = tmp_path / "packages" / "member"
        start = member / "src"
        start.mkdir(parents=True)

        for directory in (tmp_path, member):
            (directory / "pyproject.toml").touch()

        assert find_project_root(start) == member

    def test_table_read(self, tmp_path: Path) -> None:
        """Test that every key of the table is read."""

        (tmp_path / "pyproject.toml").write_text(
            '[tool.setup-env]\nexported = ["API_KEY"]\njson-maps = ["TOKENS"]\nwriter = "tasks:write"\n',
            encoding="utf-8",
        )

        config = read_setup_env_config(tmp_path)

        assert (config.exported, config.json_maps, config.writer) == ({"API_KEY"}, {"TOKENS"}, "tasks:write")

    def test_absent_table_uses_defaults(self, tmp_path: Path) -> None:
        """Test that a project without the table follows the standard rules."""

        (tmp_path / "pyproject.toml").touch()

        assert read_setup_env_config(tmp_path) == SetupEnvConfig()

    def test_unknown_key_refused(self, tmp_path: Path) -> None:
        """Test that a misspelled key is refused by name."""

        (tmp_path / "pyproject.toml").write_text("[tool.setup-env]\nexport = []\n", encoding="utf-8")

        with pytest.raises(ValidationError, match="export"):
            read_setup_env_config(tmp_path)
