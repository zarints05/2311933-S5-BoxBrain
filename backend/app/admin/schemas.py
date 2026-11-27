"""What the admin routes accept."""

import uuid
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class BanBody(BaseModel):
    reason: str = Field(min_length=1, max_length=300)

    @field_validator("reason")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("cannot be empty")
        return value.strip()


class BanMany(BanBody):
    ids: list[int] = Field(min_length=1, max_length=100)


class UserIds(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=100)


class BoxIds(BaseModel):
    ids: list[uuid.UUID] = Field(min_length=1, max_length=100)


class RoleBody(BaseModel):
    role: Literal["user", "admin"]
