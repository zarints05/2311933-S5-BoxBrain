"""
The `boxes` table. Each row is one real box, and it belongs to the person who added it.
"""

import uuid
from datetime import date, datetime

from sqlmodel import Field, SQLModel

from app.clock import now


class Box(SQLModel, table=True):
    __tablename__ = "boxes"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    number: int = Field(index=True)  # the number written on the box; unique per owner
    label: str = Field(max_length=200)
    location: str = Field(max_length=200)
    contents: str = Field(default="", max_length=2000)  # one item per line
    notes: str | None = Field(default=None, max_length=1000)
    last_opened_on: date

    owner_id: int = Field(foreign_key="users.id", index=True)  # who added it
    household_id: int | None = Field(default=None, foreign_key="households.id", index=True)  # shared, or None
    keeper_id: int | None = Field(default=None, foreign_key="users.id")  # household member looking after it

    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)


# Kept so old imports still work
now_in_utc = now
