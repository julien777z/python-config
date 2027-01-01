import re
from collections.abc import Collection
from pathlib import Path
from typing import Final

UNQUOTED_COMMENT_PATTERN: Final[re.Pattern[str]] = re.compile(r"(?<!\\)\s+#")
UNQUOTED_VALUE_PATTERN: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9_./:@%+\-!?]+")
SINGLE_QUOTED_PATTERN: Final[re.Pattern[str]] = re.compile(r"'(?P<value>(?:\\'|[^'])*)'")
SINGLE_QUOTE_UNSAFE_PATTERN: Final[re.Pattern[str]] = re.compile(r"[\r\n]|\\(?=['\\]|\Z)")
ASSIGNMENT_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"^(?P<indent>\s*)(?:export\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<value>.*)$"
)


def parse_env_value(raw: str) -> str:
    """Parse the right-hand side of an assignment."""

    text = raw.strip()

    match text[:1]:
        case "":
            return ""
        case "'":
            quoted = SINGLE_QUOTED_PATTERN.match(text)

            return text[1:] if quoted is None else quoted.group("value").replace("\\'", "'")
        case '"':
            return parse_double_quoted_env_value(text)
        case _:
            return UNQUOTED_COMMENT_PATTERN.split(text, maxsplit=1)[0].rstrip()


def parse_double_quoted_env_value(text: str) -> str:
    """Read a double-quoted value up to its closing quote, resolving backslash escapes."""

    position = 1
    characters: list[str] = []

    while position < len(text):
        if text[position] == "\\" and position + 1 < len(text):
            escaped = text[position + 1]
            characters.append({"n": "\n", "r": "\r", "t": "\t"}.get(escaped, escaped))
            position += 2

            continue

        if text[position] == '"':
            break

        characters.append(text[position])
        position += 1

    return "".join(characters)


def format_env_value(value: str) -> str:
    """Serialize a value for the right-hand side of an assignment."""

    if value == "" or UNQUOTED_VALUE_PATTERN.fullmatch(value):
        return value

    if ("$" in value or "'" not in value) and not SINGLE_QUOTE_UNSAFE_PATTERN.search(value):
        escaped = value.replace("'", "\\'")

        return f"'{escaped}'"

    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    escaped = escaped.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")

    return f'"{escaped}"'


def parse_env_text(text: str) -> dict[str, str]:
    """Parse the assignments in env file text, later lines overriding earlier ones."""

    return {
        assignment.group("name"): parse_env_value(assignment.group("value"))
        for line in text.splitlines()
        if (assignment := ASSIGNMENT_PATTERN.match(line))
    }


def read_env_file(path: Path) -> dict[str, str]:
    """Read the assignments in an env file, none when it does not exist."""

    return parse_env_text(path.read_text(encoding="utf-8")) if path.is_file() else {}


def remove_assignments(text: str, names: Collection[str]) -> str:
    """Return env file text without the lines assigning the named settings."""

    return "".join(
        line
        for line in text.splitlines(keepends=True)
        if (assignment := ASSIGNMENT_PATTERN.match(line.rstrip("\r\n"))) is None
        or assignment.group("name") not in names
    )
