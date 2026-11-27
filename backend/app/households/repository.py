"""All database queries about households and their members."""

from sqlmodel import Session, or_, select

from app.boxes.models import Box
from app.households.models import Household, HouseholdMember


class HouseholdRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, row):
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def find(self, household_id: int) -> Household | None:
        return self.db.get(Household, household_id)

    def membership(self, household_id: int, user_id: int) -> HouseholdMember | None:
        query = select(HouseholdMember).where(
            HouseholdMember.household_id == household_id, HouseholdMember.user_id == user_id
        )
        return self.db.exec(query).first()

    def members(self, household_id: int) -> list[HouseholdMember]:
        return list(self.db.exec(select(HouseholdMember).where(HouseholdMember.household_id == household_id)))

    def mine(self, user_id: int) -> list[Household]:
        """Households I own or belong to."""
        member_of = select(HouseholdMember.household_id).where(HouseholdMember.user_id == user_id)
        return list(self.db.exec(select(Household).where(or_(Household.owner_id == user_id, Household.id.in_(member_of)))))

    def delete(self, household: Household) -> None:
        """Delete the household. Its boxes go back to being personal boxes of whoever added them."""
        for box in self.db.exec(select(Box).where(Box.household_id == household.id)):
            box.household_id = None
            box.keeper_id = None
            self.db.add(box)
        for member in self.members(household.id):
            self.db.delete(member)
        self.db.delete(household)
        self.db.commit()
