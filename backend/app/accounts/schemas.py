"""What the account routes accept and give back."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


def strong_enough(password: str) -> str:
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ValueError("needs at least one letter and one number")
    return password


class Register(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("cannot be empty")
        return value.strip()

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("password")
    @classmethod
    def check_strength(cls, value: str) -> str:
        return strong_enough(value)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=64)

    @field_validator("email")
    @classmethod
    def lower_email(cls, value: str) -> str:
        return value.lower()


class RefreshBody(BaseModel):
    refresh_token: str = Field(min_length=10)


class NameChange(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("cannot be empty")
        return value.strip()


class PasswordChange(BaseModel):
    old_password: str = Field(min_length=1, max_length=64)
    new_password: str = Field(min_length=8, max_length=64)

    @field_validator("new_password")
    @classmethod
    def check_strength(cls, value: str) -> str:
        return strong_enough(value)


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    joined_at: datetime


class Tokens(BaseModel):
    access_token: str
    refresh_token: str
    user: UserOut


class SignInOut(BaseModel):
    id: int
    ip: str
    browser: str
    started_at: datetime
    last_used_at: datetime
    this_device: bool
