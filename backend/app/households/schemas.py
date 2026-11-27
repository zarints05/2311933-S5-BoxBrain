"""What the household routes accept and give back."""

from pydantic import BaseModel, EmailStr, Field, field_validator


class HouseholdName(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def trim(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("cannot be empty")
        return value.strip()


class Switches(BaseModel):
    can_add: bool = True
    can_edit: bool = False
    can_assign: bool = False


class NewMember(Switches):
    email: EmailStr


class MemberOut(BaseModel):
    user_id: int
    name: str
    email: str
    is_owner: bool
    can_add: bool
    can_edit: bool
    can_assign: bool


class HouseholdOut(BaseModel):
    id: int
    name: str
    owner_id: int
    my_rights: list[str]  # add, edit, assign, manage
    members: list[MemberOut]
