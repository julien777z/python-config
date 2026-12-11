# Python Lint Checkers

Pylint plugins enforcing the shared Python rules that Ruff and Pyright cannot express.

## Features

- **Comments:** no inline suppressions, separator rules, long comments or comments above the imports.
- **Constants:** module constants are `Final`, patterns are compiled once, and HTTP statuses are
  `HTTPStatus` members.
- **Control flow:** find-first loops become `next()`, and dispatch over one subject becomes `match`.
- **Docstrings:** single-line docstrings, and no module docstrings.
- **FastAPI:** handlers await their data before building the response, routes carry no metadata, and
  each module declares one router named for its surface.
- **Layout:** blank lines around exits, docstrings, multi-line statements and blocks, and `__init__.py`
  files that only re-export.
- **Naming:** no leading underscores outside nested definitions, module loggers named `logger`, and
  `TypedDict` names without a type suffix.
- **Pydantic:** application models subclass the shared base model, fields and validators stay plain,
  and models never convert through another model's dump.
- **Testing:** no redundant asyncio markers, and parametrized cases carry ids.
- **Typing:** string enums subclass the shared enum base, classmethods returning their class use
  `Self`, and `TypedDict` values are built through their constructor.

## Installation

List the package in the consuming repository's `test` group and pin a released tag as its source:

```toml
[dependency-groups]
test = ["python-lint-checkers"]

[tool.uv.sources]
python-lint-checkers = { git = "https://github.com/julien777z/python-config", tag = "lint-checkers-v0.1.0", subdirectory = "packages/lint-checkers" }
```

## Configure

Load every checker with one plugin:

```toml
[tool.pylint.main]
load-plugins = ["python_lint_checkers.all"]
```

Each checker module is also a plugin of its own, such as `python_lint_checkers.naming`, for loading
only some of them.

Run Pylint from the repository root. The checkers read a module's top-level directory, and whether
it belongs to the repository at all, against the working directory, as Pylint's own `source-roots`
does.

### Options

| Option | Plugin | Default | Effect |
| --- | --- | --- | --- |
| `shared-model-base` | `pydantic_rules` | empty | Qualified name of the base model application models subclass, such as `app_core.models.BaseModel`. Empty turns `plain-pydantic-model` off. |
| `shared-model-exempt-roots` | `pydantic_rules` | none | Top-level directories whose models keep `pydantic.BaseModel`, such as `scripts` and `tests`. |
| `shared-enum-base` | `typing_rules` | empty | Qualified name of the base application string enums subclass, such as `app_core.enums.BaseEnum`. Empty turns `str-enum-base` off. |
| `shared-enum-exempt-roots` | `typing_rules` | none | Top-level directories whose string enums keep `StrEnum`. |

```toml
[tool.pylint.pydantic-rules]
shared-model-base = "app_core.models.BaseModel"
shared-model-exempt-roots = ["scripts", "tests"]

[tool.pylint.typing-rules]
shared-enum-base = "app_core.enums.BaseEnum"
shared-enum-exempt-roots = ["scripts"]
```

The shared base model's own module, and the modules of its package it imports at run time, are never
reported for subclassing `pydantic.BaseModel`.

## Messages

`pylint --list-msgs-enabled` lists every message the plugins add, and `pylint --help-msg=<message>`
prints the rule behind one.
