"""
Households: boxes shared by a family or flatmates.

households         one row per household, with its owner
household_members  everyone else in it, with their own switches
"""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.clock import now


class Household(SQLModel, table=True):
    __tablename__ = "households"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=80)
    owner_id: int = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=now)


class HouseholdMember(SQLModel, table=True):
    __tablename__ = "household_members"

    id: int | None = Field(default=None, primary_key=True)
    household_id: int = Field(foreign_key="households.id", index=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    can_add: bool = Field(default=True)
    can_edit: bool = Field(default=False)
    can_assign: bool = Field(default=False)
