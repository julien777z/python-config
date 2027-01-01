from pydantic import BaseModel, ConfigDict, Field


class SetupEnvConfig(BaseModel):
    """A project's [tool.setup-env] table."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    exported: frozenset[str] = frozenset()
    json_maps: frozenset[str] = Field(default=frozenset(), alias="json-maps")
    writer: str | None = None
