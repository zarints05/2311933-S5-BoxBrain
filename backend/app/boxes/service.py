"""
The rules of BoxBrain.

  1. You only see your own boxes and the boxes of your households (others: 404).
  2. What you may do with a box comes from permissions.box_rights().
  3. Box numbers are unique per person. "Last opened" can't be in the future.
"""

import uuid
from datetime import date, timedelta

from fastapi import HTTPException, Request

from app.accounts.models import User
from app.boxes.models import Box
from app.boxes.repository import BoxRepository
from app.boxes.schemas import BoxChanges, NewBox
from app.clock import now
from app.events.log import write_event
from app.households.repository import HouseholdRepository
from app.permissions import ADD, box_rights, household_rights, must


class BoxService:
    def __init__(self, repository: BoxRepository, user: User):
        self.repository = repository
        self.households = HouseholdRepository(repository.db)
        self.user = user

    def rights_for(self, box: Box) -> set[str]:
        in_household, rights_in_household = False, set()
        if box.household_id is not None:
            household = self.households.find(box.household_id)
            if household:
                rights_in_household = household_rights(household, self.user, self.households.membership(household.id, self.user.id))
                in_household = household.owner_id == self.user.id or self.households.membership(household.id, self.user.id) is not None
        return box_rights(box, self.user, rights_in_household, in_household)

    def with_rights(self, box: Box) -> dict:
        return {**box.model_dump(), "rights": sorted(self.rights_for(box))}

    def list_boxes(self) -> list[dict]:
        household_ids = [h.id for h in self.households.mine(self.user.id)]
        return [self.with_rights(box) for box in self.repository.visible_to(self.user.id, household_ids)]

    def get_box(self, box_id: uuid.UUID) -> Box:
        box = self.repository.find(box_id)
        # Someone else's box answers 404, so nobody can even find out that it exists
        if box is None or "view" not in self.rights_for(box):
            raise HTTPException(404, "Box not found")
        return box

    def add_box(self, data: NewBox) -> dict:
        if data.household_id is not None:
            household = self.households.find(data.household_id)
            if household is None:
                raise HTTPException(404, "Household not found")
            rights = household_rights(household, self.user, self.households.membership(household.id, self.user.id))
            must(rights, ADD, "You may not add boxes to this household")
        self.number_must_be_free(data.number)
        self.date_must_not_be_future(data.last_opened_on)
        box = self.repository.save(Box(**data.model_dump(), owner_id=self.user.id))
        return self.with_rights(box)

    def change_box(self, box: Box, data: BoxChanges) -> dict:
        must(self.rights_for(box), "edit", "You may not edit this box")
        changes = data.model_dump(exclude_unset=True)
        if "number" in changes and changes["number"] != box.number:
            self.number_must_be_free(changes["number"])
        if "last_opened_on" in changes:
            self.date_must_not_be_future(changes["last_opened_on"])
        for field, value in changes.items():
            setattr(box, field, value)
        box.updated_at = now()
        return self.with_rights(self.repository.save(box))

    def set_keeper(self, box: Box, keeper_id: int | None) -> dict:
        must(self.rights_for(box), "assign", "You may not choose a keeper for this box")
        if keeper_id is not None:
            household = self.households.find(box.household_id)
            if keeper_id != household.owner_id and self.households.membership(household.id, keeper_id) is None:
                raise HTTPException(400, "The keeper must be in the household")
        box.keeper_id = keeper_id
        return self.with_rights(self.repository.save(box))

    def delete_box(self, box: Box, request: Request) -> None:
        must(self.rights_for(box), "delete", "You may not delete this box")
        note = f"box {box.number} ({box.label})"
        self.repository.remove(box)
        write_event(self.repository.db, request, "box_deleted", user=self.user, note=note)

    # ---- the rules ----

    def number_must_be_free(self, number: int):
        if self.repository.find_by_number(self.user.id, number):
            raise HTTPException(409, f"You already have a box number {number}")

    def date_must_not_be_future(self, day: date):
        if day > date.today() + timedelta(days=1):  # one day of slack: the server runs on UTC
            raise HTTPException(409, "The last opened date cannot be in the future")
