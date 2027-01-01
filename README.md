# Python Config

Shared Python tooling and configuration, published as packages every Python repository pins by tag.

## Packages

| Package | Directory | Purpose |
| --- | --- | --- |
| `python-lint-checkers` | [`packages/lint-checkers`](packages/lint-checkers) | Pylint plugins enforcing the shared Python rules |
| `python-setup-env` | [`packages/setup-env`](packages/setup-env) | `setup-env` command that writes a project's `.env.local` from its `.env.example` |

Each package versions independently and releases under its own tag prefix, such as
`lint-checkers-v0.1.0`. A consumer installs one from its subdirectory:

```toml
[tool.uv.sources]
python-lint-checkers = { git = "https://github.com/julien777z/python-config", tag = "lint-checkers-v0.1.0", subdirectory = "packages/lint-checkers" }
```

## Local Development

The repository is a [uv](https://docs.astral.sh/uv/) workspace: every directory under `packages/` is
a member, and the root holds the shared tool configuration and development dependencies.

```bash
uv sync                  # install
uv run pytest            # run the tests
uv run black .           # format
uv run ruff check .      # lint and sort imports
uv run pylint packages   # lint with the shared checkers
uv run pyright           # type check
uv build --all-packages  # build every package
```

A new package is a new directory under `packages/` with its own `pyproject.toml`, `README.md`,
`src/` and `tests/`, a row in the table above, and an option in the Publish Release workflow's package list.
