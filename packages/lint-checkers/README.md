# python-lint-checkers

Pylint plugins enforcing the shared Python rules that Ruff and Pyright cannot express: comment and
docstring shape, blank-line layout, naming, constants, control flow, typing, Pydantic, FastAPI and
pytest conventions.

## Install

Pin a released tag in the consuming repository's development dependencies:

```toml
[dependency-groups]
dev = [
    "python-lint-checkers @ git+https://github.com/julien777z/python-config@lint-checkers-v0.1.0#subdirectory=packages/lint-checkers",
]
```

With Poetry:

```toml
[tool.poetry.group.dev.dependencies]
python-lint-checkers = { git = "https://github.com/julien777z/python-config", tag = "lint-checkers-v0.1.0", subdirectory = "packages/lint-checkers" }
```

The repository is private, so every machine that installs the package needs Git credentials that
can read it. In GitHub Actions, create a read-only token for it and route GitHub URLs through the
token before installing:

```yaml
- name: Create Private Repository Read Token
  id: token
  uses: actions/create-github-app-token@v3
  with:
    client-id: ${{ vars.PRIVATE_REPOSITORY_CLIENT_ID }}
    private-key: ${{ secrets.PRIVATE_REPOSITORY_APP_KEY }}
    owner: ${{ github.repository_owner }}
    repositories: python-config
    permission-contents: read

- name: Authenticate Private Repository Dependencies
  env:
    PRIVATE_REPOSITORY_TOKEN: ${{ steps.token.outputs.token }}
  run: git config --global url."https://x-access-token:${PRIVATE_REPOSITORY_TOKEN}@github.com/".insteadOf "https://github.com/"
```

The GitHub App must be installed on `python-config` with read access to its contents. Locally, an
authenticated `gh` (`gh auth setup-git`) or SSH credentials for GitHub are enough.

## Configure

List the plugins in `load-plugins`:

```toml
[tool.pylint.main]
load-plugins = [
    "python_lint_checkers.comments",
    "python_lint_checkers.constants",
    "python_lint_checkers.control_flow",
    "python_lint_checkers.docstrings",
    "python_lint_checkers.fastapi_rules",
    "python_lint_checkers.layout",
    "python_lint_checkers.naming",
    "python_lint_checkers.pydantic_rules",
    "python_lint_checkers.testing_rules",
    "python_lint_checkers.typing_rules",
]
```

Run Pylint from the repository root. The checkers read a module's top-level directory, and whether
it belongs to the repository at all, against the working directory, as Pylint's own `source-roots`
does.

### Options

| Option | Plugin | Default | Effect |
| --- | --- | --- | --- |
| `shared-model-base` | `pydantic_rules` | empty | Qualified name of the base model application models subclass, such as `app_core.models.BaseModel`. Empty turns `plain-pydantic-model` off. |
| `shared-model-exempt-roots` | `pydantic_rules` | none | Top-level directories whose models keep `pydantic.BaseModel`, such as `scripts` and `tests`. |
| `shared-enum-base` | `typing_rules` | empty | Class name of the base application string enums subclass, such as `BaseEnum`. Empty turns `str-enum-base` off. |
| `shared-enum-exempt-roots` | `typing_rules` | none | Top-level directories whose string enums keep `StrEnum`. |

```toml
[tool.pylint.pydantic-rules]
shared-model-base = "app_core.models.BaseModel"
shared-model-exempt-roots = ["scripts", "tests"]

[tool.pylint.typing-rules]
shared-enum-base = "BaseEnum"
shared-enum-exempt-roots = ["scripts"]
```

The shared base model's own module, and the modules of its package it imports at run time, are never
reported for subclassing `pydantic.BaseModel`.

## Messages

| Plugin | Checker | Messages |
| --- | --- | --- |
| `comments` | `comment-shape` | `inline-suppression`, `decorative-comment`, `comment-too-long`, `comment-before-code` |
| `constants` | `constants` | `uncompiled-regex`, `http-status-literal`, `constant-without-final` |
| `control_flow` | `control-flow` | `find-first-loop`, `if-dispatch` |
| `docstrings` | `docstring-shape` | `docstring-too-long`, `module-docstring` |
| `fastapi_rules` | `fastapi-rules` | `awaited-response-argument`, `route-metadata`, `router-name`, `multiple-routers` |
| `layout` | `file-layout` | `missing-blank-before-exit`, `missing-blank-after-docstring`, `missing-blank-after-multiline-statement`, `missing-blank-after-block`, `init-implementation` |
| `naming` | `naming` | `leading-underscore-name`, `logger-name`, `typed-dict-suffix` |
| `pydantic_rules` | `pydantic-rules` | `description-only-field`, `lambda-validator`, `plain-pydantic-model`, `model-dump-copy` |
| `testing_rules` | `testing-rules` | `asyncio-mark`, `parametrize-without-ids` |
| `typing_rules` | `typing-rules` | `str-enum-base`, `classmethod-self-return`, `typed-dict-literal` |

`pylint --help-msg=<message>` prints the rule behind each message.

## Release

1. Raise `version` in this package's `pyproject.toml` by semantic versioning: a new message or a
   message reporting more code is a minor release before 1.0 and a major one after it.
2. Merge the change to `main`.
3. Tag the merge commit `lint-checkers-v<version>` and push the tag:
   `git tag lint-checkers-v0.2.0 && git push origin lint-checkers-v0.2.0`.
4. Move each consumer's pin to the new tag.
