"""
Household rules.

- Anyone may start a household and becomes its owner.
- Only the owner ("manage") may rename it, delete it, add or remove members and change their switches.
- A member may leave by themselves.
- Only members (and admins) can open a household; for anyone else it does not exist (404).
"""

from fastapi import HTTPException, Request
from sqlmodel import select

from app.accounts.models import User
from app.events.log import write_event
from app.households.models import Household, HouseholdMember
from app.households.repository import HouseholdRepository
from app.households.schemas import HouseholdName, NewMember, Switches
from app.permissions import MANAGE, household_rights, must


class HouseholdService:
    def __init__(self, repo: HouseholdRepository, user: User):
        self.repo = repo
        self.user = user

    def rights(self, household: Household) -> set[str]:
        return household_rights(household, self.user, self.repo.membership(household.id, self.user.id))

    def find_or_404(self, household_id: int) -> Household:
        household = self.repo.find(household_id)
        if household is None or (not self.rights(household) and self.user.role != "admin"):
            raise HTTPException(404, "Household not found")
        return household

    def describe(self, household: Household) -> dict:
        owner = self.repo.db.get(User, household.owner_id)
        members = [
            {"user_id": owner.id, "name": owner.name, "email": owner.email, "is_owner": True,
             "can_add": True, "can_edit": True, "can_assign": True}
        ]
        for m in self.repo.members(household.id):
            person = self.repo.db.get(User, m.user_id)
            members.append(
                {"user_id": person.id, "name": person.name, "email": person.email, "is_owner": False,
                 "can_add": m.can_add, "can_edit": m.can_edit, "can_assign": m.can_assign}
            )
        return {**household.model_dump(), "my_rights": sorted(self.rights(household)), "members": members}

    def my_households(self) -> list[dict]:
        return [self.describe(h) for h in self.repo.mine(self.user.id)]

    def create(self, data: HouseholdName) -> dict:
        return self.describe(self.repo.save(Household(name=data.name, owner_id=self.user.id)))

    def rename(self, household: Household, data: HouseholdName) -> dict:
        must(self.rights(household), MANAGE, "Only the owner can rename the household")
        household.name = data.name
        return self.describe(self.repo.save(household))

    def delete(self, household: Household, request: Request) -> None:
        must(self.rights(household), MANAGE, "Only the owner can delete the household")
        write_event(self.repo.db, request, "household_deleted", user=self.user, note=household.name)
        self.repo.delete(household)

    def add_member(self, household: Household, data: NewMember) -> dict:
        must(self.rights(household), MANAGE, "Only the owner can add members")
        person = self.repo.db.exec(select(User).where(User.email == data.email)).first()
        if person is None:
            raise HTTPException(404, "No account with this email")
        if person.id == household.owner_id or self.repo.membership(household.id, person.id):
            raise HTTPException(409, "Already in this household")
        self.repo.save(HouseholdMember(household_id=household.id, user_id=person.id, **data.model_dump(exclude={"email"})))
        return self.describe(household)

    def change_member(self, household: Household, user_id: int, data: Switches) -> dict:
        must(self.rights(household), MANAGE, "Only the owner can change permissions")
        member = self.repo.membership(household.id, user_id)
        if member is None:
            raise HTTPException(404, "Not a member")
        member.can_add, member.can_edit, member.can_assign = data.can_add, data.can_edit, data.can_assign
        self.repo.save(member)
        return self.describe(household)

    def remove_member(self, household: Household, user_id: int) -> None:
        if user_id != self.user.id:  # leaving by yourself is always allowed
            must(self.rights(household), MANAGE, "Only the owner can remove members")
        member = self.repo.membership(household.id, user_id)
        if member is None:
            raise HTTPException(404, "Not a member")
        self.repo.db.delete(member)
        self.repo.db.commit()
