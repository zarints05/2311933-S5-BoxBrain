"""
Tables for accounts.

users     one row per person. role is "user" or "admin".
sign_ins  one row each time someone logs in on a device. It holds the hash of that
          device's refresh token, so a sign-in can be listed and ended (logged out).
"""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.clock import now


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=80)
    email: str = Field(max_length=254, unique=True, index=True)  # saved in lowercase
    password_hash: str  # bcrypt hash, never the password itself
    role: str = Field(default="user", max_length=10)

    banned: bool = Field(default=False)
    ban_reason: str | None = Field(default=None, max_length=300)

    failed_logins: int = Field(default=0)  # wrong passwords in a row
    locked_until: datetime | None = Field(default=None)

    joined_at: datetime = Field(default_factory=now)


class SignIn(SQLModel, table=True):
    __tablename__ = "sign_ins"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    refresh_hash: str = Field(max_length=64, unique=True)  # SHA-256 of the refresh token
    ip: str = Field(default="", max_length=64)
    browser: str = Field(default="", max_length=60)
    started_at: datetime = Field(default_factory=now)
    last_used_at: datetime = Field(default_factory=now)
    expires_at: datetime
    ended_at: datetime | None = Field(default=None)  # set when logged out or revoked
