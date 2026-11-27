"""
The activity log: every login, failed login, ban, delete, export... is one row.
"""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.clock import now


class Event(SQLModel, table=True):
    __tablename__ = "events"

    id: int | None = Field(default=None, primary_key=True)
    kind: str = Field(max_length=30, index=True)  # e.g. "login", "login_failed", "banned"
    user_id: int | None = Field(default=None, index=True)  # who did it, if we know
    email: str | None = Field(default=None, max_length=254)
    note: str = Field(default="", max_length=300)
    ip: str = Field(default="", max_length=64)
    browser: str = Field(default="", max_length=60)
    at: datetime = Field(default_factory=now, index=True)
