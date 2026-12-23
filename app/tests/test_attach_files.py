"""Documents marked as a resume or cover letter, for the extension to attach to upload fields."""

from __future__ import annotations

import uuid

import pytest
from conftest import signed_in_client

from auto_form.documents import classify_kind


@pytest.fixture
def client():
    return signed_in_client(f"attach-{uuid.uuid4().hex[:8]}")


def upload(client, filename: str, data: bytes = b"Jane Doe\nBackend engineer") -> dict:
    response = client.post("/api/v1/data-sources", files={"file": (filename, data, "text/plain")})
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.parametrize(
    "filename, kind",
    [
        ("Cover letter - Affirm.txt", "cover_letter"),
        ("coverletter.md", "cover_letter"),
        ("motivation_letter.txt", "cover_letter"),
        ("Jane_Resume_Backend.txt", "resume"),
        ("notes.txt", "note"),
    ],
)
def test_kind_from_filename(filename: str, kind: str) -> None:
    assert classify_kind(filename, "." + filename.rsplit(".", 1)[1]) == kind


def test_change_kind(client) -> None:
    source = upload(client, "backend.txt")
    assert source["kind"] == "note"

    response = client.patch(f"/api/v1/data-sources/{source['id']}", json={"kind": "resume"})
    assert response.status_code == 200, response.text
    assert response.json()["kind"] == "resume"

    listed = client.get("/api/v1/data-sources").json()["items"]
    assert [item["kind"] for item in listed if item["id"] == source["id"]] == ["resume"]


def test_change_kind_rejects_unknown_kind(client) -> None:
    source = upload(client, "backend.txt")
    response = client.patch(f"/api/v1/data-sources/{source['id']}", json={"kind": "passport"})
    assert response.status_code == 422


def test_change_kind_other_workspace_not_found(client) -> None:
    source = upload(client, "backend.txt")
    other = signed_in_client(f"attach-other-{uuid.uuid4().hex[:8]}")
    response = other.patch(f"/api/v1/data-sources/{source['id']}", json={"kind": "resume"})
    assert response.status_code == 404


def test_extension_token_downloads_original_file() -> None:
    """The extension signs in with a token, sends the workspace as a header and gets the bytes back."""
    from fastapi.testclient import TestClient

    from auto_form.main import app

    username = f"attach-dl-{uuid.uuid4().hex[:8]}"
    owner = signed_in_client(username)
    source = upload(owner, "Jane Resume.txt", b"resume bytes")

    extension = TestClient(app)
    token = extension.post(
        "/api/v1/auth/token", json={"username": username, "password": "correct horse"}
    ).json()["token"]
    download = extension.get(
        f"/api/v1/data-sources/{source['id']}/download",
        headers={"Authorization": f"Bearer {token}", "X-Workspace-Id": owner.headers["X-Workspace-Id"]},
    )
    assert download.status_code == 200
    assert download.content == b"resume bytes"
    assert "Jane%20Resume.txt" in download.headers.get("content-disposition", "")
