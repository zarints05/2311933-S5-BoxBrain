"""
Talking to the database. Every query about boxes is written in this one class.
"""

import uuid

from sqlmodel import Session, or_, select

from app.boxes.models import Box


class BoxRepository:
    def __init__(self, session: Session):
        self.db = session

    def visible_to(self, user_id: int, household_ids: list[int]) -> list[Box]:
        """My own boxes, plus the boxes of my households, sorted by number."""
        query = select(Box).where(or_(Box.owner_id == user_id, Box.household_id.in_(household_ids)))
        return list(self.db.exec(query.order_by(Box.number)))

    def find(self, box_id: uuid.UUID) -> Box | None:
        return self.db.get(Box, box_id)

    def find_by_number(self, owner_id: int, number: int) -> Box | None:
        query = select(Box).where(Box.owner_id == owner_id, Box.number == number)
        return self.db.exec(query).first()

    def save(self, box: Box) -> Box:
        self.db.add(box)
        self.db.commit()
        self.db.refresh(box)
        return box

    def remove(self, box: Box) -> None:
        self.db.delete(box)
        self.db.commit()
