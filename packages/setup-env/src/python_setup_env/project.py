import tomllib
from pathlib import Path
from typing import Final

from python_setup_env.models.config import SetupEnvConfig

MANIFEST_FILE_NAME: Final[str] = "pyproject.toml"


def find_project_root(start: Path) -> Path:
    """Return the nearest directory holding a pyproject.toml, from the given one upward."""

    root = next(
        (directory for directory in (start, *start.parents) if (directory / MANIFEST_FILE_NAME).is_file()),
        None,
    )

    if root is None:
        raise RuntimeError(f"No {MANIFEST_FILE_NAME} in {start} or a directory above it.")

    return root


def read_setup_env_config(root: Path) -> SetupEnvConfig:
    """Read the [tool.setup-env] table of a project's pyproject.toml."""

    manifest = tomllib.loads((root / MANIFEST_FILE_NAME).read_text(encoding="utf-8"))

    return SetupEnvConfig.model_validate(manifest.get("tool", {}).get("setup-env", {}))
