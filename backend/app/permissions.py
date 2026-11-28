"""
RBAC: who may do what. Every permission rule in BoxBrain is in this one file.

1. Roles      "user" or "admin". ROLE_RIGHTS says what each role may do.
              A route asks for a right with  Depends(needs(Right.SOMETHING)).
2. Ownership  a box belongs to the person who added it. Other people's boxes are
              invisible (404), unless they share a household.
3. Households a shared space. The owner may do everything. Each member gets their own
              switches: can_add (add boxes), can_edit (edit boxes), can_assign (pick a keeper).
              Only the owner may rename, delete or manage members.
"""

from fastapi import Depends, HTTPException

from app.accounts.guards import current_user
from app.accounts.models import User

# ---------- 1. Roles ----------


class Right:
    ADD_BOXES = "add_boxes"
    MAKE_HOUSEHOLDS = "make_households"
    # admin only
    OPEN_DASHBOARD = "open_dashboard"  # see the admin numbers
    MANAGE_USERS = "manage_users"  # see users, ban, unban, change roles, end their sign-ins
    MODERATE = "moderate"  # see and delete anybody's boxes and households
    READ_LOG = "read_log"  # the activity log and the security view
    EXPORT = "export"  # download CSV files


EVERYONE = {Right.ADD_BOXES, Right.MAKE_HOUSEHOLDS}

ROLE_RIGHTS = {
    "user": EVERYONE,
    "admin": EVERYONE | {Right.OPEN_DASHBOARD, Right.MANAGE_USERS, Right.MODERATE, Right.READ_LOG, Right.EXPORT},
}


def needs(right: str):
    """Route guard:  user: User = Depends(needs(Right.MANAGE_USERS))"""

    def check(user: User = Depends(current_user)) -> User:
        if right not in ROLE_RIGHTS.get(user.role, set()):
            raise HTTPException(403, "You are not allowed to do this")
        return user

    return check


# ---------- 2 and 3. Households and boxes ----------

ADD, EDIT, ASSIGN, MANAGE = "add", "edit", "assign", "manage"


def household_rights(household, user: User, member) -> set[str]:
    """What `user` may do in this household. `member` is their membership row (or None)."""
    if household.owner_id == user.id:
        return {ADD, EDIT, ASSIGN, MANAGE}
    if member is None:
        return set()
    rights = set()
    if member.can_add:
        rights.add(ADD)
    if member.can_edit:
        rights.add(EDIT)
    if member.can_assign:
        rights.add(ASSIGN)
    return rights


def box_rights(box, user: User, rights_in_household: set[str], in_household: bool) -> set[str]:
    """What `user` may do with this box: "view", "edit", "delete", "assign"."""
    rights = set()
    if user.role == "admin" or box.owner_id == user.id:
        rights |= {"view", "edit", "delete"}
    if box.household_id is not None and in_household:
        rights.add("view")
        if EDIT in rights_in_household:
            rights.add("edit")
        if ASSIGN in rights_in_household:
            rights.add("assign")
        if MANAGE in rights_in_household:
            rights.add("delete")
    return rights


def must(rights: set[str], right: str, message: str) -> None:
    if right not in rights:
        raise HTTPException(403, message)
