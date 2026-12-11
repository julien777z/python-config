import pydantic


class Stamp(pydantic.BaseModel):
    """When a model last changed."""

    changed_at: str
