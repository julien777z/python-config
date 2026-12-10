from enum import StrEnum

from pydantic import BaseModel


class Command(StrEnum):
    """A command the tool runs."""

    RUN = "run"


class ToolOptions(BaseModel):
    """Options the tool runs with."""

    verbose: bool
