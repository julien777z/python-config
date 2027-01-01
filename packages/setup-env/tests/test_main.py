import os
import subprocess
import sys
from pathlib import Path

from python_setup_env.dotenv import read_env_file


class TestMain:
    """Test the command as a process."""

    def test_project_written_from_subdirectory(self, project: Path) -> None:
        """Test that the command writes the file of the project above its directory."""

        (project / ".env.example").write_text("API_KEY=\n", encoding="utf-8")
        (project / "pyproject.toml").write_text(
            '[tool.setup-env]\nexported = ["API_KEY"]\n', encoding="utf-8"
        )

        nested = project / "src"
        nested.mkdir()

        subprocess.run(
            [sys.executable, "-m", "python_setup_env"],
            cwd=nested,
            env={**os.environ, "API_KEY": "synthetic-key"},
            check=True,
        )

        assert read_env_file(project / ".env.local") == {"API_KEY": "synthetic-key"}

    def test_named_writer_replaces_default(self, project: Path) -> None:
        """Test that a project's own writer receives the environment and nothing else is written."""

        (project / "pyproject.toml").write_text(
            '[tool.setup-env]\nwriter = "project_writer:write"\n', encoding="utf-8"
        )

        (project / "project_writer.py").write_text(
            "from pathlib import Path\n\n\n"
            "def write(environment):\n"
            '    Path("written").write_text(environment["API_KEY"])\n',
            encoding="utf-8",
        )

        subprocess.run(
            [sys.executable, "-m", "python_setup_env"],
            cwd=project,
            env={**os.environ, "API_KEY": "synthetic-key", "PYTHONPATH": str(project)},
            check=True,
        )

        assert (project / "written").read_text(encoding="utf-8") == "synthetic-key"
        assert not (project / ".env.local").exists()
