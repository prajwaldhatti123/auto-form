from __future__ import annotations

import pytest
from conftest import signed_in_client
from fastapi.testclient import TestClient

from auto_form import accounts
from auto_form.main import app

PUBLIC = {
    "/api/v1/health",
    "/api/v1/auth/signup",
    "/api/v1/auth/login",
    "/api/v1/auth/token",
    "/api/v1/auth/logout",
    "/{full_path:path}",
}


def test_every_other_route_needs_a_login() -> None:
    anonymous = TestClient(app)
    paths = app.openapi()["paths"]
    checked = 0
    for path, methods in paths.items():
        if path in PUBLIC:
            continue
        for method in methods:
            url = path.replace("{", "").replace("}", "")
            response = anonymous.request(method, url, headers={"X-Workspace-Id": "x"})
            assert response.status_code == 401, (method, path, response.status_code)
            checked += 1
    assert checked > 25


def test_signup_login_logout() -> None:
    client = signed_in_client("Signup.User")
    me = client.get("/api/v1/auth/me").json()
    assert me["username"] == "Signup.User"
    assert [w["role"] for w in me["workspaces"]] == ["owner"]
    cookie = client.cookies.get("auto_form_session")

    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401
    replayed = TestClient(app, cookies={"auto_form_session": cookie})
    assert replayed.get("/api/v1/auth/me").status_code == 401

    login = client.post(
        "/api/v1/auth/login", json={"username": "signup.user", "password": "correct horse"}
    )
    assert login.status_code == 200
    header = login.headers["set-cookie"].lower()
    assert "httponly" in header and "samesite=strict" in header


@pytest.mark.parametrize(
    "username, password, status",
    [("ab", "long enough", 422), ("has space", "long enough", 422), ("shortpw", "1234567", 422)],
)
def test_signup_validation(username: str, password: str, status: int) -> None:
    response = TestClient(app).post(
        "/api/v1/auth/signup", json={"username": username, "password": password}
    )
    assert response.status_code == status


def test_username_is_unique_ignoring_case() -> None:
    signed_in_client("taken")
    again = TestClient(app).post(
        "/api/v1/auth/signup", json={"username": "TAKEN", "password": "correct horse"}
    )
    assert again.status_code == 409


def test_repeated_wrong_passwords_are_slowed_down() -> None:
    signed_in_client("lockme")
    client = TestClient(app)
    wrong = {"username": "lockme", "password": "wrong"}
    for _ in range(accounts.MAX_FAILED_LOGINS):
        assert client.post("/api/v1/auth/login", json=wrong).status_code == 401
    right = {"username": "lockme", "password": "correct horse"}
    assert client.post("/api/v1/auth/login", json=right).status_code == 429


def test_extension_token_works_without_cookies() -> None:
    signed_in_client("tokenuser")
    response = TestClient(app).post(
        "/api/v1/auth/token", json={"username": "tokenuser", "password": "correct horse"}
    )
    assert "set-cookie" not in response.headers
    body = response.json()
    headers = {
        "Authorization": f"Bearer {body['token']}",
        "X-Workspace-Id": body["account"]["workspaces"][0]["id"],
    }
    bare = TestClient(app)
    assert bare.get("/api/v1/categories", headers=headers).status_code == 200
    assert bare.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert bare.get("/api/v1/categories", headers=headers).status_code == 401


def test_password_reset_logs_out_everywhere() -> None:
    client = signed_in_client("forgetful")
    assert accounts.set_password("forgetful", "a new password")
    assert client.get("/api/v1/auth/me").status_code == 401
    assert accounts.check_login("forgetful", "a new password", "t") is not None
    assert not accounts.set_password("nobody-here", "whatever123")


def test_workspaces_are_isolated() -> None:
    alice, bob = signed_in_client("alice"), signed_in_client("bob")
    category = alice.post("/api/v1/categories", json={"name": "Private"}).json()
    alice.post(
        f"/api/v1/categories/{category['id']}/fields", json={"label": "Secret", "value": "s"}
    )
    source = alice.post(
        "/api/v1/data-sources", files={"file": ("a.txt", b"secret", "text/plain")}
    ).json()
    alice.put("/api/v1/profile", json={"values": {"city": "Paris"}})
    cid, sid = category["id"], source["id"]

    # Same name is fine in another workspace, and none of Alice's data leaks into Bob's.
    assert bob.post("/api/v1/categories", json={"name": "Private"}).status_code == 201
    assert bob.get("/api/v1/data-sources").json()["total"] == 0
    assert all(not f["value"] for f in bob.get("/api/v1/profile").json()["fields"])
    assert "Alice" not in bob.get("/api/v1/activity").text
    assert bob.get("/api/v1/overview").json()["stats"]["data_sources"] == 0

    # Guessing ids does not help.
    field = f"/api/v1/categories/{cid}/fields/secret"
    for method, url, body in [
        ("GET", f"/api/v1/categories/{cid}", None),
        ("PATCH", f"/api/v1/categories/{cid}", {"name": "x"}),
        ("DELETE", f"/api/v1/categories/{cid}", None),
        ("GET", f"/api/v1/categories/{cid}/json", None),
        ("PUT", f"/api/v1/categories/{cid}/json", {"text": '{"name":"x","fields":[]}'}),
        ("POST", f"/api/v1/categories/{cid}/fields", {"label": "x"}),
        ("PATCH", field, {"value": "x"}),
        ("DELETE", field, None),
        ("GET", f"/api/v1/data-sources/{sid}", None),
        ("GET", f"/api/v1/data-sources/{sid}/download", None),
        ("DELETE", f"/api/v1/data-sources/{sid}", None),
        ("POST", "/api/v1/fill", {"categoryId": cid, "fields": []}),
    ]:
        assert bob.request(method, url, json=body).status_code == 404, (method, url)

    # Bob cannot link Alice's file, or step into her workspace.
    mine = bob.post("/api/v1/categories", json={"name": "Mine"}).json()["id"]
    linked = bob.post(
        f"/api/v1/categories/{mine}/fields", json={"label": "x", "source_id": sid}
    )
    assert linked.status_code == 422
    stolen = {"X-Workspace-Id": alice.headers["X-Workspace-Id"]}
    assert bob.get("/api/v1/profile", headers=stolen).status_code == 403
    assert alice.get(f"/api/v1/categories/{cid}").json()["fields"][0]["value"] == "s"


def test_membership() -> None:
    owner, guest = signed_in_client("owner1"), signed_in_client("guest1")
    shared = {"X-Workspace-Id": owner.headers["X-Workspace-Id"]}
    guest_id = guest.get("/api/v1/auth/me").json()["id"]
    owner_id = owner.get("/api/v1/auth/me").json()["id"]

    assert owner.post("/api/v1/workspace/members", json={"username": "ghost"}).status_code == 404
    added = owner.post("/api/v1/workspace/members", json={"username": "GUEST1"})
    assert added.status_code == 201
    assert [m["username"] for m in added.json()["members"]] == ["owner1", "guest1"]
    assert owner.post("/api/v1/workspace/members", json={"username": "guest1"}).status_code == 409

    spaces = guest.get("/api/v1/auth/me").json()["workspaces"]
    assert [w["role"] for w in spaces] == ["owner", "member"]

    # Members work with the data, but do not manage the workspace.
    assert guest.post("/api/v1/categories", json={"name": "By guest"}, headers=shared).status_code == 201
    assert owner.get("/api/v1/activity").json()["items"][0]["username"] == "guest1"
    assert guest.patch("/api/v1/workspace", json={"name": "Mine"}, headers=shared).status_code == 403
    assert (
        guest.post("/api/v1/workspace/members", json={"username": "alice"}, headers=shared).status_code
        == 403
    )
    assert guest.delete(f"/api/v1/workspace/members/{owner_id}", headers=shared).status_code == 403
    assert owner.delete(f"/api/v1/workspace/members/{owner_id}").status_code == 422
    assert owner.patch("/api/v1/workspace", json={"name": "Team"}).json()["name"] == "Team"

    assert guest.delete(f"/api/v1/workspace/members/{guest_id}", headers=shared).status_code == 204
    assert guest.get("/api/v1/categories", headers=shared).status_code == 403


def test_workspace_must_be_chosen_and_query_only_works_for_get() -> None:
    client = signed_in_client("chooser")
    workspace_id = client.headers.pop("X-Workspace-Id")
    assert client.get("/api/v1/categories").status_code == 400
    assert client.get(f"/api/v1/categories?workspace_id={workspace_id}").status_code == 200
    created = client.post(f"/api/v1/categories?workspace_id={workspace_id}", json={"name": "x"})
    assert created.status_code == 400
