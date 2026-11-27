"""
Admin routes. The whole router needs the OPEN_DASHBOARD right (only admins have it),
and every route also asks for its own right from permissions.py.

Overview   GET  /api/v1/admin/stats
Users      GET  /api/v1/admin/users?search=&role=&status=&page=&size=
           GET  /api/v1/admin/users/{id}                 boxes, households, sign-ins, recent activity
           POST /api/v1/admin/users/{id}/ban             { reason }
           POST /api/v1/admin/users/{id}/unban
           PUT  /api/v1/admin/users/{id}/role            { role: "user" | "admin" }
           POST /api/v1/admin/users/{id}/sign-out        end all their sign-ins
           POST /api/v1/admin/users/ban-many             { ids, reason }
           POST /api/v1/admin/users/unban-many           { ids }
Content    GET  /api/v1/admin/boxes?search=&shared=&page=
           POST /api/v1/admin/boxes/delete               { ids }
           GET  /api/v1/admin/households?search=&page=
           POST /api/v1/admin/households/delete          { ids }
Log        GET  /api/v1/admin/events?kind=&search=&user_id=&page=
           GET  /api/v1/admin/security?days=
CSV        GET  /api/v1/admin/export/users.csv | boxes.csv | events.csv   (same filters as the lists)
"""

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response
from sqlmodel import Session

from app.accounts.models import User
from app.admin.repository import AdminRepository
from app.admin.schemas import BanBody, BanMany, BoxIds, RoleBody, UserIds
from app.admin.service import AdminService
from app.database import open_session
from app.events.log import EVENT_KINDS
from app.permissions import Right, needs

router = APIRouter(prefix="/api/v1/admin", tags=["admin"], dependencies=[Depends(needs(Right.OPEN_DASHBOARD))])

Page = Query(default=1, ge=1)
Size = Query(default=20, ge=1, le=100)
RoleFilter = Literal["user", "admin"] | None
StatusFilter = Literal["active", "banned"] | None
SharedFilter = Literal["yes", "no"] | None
KindFilter = Literal[EVENT_KINDS] | None  # type: ignore[valid-type]


def service_for(right: str):
    """Checks the admin's right for this route, then gives the route an AdminService."""

    def make(request: Request, admin: User = Depends(needs(right)), db: Session = Depends(open_session)) -> AdminService:
        return AdminService(AdminRepository(db), admin, request)

    return make


users_admin = service_for(Right.MANAGE_USERS)
moderator = service_for(Right.MODERATE)
log_reader = service_for(Right.READ_LOG)
exporter = service_for(Right.EXPORT)
dashboard = service_for(Right.OPEN_DASHBOARD)


def csv_reply(name: str, text: str) -> Response:
    return Response(text, media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{name}"'})


def filters_text(**filters) -> str:
    return ", ".join(f"{k}={v}" for k, v in filters.items() if v not in (None, ""))


# ---------- overview ----------


@router.get("/stats")
def stats(service: AdminService = Depends(dashboard)):
    return service.stats()


# ---------- users ----------


@router.get("/users")
def users(search: str = "", role: RoleFilter = None, status: StatusFilter = None, page: int = Page, size: int = Size,
          service: AdminService = Depends(users_admin)):
    return service.users(search, role, status, page, size)


@router.post("/users/ban-many")
def ban_many(data: BanMany, service: AdminService = Depends(users_admin)):
    return service.ban_many(data.ids, data.reason)


@router.post("/users/unban-many")
def unban_many(data: UserIds, service: AdminService = Depends(users_admin)):
    return service.unban_many(data.ids)


@router.get("/users/{user_id}")
def user_detail(user_id: int, service: AdminService = Depends(users_admin)):
    return service.user_detail(user_id)


@router.post("/users/{user_id}/ban", status_code=204)
def ban(user_id: int, data: BanBody, service: AdminService = Depends(users_admin)):
    service.ban(service.user_or_404(user_id), data.reason)


@router.post("/users/{user_id}/unban", status_code=204)
def unban(user_id: int, service: AdminService = Depends(users_admin)):
    service.unban(service.user_or_404(user_id))


@router.put("/users/{user_id}/role", status_code=204)
def change_role(user_id: int, data: RoleBody, service: AdminService = Depends(users_admin)):
    service.change_role(service.user_or_404(user_id), data.role)


@router.post("/users/{user_id}/sign-out")
def sign_out_everywhere(user_id: int, service: AdminService = Depends(users_admin)):
    return {"ended": service.end_sign_ins(service.user_or_404(user_id))}


# ---------- content ----------


@router.get("/boxes")
def boxes(search: str = "", shared: SharedFilter = None, page: int = Page, size: int = Size,
          service: AdminService = Depends(moderator)):
    return service.boxes(search, shared, page, size)


@router.post("/boxes/delete")
def delete_boxes(data: BoxIds, service: AdminService = Depends(moderator)):
    return service.delete_boxes(data.ids)


@router.get("/households")
def households(search: str = "", page: int = Page, size: int = Size, service: AdminService = Depends(moderator)):
    return service.households(search, page, size)


@router.post("/households/delete")
def delete_households(data: UserIds, service: AdminService = Depends(moderator)):
    return service.delete_households(data.ids)


# ---------- activity log and security ----------


@router.get("/events")
def events(kind: KindFilter = None, search: str = "", user_id: int | None = None, page: int = Page, size: int = Size,
           service: AdminService = Depends(log_reader)):
    return service.events(kind, search, user_id, page, size)


@router.get("/security")
def security(days: int = Query(default=7, ge=1, le=90), service: AdminService = Depends(log_reader)):
    return service.security(days)


# ---------- CSV exports (they use the same filters as the lists) ----------


@router.get("/export/users.csv")
def export_users(search: str = "", role: RoleFilter = None, status: StatusFilter = None, service: AdminService = Depends(exporter)):
    query = service.repo.users_query(search, role, status)
    columns = ["id", "name", "email", "role", "banned", "ban_reason", "joined_at"]
    return csv_reply("users.csv", service.export("users", query, columns, filters_text(search=search, role=role, status=status)))


@router.get("/export/boxes.csv")
def export_boxes(search: str = "", shared: SharedFilter = None, service: AdminService = Depends(exporter)):
    query = service.repo.boxes_query(search, shared)
    columns = ["id", "number", "label", "location", "owner_id", "household_id", "last_opened_on", "created_at"]
    return csv_reply("boxes.csv", service.export("boxes", query, columns, filters_text(search=search, shared=shared)))


@router.get("/export/events.csv")
def export_events(kind: KindFilter = None, search: str = "", user_id: int | None = None, service: AdminService = Depends(exporter)):
    query = service.repo.events_query(kind, search, user_id)
    columns = ["at", "kind", "user_id", "email", "note", "ip", "browser"]
    return csv_reply("events.csv", service.export("events", query, columns, filters_text(kind=kind, search=search, user_id=user_id)))
