import pydantic

from app_core.stamps import Stamp


class BaseModel(pydantic.BaseModel):
    """The base every application model subclasses."""

    stamp: Stamp | None = None
