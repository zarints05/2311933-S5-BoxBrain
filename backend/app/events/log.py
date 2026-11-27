"""
Writing to the activity log. Call write_event(...) whenever something worth remembering happens.
"""

from fastapi import Request
from sqlmodel import Session

from app.clock import browser_of, ip_of
from app.events.models import Event

# Every kind of event, in one place (the admin page uses the same list)
EVENT_KINDS = (
    "signup",
    "login",
    "login_failed",
    "logout",
    "profile_changed",
    "password_changed",
    "password_change_failed",
    "sign_in_ended",
    "role_changed",
    "banned",
    "unbanned",
    "box_deleted",
    "household_deleted",
    "exported",
)


def write_event(db: Session, request: Request, kind: str, user=None, email: str | None = None, note: str = "") -> None:
    db.add(
        Event(
            kind=kind,
            user_id=user.id if user else None,
            email=email or (user.email if user else None),
            note=note[:300],
            ip=ip_of(request),
            browser=browser_of(request),
        )
    )
    db.commit()
