import json
import logging
import os
import stat
import tempfile
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Final

from pydantic import ConfigDict, TypeAdapter

from python_setup_env.dotenv import ASSIGNMENT_PATTERN, format_env_value, parse_env_text, read_env_file
from python_setup_env.history import read_past_example_values
from python_setup_env.models.config import SetupEnvConfig

logger = logging.getLogger(__name__)

ENV_EXAMPLE_FILE_NAME: Final[str] = ".env.example"
ENV_LOCAL_FILE_NAME: Final[str] = ".env.local"


def read_example_text(root: Path) -> str:
    """Read a project's example file."""

    path = root / ENV_EXAMPLE_FILE_NAME

    if not path.is_file():
        raise RuntimeError(f"Missing {path}, which {ENV_LOCAL_FILE_NAME} is written from.")

    return path.read_text(encoding="utf-8")


def read_local_values(root: Path) -> dict[str, str]:
    """Return the values a project's local file sets itself, leaving out blanks and past example defaults."""

    example = read_env_file(root / ENV_EXAMPLE_FILE_NAME)
    past = read_past_example_values(root)

    return {
        name: value
        for name, value in read_env_file(root / ENV_LOCAL_FILE_NAME).items()
        if (value or name not in example)
        and (value == example.get(name) or value not in past.get(name, frozenset()))
    }


def merge_json_map(name: str, example_value: str, local_value: str) -> str:
    """Add the example's new keys to a local JSON map, keeping the local values."""

    json_map = TypeAdapter(dict[str, str], config=ConfigDict(title=name, hide_input_in_errors=True))

    return json.dumps(
        {**json_map.validate_json(example_value), **json_map.validate_json(local_value)},
        separators=(",", ":"),
    )


def merge_json_maps(
    base: Mapping[str, str], values: Mapping[str, str], names: Collection[str]
) -> dict[str, str]:
    """Return the named JSON maps both sides set, each merged."""

    return {
        name: merge_json_map(name, base[name], values[name])
        for name in names
        if base.get(name) and values.get(name)
    }


def merge_environment(example_text: str, local: Mapping[str, str], json_maps: Collection[str]) -> str:
    """Return the example's text holding the local values, followed by the settings only they name."""

    example = parse_env_text(example_text)
    merged = {**example, **local, **merge_json_maps(example, local, json_maps)}

    lines: list[str] = []

    for line in example_text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        assignment = ASSIGNMENT_PATTERN.match(body)

        if assignment is None or merged[name := assignment.group("name")] == example[name]:
            lines.append(line)
        else:
            ending = line[len(body) :]
            lines.append(f"{assignment.group('indent')}{name}={format_env_value(merged[name])}{ending}")

    if local_only := sorted(local.keys() - example.keys()):
        lines.append(f"\n# Keys present only in {ENV_LOCAL_FILE_NAME}\n")
        lines.extend(f"{name}={format_env_value(local[name])}\n" for name in local_only)

    return "".join(lines)


def replace_file_text(path: Path, content: str) -> None:
    """Replace a file's content in one rename, so a concurrent reader sees the old file or the new one."""

    descriptor, staged = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")

    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as staged_file:
        staged_file.write(content)

    if path.exists():
        current = path.stat()
        os.chmod(staged, stat.S_IMODE(current.st_mode))

        if (current.st_uid, current.st_gid) != (os.geteuid(), os.getegid()):
            os.chown(staged, current.st_uid, current.st_gid)

    os.replace(staged, path)


def synchronize_environment_file(
    path: Path,
    *,
    example_text: str,
    local: Mapping[str, str],
    process_environment: Mapping[str, str],
    config: SetupEnvConfig,
) -> dict[str, str]:
    """Write the example merged with the local and exported values, returning what the file now holds."""

    exported = {name: value for name in config.exported if (value := process_environment.get(name))}
    own = {**local, **exported}
    content = merge_environment(example_text, own, config.json_maps)

    if not path.is_file() or path.read_bytes() != content.encode():
        replace_file_text(path, content)

    example = parse_env_text(example_text)
    resolved = parse_env_text(content)

    logger.info(
        "%s: %d settings from %s, %d with a value of your own, %d only in %s.",
        path,
        sum(resolved[name] == value for name, value in example.items()),
        ENV_EXAMPLE_FILE_NAME,
        sum(resolved[name] != value for name, value in example.items()),
        len(resolved.keys() - example.keys()),
        ENV_LOCAL_FILE_NAME,
    )

    return resolved


def find_unsupplied_settings(
    resolved: Mapping[str, str], example: Mapping[str, str], names: Collection[str]
) -> list[str]:
    """Return the named settings that are blank or still hold the example's value."""

    return sorted(name for name in names if name in example and resolved.get(name, "") in {"", example[name]})


def write_local_environment(
    root: Path, config: SetupEnvConfig, process_environment: Mapping[str, str]
) -> None:
    """Write a project's local file and name the exportable settings nobody supplied."""

    example_text = read_example_text(root)

    resolved = synchronize_environment_file(
        root / ENV_LOCAL_FILE_NAME,
        example_text=example_text,
        local=read_local_values(root),
        process_environment=process_environment,
        config=config,
    )

    unsupplied = find_unsupplied_settings(resolved, parse_env_text(example_text), config.exported)

    if defaulted := [name for name in unsupplied if resolved[name]]:
        logger.info("Holding the %s value: %s.", ENV_EXAMPLE_FILE_NAME, ", ".join(defaulted))

    if blank := [name for name in unsupplied if not resolved[name]]:
        logger.warning(
            "No value for %s. Export each one or set it in %s.", ", ".join(blank), ENV_LOCAL_FILE_NAME
        )
