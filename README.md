# python-config

Shared Python tooling and configuration, published as packages every Python repository pins by tag.

## Packages

| Package | Directory | Purpose |
| --- | --- | --- |
| `python-lint-checkers` | [`packages/lint-checkers`](packages/lint-checkers) | Pylint plugins enforcing the shared Python rules |

Each package versions independently and releases under its own tag prefix, such as
`lint-checkers-v0.1.0`. A consumer installs one from its subdirectory:

```toml
[tool.uv.sources]
python-lint-checkers = { git = "https://github.com/julien777z/python-config", tag = "lint-checkers-v0.1.0", subdirectory = "packages/lint-checkers" }
```

The repository is private; each package's README covers the Git credentials CI needs to install it.

## Development

The repository is a [uv](https://docs.astral.sh/uv/) workspace: every directory under `packages/` is
a member, and the root holds the shared tool configuration and development dependencies.

```bash
uv sync
uv run black --check .
uv run ruff check .
uv run pyright
uv run pylint packages
uv run pytest
uv build --all-packages
```

CI runs the same commands on every pull request. A new package is a new directory under `packages/`
with its own `pyproject.toml`, `README.md`, `src/` and `tests/`, and a row in the table above.
