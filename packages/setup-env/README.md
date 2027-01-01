# Python Setup Env

The `setup-env` command, which writes a project's `.env.local` from its `.env.example`.

## Features

- **Works from the example:** `.env.example` supplies the names, order, comments and working values.
- **Keeps your values:** what you set in `.env.local` stays, and settings only you have go at the end.
- **Follows changed defaults:** a local value that an earlier committed `.env.example` held is replaced
  by the current one.
- **Takes exported values:** the settings a project lists are read from the calling environment.
- **Names what is missing:** a listed setting that is blank or still holds the example's value is reported
  by name.
- **Replaces the file safely:** in one rename, readable only by its owner when created, and only when its
  content changes.

## Installation

Add the package to the project's dependencies and pin a released tag as its source:

```toml
[dependency-groups]
dev = ["python-setup-env"]

[tool.uv.sources]
python-setup-env = { git = "https://github.com/julien777z/python-config", tag = "setup-env-v0.1.0", subdirectory = "packages/setup-env" }
```

## Usage

```bash
uv run setup-env
```

The command works on the nearest directory holding a `pyproject.toml`, from the current one upward.

A blank value in `.env.local` counts as unset, so the setting takes the example's value.

A value of your own holding `$` is written in single quotes, so most readers take it literally. These
still expand it:

| Reader | Expands |
| --- | --- |
| Next.js | Any `$` not written as `\$` |
| python-dotenv | `${NAME}` |
| Docker Compose | A `$` in a value that also holds a line break, two backslashes in a row or a final backslash |

## Configure

```toml
[tool.setup-env]
exported = ["PAYMENT_API_KEY"]
json-maps = ["SERVICE_TOKENS"]
```

| Key | Default | Effect |
| --- | --- | --- |
| `exported` | none | Settings whose exported value replaces the one in `.env.local`. Each is a name `.env.example` holds. |
| `json-maps` | none | Settings holding a JSON object of strings. A local one gains the keys the example adds. |
| `writer` | the rules above | Function that writes the file instead, as `module:function`, called with the exported environment as a dictionary. |

### Custom Writer

A project with rules of its own names a `writer`, which builds on the same functions the command uses:

```python
from pathlib import Path

from python_setup_env import (
    ENV_LOCAL_FILE_NAME,
    read_example_text,
    read_local_values,
    read_setup_env_config,
    synchronize_environment_file,
)


def write_local_file(process_environment: dict[str, str]) -> None:
    """Write .env.local with this checkout's port."""

    root = Path(__file__).resolve().parent

    synchronize_environment_file(
        root / ENV_LOCAL_FILE_NAME,
        example_text=read_example_text(root),
        local={**read_local_values(root), "PORT": "8100"},
        process_environment=process_environment,
        config=read_setup_env_config(root),
    )
```
