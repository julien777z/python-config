import logging
from enum import StrEnum

import pydantic
import pytest

from app_core.models import BaseModel

log = logging.getLogger(__name__)

LIMIT = 3


class Status(StrEnum):
    """A record's status."""

    OPEN = "open"


class Record(pydantic.BaseModel):
    """A stored record."""

    name: str


class RecordResponse(BaseModel):
    """A record as the API returns it.

    It carries the record's name.
    """

    name: str


def first_open(statuses: list[Status]) -> Status | None:
    """Return the first open status."""

    for status in statuses:
        if status is Status.OPEN:
            return status

    return None


async def load_name() -> str:
    """Load a record's name."""

    name = "record"
    return name


async def show_record() -> RecordResponse:
    """Show a record."""

    return RecordResponse(name=await load_name())


# A record quirk
# that runs past
# two lines.
@pytest.mark.asyncio
async def test_record() -> None:
    """Test a record."""

    assert await load_name()
