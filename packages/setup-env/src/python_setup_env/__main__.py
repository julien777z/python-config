import logging
import os
from argparse import ArgumentParser
from collections.abc import Callable
from pathlib import Path
from pkgutil import resolve_name

from python_setup_env.environment_file import write_local_environment
from python_setup_env.project import find_project_root, read_setup_env_config


def main() -> None:
    """Write .env.local for the project the command runs in."""

    ArgumentParser(
        prog="setup-env", description="Write this project's .env.local from its .env.example."
    ).parse_args()

    logging.basicConfig(level=logging.INFO, format="%(message)s")

    root = find_project_root(Path.cwd())
    config = read_setup_env_config(root)

    if config.writer is None:
        write_local_environment(root, config, os.environ)
    else:
        writer: Callable[[dict[str, str]], None] = resolve_name(config.writer)
        writer(dict(os.environ))


if __name__ == "__main__":
    main()
