# Python Lint Checkers

Pylint plugins enforcing the shared Python rules that Ruff and Pyright cannot express.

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
