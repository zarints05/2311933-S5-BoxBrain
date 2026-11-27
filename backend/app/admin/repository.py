"""
Every database query the admin dashboard needs.

The *_query() methods build a filtered query but don't run it. The list pages and the CSV
exports both use them, so an export always holds exactly what the admin sees on screen.
"""

from datetime import datetime

from sqlmodel import Session, func, or_, select

from app.accounts.models import SignIn, User
from app.boxes.models import Box
from app.clock import now
from app.events.models import Event
from app.households.models import Household, HouseholdMember


class AdminRepository:
    def __init__(self, db: Session):
        self.db = db

    # ---------- counting and paging ----------

    def count(self, query) -> int:
        return self.db.exec(select(func.count()).select_from(query.subquery())).one()

    def page(self, query, page: int, size: int) -> list:
        return list(self.db.exec(query.offset((page - 1) * size).limit(size)))

    # ---------- filtered lists ----------

    def users_query(self, search: str = "", role: str | None = None, status: str | None = None):
        query = select(User)
        if search:
            query = query.where(or_(User.name.ilike(f"%{search}%"), User.email.ilike(f"%{search}%")))
        if role:
            query = query.where(User.role == role)
        if status == "banned":
            query = query.where(User.banned == True)  # noqa: E712
        elif status == "active":
            query = query.where(User.banned == False)  # noqa: E712
        return query.order_by(User.id)

    def boxes_query(self, search: str = "", shared: str | None = None):
        query = select(Box)
        if search:
            pattern = f"%{search}%"
            query = query.where(or_(Box.label.ilike(pattern), Box.location.ilike(pattern), Box.contents.ilike(pattern)))
        if shared == "yes":
            query = query.where(Box.household_id != None)  # noqa: E711
        elif shared == "no":
            query = query.where(Box.household_id == None)  # noqa: E711
        return query.order_by(Box.created_at.desc())

    def households_query(self, search: str = ""):
        query = select(Household)
        if search:
            query = query.where(Household.name.ilike(f"%{search}%"))
        return query.order_by(Household.created_at.desc())

    def events_query(self, kind: str | None = None, search: str = "", user_id: int | None = None):
        query = select(Event)
        if kind:
            query = query.where(Event.kind == kind)
        if search:
            pattern = f"%{search}%"
            query = query.where(or_(Event.email.ilike(pattern), Event.note.ilike(pattern), Event.ip.ilike(pattern)))
        if user_id is not None:
            query = query.where(Event.user_id == user_id)
        return query.order_by(Event.at.desc())

    # ---------- numbers ----------

    def new_since(self, model, column, since: datetime) -> int:
        return self.count(select(model).where(column >= since))

    def open_sign_in_count(self) -> int:
        return self.count(select(SignIn).where(SignIn.ended_at == None, SignIn.expires_at > now()))  # noqa: E711

    # ---------- one user ----------

    def boxes_of(self, user_id: int) -> list[Box]:
        return list(self.db.exec(select(Box).where(Box.owner_id == user_id).order_by(Box.number)))

    def households_of(self, user_id: int) -> list[Household]:
        member_of = select(HouseholdMember.household_id).where(HouseholdMember.user_id == user_id)
        query = select(Household).where(or_(Household.owner_id == user_id, Household.id.in_(member_of)))
        return list(self.db.exec(query))

    def recent_events_of(self, user: User, limit: int = 20) -> list[Event]:
        query = select(Event).where(or_(Event.user_id == user.id, Event.email == user.email)).order_by(Event.at.desc())
        return list(self.db.exec(query.limit(limit)))

    # ---------- names for the content lists ----------

    def emails_by_id(self, user_ids: set[int]) -> dict[int, str]:
        if not user_ids:
            return {}
        return {u.id: u.email for u in self.db.exec(select(User).where(User.id.in_(user_ids)))}

    def household_names(self, household_ids: set[int]) -> dict[int, str]:
        if not household_ids:
            return {}
        return {h.id: h.name for h in self.db.exec(select(Household).where(Household.id.in_(household_ids)))}

    def member_count(self, household_id: int) -> int:
        return self.count(select(HouseholdMember).where(HouseholdMember.household_id == household_id)) + 1  # + owner

    def box_count(self, household_id: int) -> int:
        return self.count(select(Box).where(Box.household_id == household_id))

    # ---------- security ----------

    def failed_logins_by(self, column, since: datetime, limit: int = 20) -> list[tuple[str, int, datetime]]:
        """Failed logins grouped by IP or by email: (value, how many, last time), most first."""
        query = (
            select(column, func.count(Event.id), func.max(Event.at))
            .where(Event.kind == "login_failed", Event.at >= since)
            .group_by(column)
            .order_by(func.count(Event.id).desc())
            .limit(limit)
        )
        return list(self.db.exec(query))

    def locked_users(self) -> list[User]:
        return list(self.db.exec(select(User).where(User.locked_until > now())))
