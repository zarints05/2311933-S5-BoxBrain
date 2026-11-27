"""
The admin dashboard's work.

Safety rules (the server enforces them, whatever the page shows):
  - An admin can't change their own role.
  - An admin can't be banned, not even by another admin.
  - A banned user is logged out everywhere at once, and guards.py refuses their next request.
"""

import csv
import io
from datetime import timedelta

from fastapi import HTTPException, Request

from app.accounts.models import User
from app.accounts.repository import AccountRepository
from app.admin.repository import AdminRepository
from app.boxes.models import Box
from app.clock import now
from app.events.log import write_event
from app.events.models import Event
from app.households.models import Household
from app.households.repository import HouseholdRepository

PRIVATE_FIELDS = {"password_hash"}  # never sent to the browser, not even to an admin


def public(user: User) -> dict:
    return user.model_dump(exclude=PRIVATE_FIELDS)


class AdminService:
    def __init__(self, repo: AdminRepository, admin: User, request: Request):
        self.repo = repo
        self.admin = admin
        self.request = request
        self.accounts = AccountRepository(repo.db)

    def log(self, kind: str, note: str):
        write_event(self.repo.db, self.request, kind, user=self.admin, note=note)

    def user_or_404(self, user_id: int) -> User:
        user = self.repo.db.get(User, user_id)
        if user is None:
            raise HTTPException(404, "User not found")
        return user

    # ---------- overview ----------

    def stats(self) -> dict:
        week_ago = now() - timedelta(days=7)
        day_ago = now() - timedelta(days=1)
        r = self.repo
        return {
            "users": r.count(r.users_query()),
            "admins": r.count(r.users_query(role="admin")),
            "banned": r.count(r.users_query(status="banned")),
            "boxes": r.count(r.boxes_query()),
            "households": r.count(r.households_query()),
            "new_users_7d": r.new_since(User, User.joined_at, week_ago),
            "new_boxes_7d": r.new_since(Box, Box.created_at, week_ago),
            "new_households_7d": r.new_since(Household, Household.created_at, week_ago),
            "failed_logins_24h": r.count(r.events_query(kind="login_failed").where(Event.at >= day_ago)),
            "open_sign_ins": r.open_sign_in_count(),
        }

    # ---------- users ----------

    def users(self, search: str, role: str | None, status: str | None, page: int, size: int) -> dict:
        query = self.repo.users_query(search, role, status)
        rows = self.repo.page(query, page, size)
        return {"total": self.repo.count(query), "page": page, "size": size, "items": [public(u) for u in rows]}

    def user_detail(self, user_id: int) -> dict:
        user = self.user_or_404(user_id)
        households = []
        for h in self.repo.households_of(user.id):
            households.append({"id": h.id, "name": h.name, "is_owner": h.owner_id == user.id})
        return {
            "user": public(user),
            "boxes": [b.model_dump() for b in self.repo.boxes_of(user.id)],
            "households": households,
            "sign_ins": [s.model_dump(exclude={"refresh_hash"}) for s in self.accounts.open_sign_ins(user.id)],
            "events": [e.model_dump() for e in self.repo.recent_events_of(user)],
        }

    def ban(self, user: User, reason: str) -> None:
        if user.role == "admin":
            raise HTTPException(403, "Admins can't be banned")
        user.banned, user.ban_reason = True, reason
        self.accounts.save(user)
        ended = self.accounts.end_all_sign_ins(user.id)  # logged out on every device
        self.log("banned", f"{user.email}: {reason} ({ended} sign-in(s) ended)")

    def unban(self, user: User) -> None:
        user.banned, user.ban_reason = False, None
        self.accounts.save(user)
        self.log("unbanned", user.email)

    def ban_many(self, ids: list[int], reason: str) -> dict:
        return self.for_each_user(ids, lambda user: self.ban(user, reason))

    def unban_many(self, ids: list[int]) -> dict:
        return self.for_each_user(ids, self.unban)

    def for_each_user(self, ids: list[int], action) -> dict:
        """Run the same action on many users. One refusal doesn't stop the others."""
        done, skipped = [], []
        for user_id in dict.fromkeys(ids):  # the same id twice counts once
            try:
                action(self.user_or_404(user_id))
                done.append(user_id)
            except HTTPException as refusal:
                skipped.append({"id": user_id, "reason": refusal.detail})
        return {"done": done, "skipped": skipped}

    def change_role(self, user: User, role: str) -> None:
        if user.id == self.admin.id:
            raise HTTPException(403, "You can't change your own role")
        if role == "admin" and user.banned:
            raise HTTPException(400, "Unban the user before making them an admin")
        old = user.role
        user.role = role
        self.accounts.save(user)
        self.log("role_changed", f"{user.email}: {old} -> {role}")

    def end_sign_ins(self, user: User) -> int:
        ended = self.accounts.end_all_sign_ins(user.id)
        self.log("sign_in_ended", f"{user.email}: {ended} sign-in(s) ended by an admin")
        return ended

    # ---------- content ----------

    def boxes(self, search: str, shared: str | None, page: int, size: int) -> dict:
        query = self.repo.boxes_query(search, shared)
        rows = self.repo.page(query, page, size)
        emails = self.repo.emails_by_id({b.owner_id for b in rows})
        names = self.repo.household_names({b.household_id for b in rows if b.household_id})
        items = [
            {**b.model_dump(), "owner_email": emails.get(b.owner_id), "household_name": names.get(b.household_id)}
            for b in rows
        ]
        return {"total": self.repo.count(query), "page": page, "size": size, "items": items}

    def delete_boxes(self, ids: list) -> dict:
        done, skipped = [], []
        for box_id in dict.fromkeys(ids):
            box = self.repo.db.get(Box, box_id)
            if box is None:
                skipped.append({"id": str(box_id), "reason": "Box not found"})
                continue
            note = f"box {box.number} ({box.label}) deleted by an admin"
            self.repo.db.delete(box)
            self.repo.db.commit()
            self.log("box_deleted", note)
            done.append(str(box_id))
        return {"done": done, "skipped": skipped}

    def households(self, search: str, page: int, size: int) -> dict:
        query = self.repo.households_query(search)
        rows = self.repo.page(query, page, size)
        emails = self.repo.emails_by_id({h.owner_id for h in rows})
        items = [
            {
                **h.model_dump(),
                "owner_email": emails.get(h.owner_id),
                "members": self.repo.member_count(h.id),
                "boxes": self.repo.box_count(h.id),
            }
            for h in rows
        ]
        return {"total": self.repo.count(query), "page": page, "size": size, "items": items}

    def delete_households(self, ids: list[int]) -> dict:
        households = HouseholdRepository(self.repo.db)
        done, skipped = [], []
        for household_id in dict.fromkeys(ids):
            household = households.find(household_id)
            if household is None:
                skipped.append({"id": household_id, "reason": "Household not found"})
                continue
            name = household.name
            households.delete(household)  # its boxes stay, as personal boxes of whoever added them
            self.log("household_deleted", f"{name} deleted by an admin")
            done.append(household_id)
        return {"done": done, "skipped": skipped}

    # ---------- activity and security ----------

    def events(self, kind: str | None, search: str, user_id: int | None, page: int, size: int) -> dict:
        query = self.repo.events_query(kind, search, user_id)
        rows = self.repo.page(query, page, size)
        return {"total": self.repo.count(query), "page": page, "size": size, "items": [e.model_dump() for e in rows]}

    def security(self, days: int) -> dict:
        since = now() - timedelta(days=days)
        return {
            "days": days,
            "by_ip": [{"ip": ip, "fails": n, "last": last} for ip, n, last in self.repo.failed_logins_by(Event.ip, since)],
            "by_account": [
                {"email": email, "fails": n, "last": last} for email, n, last in self.repo.failed_logins_by(Event.email, since)
            ],
            "locked": [{"id": u.id, "email": u.email, "locked_until": u.locked_until} for u in self.repo.locked_users()],
        }

    # ---------- CSV ----------

    def export(self, what: str, query, columns: list[str], filters: str) -> str:
        rows = list(self.repo.db.exec(query))
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([getattr(row, column) for column in columns])
        self.log("exported", f"{what}.csv, {len(rows)} row(s), filters: {filters or 'none'}")
        return out.getvalue()
