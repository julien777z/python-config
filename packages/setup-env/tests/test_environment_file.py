import json
import logging
import os
import stat
from collections.abc import Callable
from pathlib import Path
from typing import Final

import pytest
from pydantic import ValidationError

from python_setup_env.dotenv import read_env_file
from python_setup_env.environment_file import merge_environment, merge_json_map, write_local_environment
from python_setup_env.models.config import SetupEnvConfig

EXPORTING_CONFIG: Final[SetupEnvConfig] = SetupEnvConfig(exported=frozenset({"API_KEY", "API_URL"}))


class TestEnvironmentFile:
    """Test that the local file follows the example while keeping the values someone set."""

    def test_first_write_copies_example(self, project: Path) -> None:
        """Test that a new file holds the example's text and is private to its owner."""

        example = '# Server\nPORT=8000 # note\n\nTITLE="two words"\nSITE_URL=$API_URL\n'
        (project / ".env.example").write_text(example, encoding="utf-8")

        write_local_environment(project, SetupEnvConfig(), {"PORT": "9000"})

        local_file = project / ".env.local"

        assert local_file.read_text(encoding="utf-8") == example
        assert stat.S_IMODE(local_file.stat().st_mode) == 0o600

    def test_missing_example_refused(self, project: Path) -> None:
        """Test that a project without an example file is refused and nothing is written."""

        with pytest.raises(RuntimeError, match=r"\.env\.example"):
            write_local_environment(project, SetupEnvConfig(), {})

        assert not (project / ".env.local").exists()

    def test_local_values_merged(
        self, project: Path, commit_example: Callable[[str], None], caplog: pytest.LogCaptureFixture
    ) -> None:
        """Test which local values stay, which follow the example and which count as unset."""

        commit_example("CHANGED=old\nSWAPPED=old\nOWN=default\nBLANK=default\n")
        commit_example("CHANGED=new\nSWAPPED=old\nOWN=default\nBLANK=default\n")

        local_file = project / ".env.local"
        local_file.write_text(
            "ZONE=mine\nCHANGED=old\nSWAPPED=new\nOWN=mine\nBLANK=\nALLOWED=\n", encoding="utf-8"
        )

        with caplog.at_level(logging.INFO):
            write_local_environment(project, SetupEnvConfig(), {})

        assert local_file.read_text(encoding="utf-8") == (
            "CHANGED=new\nSWAPPED=new\nOWN=mine\nBLANK=default\n"
            "\n# Keys present only in .env.local\nALLOWED=\nZONE=mine\n"
        )

        assert "2 settings from .env.example, 2 with a value of your own, 2 only in .env.local" in caplog.text

    def test_second_run_changes_nothing(self, project: Path) -> None:
        """Test that a rerun with nothing to change leaves the file alone."""

        (project / ".env.example").write_text("PORT=8000\n", encoding="utf-8")
        local_file = project / ".env.local"
        local_file.write_text("PORT=8100\nEXTRA='two words'\n", encoding="utf-8")

        write_local_environment(project, SetupEnvConfig(), {})
        os.utime(local_file, (0, 0))
        write_local_environment(project, SetupEnvConfig(), {})

        assert local_file.stat().st_mtime == 0

    def test_rewrite_keeps_permissions(self, project: Path) -> None:
        """Test that replacing the file keeps the permissions it had and leaves no other file."""

        (project / ".env.example").write_text("PORT=8000\nHOST=localhost\n", encoding="utf-8")
        local_file = project / ".env.local"
        local_file.write_text("PORT=8100\n", encoding="utf-8")
        local_file.chmod(0o640)
        before = {entry.name for entry in project.iterdir()}

        write_local_environment(project, SetupEnvConfig(), {})

        assert read_env_file(local_file) == {"PORT": "8100", "HOST": "localhost"}
        assert stat.S_IMODE(local_file.stat().st_mode) == 0o640
        assert {entry.name for entry in project.iterdir()} == before

    @pytest.mark.parametrize(
        ("exported", "expected"),
        [
            ("http://localhost:8200", "http://localhost:8200"),
            ("http://localhost:8000", "http://localhost:8000"),
            ("", "http://localhost:8100"),
        ],
        ids=["own_value", "example_value", "blank"],
    )
    def test_exported_value_replaces_local(self, project: Path, exported: str, expected: str) -> None:
        """Test that a listed setting takes any exported value, unless the export is blank."""

        (project / ".env.example").write_text("API_URL=http://localhost:8000\n", encoding="utf-8")
        local_file = project / ".env.local"
        local_file.write_text("API_URL=http://localhost:8100\n", encoding="utf-8")

        write_local_environment(project, EXPORTING_CONFIG, {"API_URL": exported})

        assert read_env_file(local_file) == {"API_URL": expected}

    def test_unsupplied_settings_named(self, project: Path, caplog: pytest.LogCaptureFixture) -> None:
        """Test that listed settings left blank or on the example's value are named without their values."""

        (project / ".env.example").write_text("API_KEY=\nAPI_URL=synthetic-default\n", encoding="utf-8")

        with caplog.at_level(logging.INFO):
            write_local_environment(project, EXPORTING_CONFIG, {})

        assert "No value for API_KEY." in caplog.text
        assert "Holding the .env.example value: API_URL." in caplog.text
        assert "synthetic-default" not in caplog.text

    def test_supplied_settings_unnamed(self, project: Path, caplog: pytest.LogCaptureFixture) -> None:
        """Test that listed settings with a value of their own are not named, nor their values shown."""

        (project / ".env.example").write_text("API_KEY=\nAPI_URL=default\n", encoding="utf-8")
        (project / ".env.local").write_text("API_URL=synthetic-local\n", encoding="utf-8")

        with caplog.at_level(logging.INFO):
            write_local_environment(project, EXPORTING_CONFIG, {"API_KEY": "synthetic-key"})

        assert "API_" not in caplog.text
        assert "synthetic" not in caplog.text

    @pytest.mark.parametrize(
        ("local", "expected"),
        [
            ('{"api":"mine","extra":"own"}', {"api": "mine", "worker": "b", "extra": "own"}),
            ("", {"api": "a", "worker": "b"}),
        ],
        ids=["own_map", "blank"],
    )
    def test_json_map_gains_example_keys(self, project: Path, local: str, expected: dict[str, str]) -> None:
        """Test that a listed map keeps its own entries and gains the example's others."""

        (project / ".env.example").write_text('TOKENS=\'{"api":"a","worker":"b"}\'\n', encoding="utf-8")
        local_file = project / ".env.local"
        local_file.write_text(f"TOKENS='{local}'\n", encoding="utf-8")

        write_local_environment(project, SetupEnvConfig.model_validate({"json-maps": ["TOKENS"]}), {})

        merged = read_env_file(local_file)["TOKENS"]

        assert json.loads(merged) == expected
        assert " " not in merged

    @pytest.mark.parametrize(
        "value",
        ['["local-secret"]', '"local-secret"', "42", "null", '{"api": ["local-secret"]}', "local-secret"],
        ids=["array", "string", "number", "null", "non_string_entry", "not_json"],
    )
    def test_malformed_json_map_refused(self, value: str) -> None:
        """Test that a value that is no map of strings is refused, naming the setting alone."""

        with pytest.raises(ValidationError, match="TOKENS") as refusal:
            merge_json_map("TOKENS", '{"api":"a"}', value)

        assert "local-secret" not in str(refusal.value)

    def test_line_endings_kept(self) -> None:
        """Test that the merged text keeps the example's line endings and indentation."""

        assert merge_environment("  A=1\r\nB=2", {"B": "3"}, ()) == "  A=1\r\nB=3"
