"""
Admin dashboard tests: filters, user detail, bulk actions, moderation, security view and CSV.
They reuse the client and make_user() from test_security.py (same temporary database).
"""

from test_security import BOX, client, make_user


def test_lockout_after_five_wrong_passwords():
    tokens, _ = make_user()
    email = tokens["user"]["email"]
    for _ in range(5):
        client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-one1"})
    # Even the right password is refused while the account is locked
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"}).status_code == 429


def test_changed_token_gets_401():
    tokens, _ = make_user()
    header, payload, signature = tokens["access_token"].split(".")
    changed = f"{header}.{payload}.{signature[:-3]}abc"
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {changed}"}).status_code == 401


def test_wrong_old_password_is_refused_and_logged():
    tokens, user = make_user()
    answer = client.post("/api/v1/me/password", json={"old_password": "nope12345", "new_password": "newpass123"}, headers=user)
    assert answer.status_code == 400

    _, admin = make_user("admin")
    log = client.get("/api/v1/admin/events", params={"kind": "password_change_failed"}, headers=admin).json()
    assert any(e["email"] == tokens["user"]["email"] for e in log["items"])


def test_user_filters_and_detail():
    _, admin = make_user("admin")
    user_tokens, user = make_user()
    client.post("/api/v1/boxes", json={**BOX, "number": 7}, headers=user)

    admins = client.get("/api/v1/admin/users", params={"role": "admin"}, headers=admin).json()
    assert all(u["role"] == "admin" for u in admins["items"])
    assert all("password_hash" not in u for u in admins["items"])

    detail = client.get(f"/api/v1/admin/users/{user_tokens['user']['id']}", headers=admin).json()
    assert [b["number"] for b in detail["boxes"]] == [7]
    assert len(detail["sign_ins"]) == 1 and len(detail["events"]) >= 1


def test_bulk_ban_skips_admins_and_unban_works():
    _, admin = make_user("admin")
    other_admin, _ = make_user("admin")
    one, one_headers = make_user()
    two, _ = make_user()
    ids = [one["user"]["id"], two["user"]["id"], other_admin["user"]["id"]]

    result = client.post("/api/v1/admin/users/ban-many", json={"ids": ids, "reason": "spam"}, headers=admin).json()
    assert result["done"] == ids[:2]
    assert result["skipped"] == [{"id": ids[2], "reason": "Admins can't be banned"}]
    assert client.get("/api/v1/me", headers=one_headers).status_code == 403

    client.post("/api/v1/admin/users/unban-many", json={"ids": ids[:2]}, headers=admin)
    banned = client.get("/api/v1/admin/users", params={"status": "banned"}, headers=admin).json()
    assert ids[0] not in [u["id"] for u in banned["items"]]


def test_admin_can_end_a_users_sign_ins():
    _, admin = make_user("admin")
    tokens, user = make_user()
    assert client.post(f"/api/v1/admin/users/{tokens['user']['id']}/sign-out", headers=admin).json() == {"ended": 1}
    assert client.get("/api/v1/me", headers=user).status_code == 401  # logged out


def test_moderation_deletes_boxes_and_households():
    _, admin = make_user("admin")
    _, user = make_user()
    box_id = client.post("/api/v1/boxes", json={**BOX, "label": "Moderate me"}, headers=user).json()["id"]
    household_id = client.post("/api/v1/households", json={"name": "Moderated flat"}, headers=user).json()["id"]

    found = client.get("/api/v1/admin/boxes", params={"search": "Moderate me"}, headers=admin).json()
    assert [b["id"] for b in found["items"]] == [box_id]

    assert client.post("/api/v1/admin/boxes/delete", json={"ids": [box_id]}, headers=admin).json()["done"] == [box_id]
    assert client.get(f"/api/v1/boxes/{box_id}", headers=user).status_code == 404
    assert client.post("/api/v1/admin/households/delete", json={"ids": [household_id]}, headers=admin).json()["done"] == [household_id]

    # A normal user can't use moderation
    assert client.post("/api/v1/admin/boxes/delete", json={"ids": [box_id]}, headers=user).status_code == 403


def test_security_view_and_csv_export():
    _, admin = make_user("admin")
    client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "whatever1"})

    view = client.get("/api/v1/admin/security", headers=admin).json()
    assert any(row["email"] == "nobody@example.com" for row in view["by_account"])

    answer = client.get("/api/v1/admin/export/users.csv", params={"role": "admin"}, headers=admin)
    assert answer.status_code == 200 and answer.headers["content-type"].startswith("text/csv")
    lines = answer.text.strip().splitlines()
    assert lines[0].startswith("id,name,email,role")
    assert all(",admin," in line for line in lines[1:])  # the filter is respected

    log = client.get("/api/v1/admin/events", params={"kind": "exported"}, headers=admin).json()
    assert log["total"] >= 1  # exports are logged
