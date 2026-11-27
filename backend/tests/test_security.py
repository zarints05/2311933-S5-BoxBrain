"""
Security tests: login, token rejection and RBAC rules.
Run from the backend folder:  python -m pytest
They use a temporary SQLite file, never the real database.
"""

import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(tempfile.mkdtemp()) / "test.db")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import jwt  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session  # noqa: E402

from app.accounts.models import User  # noqa: E402
from app.clock import now  # noqa: E402
from app.config import token_secret  # noqa: E402
from app.database import engine  # noqa: E402
from main import app  # noqa: E402

client = TestClient(app)
BOX = {"number": 1, "label": "Books", "location": "Shelf", "contents": "", "notes": None, "last_opened_on": "2026-11-01"}
counter = 0


def make_user(role="user"):
    """Register a new user; returns (tokens, headers)."""
    global counter
    counter += 1
    email = f"person{counter}@example.com"
    tokens = client.post("/api/v1/auth/register", json={"name": "P", "email": email, "password": "secret123"}).json()
    if role == "admin":
        with Session(engine) as db:
            user = db.get(User, tokens["user"]["id"])
            user.role = "admin"
            db.add(user)
            db.commit()
    return tokens, {"Authorization": f"Bearer {tokens['access_token']}"}


# ---------- Login and tokens ----------


def test_login_with_right_and_wrong_password():
    tokens, _ = make_user()
    email = tokens["user"]["email"]
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-one1"}).status_code == 401


def test_no_token_and_fake_token_get_401():
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer not.a.token"}).status_code == 401


def test_expired_token_gets_401():
    tokens, _ = make_user()
    claims = jwt.decode(tokens["access_token"], token_secret(), algorithms=["HS256"])
    old = jwt.encode({**claims, "exp": now() - timedelta(minutes=1)}, token_secret(), algorithm="HS256")
    answer = client.get("/api/v1/me", headers={"Authorization": f"Bearer {old}"})
    assert answer.status_code == 401 and answer.json()["detail"] == "Token expired"


def test_refresh_token_works_only_once_and_logout_ends_the_session():
    tokens, headers = make_user()
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401

    fresh = client.post("/api/v1/auth/login", json={"email": tokens["user"]["email"], "password": "secret123"}).json()
    client.post("/api/v1/auth/logout", json={"refresh_token": fresh["refresh_token"]})
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {fresh['access_token']}"}).status_code == 401


# ---------- RBAC ----------


def test_users_cannot_see_each_others_boxes():
    _, ann = make_user()
    _, bob = make_user()
    box_id = client.post("/api/v1/boxes", json=BOX, headers=ann).json()["id"]
    assert client.get(f"/api/v1/boxes/{box_id}", headers=bob).status_code == 404
    assert client.delete(f"/api/v1/boxes/{box_id}", headers=bob).status_code == 404


def test_normal_user_cannot_use_admin_routes():
    _, user = make_user()
    assert client.get("/api/v1/admin/users", headers=user).status_code == 403


def test_household_switches_and_owner_only_actions():
    _, owner = make_user()
    helper_tokens, helper = make_user()
    household = client.post("/api/v1/households", json={"name": "Home"}, headers=owner).json()
    url = f"/api/v1/households/{household['id']}"
    client.post(f"{url}/members", json={"email": helper_tokens["user"]["email"], "can_add": True, "can_edit": False}, headers=owner)

    box_id = client.post("/api/v1/boxes", json={**BOX, "household_id": household["id"]}, headers=owner).json()["id"]
    assert client.get(f"/api/v1/boxes/{box_id}", headers=helper).status_code == 200  # members can see it
    assert client.patch(f"/api/v1/boxes/{box_id}", json={"label": "X"}, headers=helper).status_code == 403  # no can_edit
    assert client.patch(url, json={"name": "Mine"}, headers=helper).status_code == 403  # only the owner renames
    assert client.delete(url, headers=helper).status_code == 403  # only the owner deletes


def test_admin_safety_rules_and_ban():
    admin_tokens, admin = make_user("admin")
    other_admin_tokens, _ = make_user("admin")
    user_tokens, user = make_user()

    assert client.put(f"/api/v1/admin/users/{admin_tokens['user']['id']}/role", json={"role": "user"}, headers=admin).status_code == 403
    assert client.post(f"/api/v1/admin/users/{other_admin_tokens['user']['id']}/ban", json={"reason": "x"}, headers=admin).status_code == 403

    assert client.post(f"/api/v1/admin/users/{user_tokens['user']['id']}/ban", json={"reason": "spam"}, headers=admin).status_code == 204
    assert client.get("/api/v1/me", headers=user).status_code == 403  # banned: rejected on the very next request
