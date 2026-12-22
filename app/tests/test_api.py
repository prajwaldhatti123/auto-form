from __future__ import annotations

import pytest
from conftest import signed_in_client

from auto_form.main import WEB_DIST_DIR

client = signed_in_client("api-tests", demo_profile=True)


def test_health() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "auto-form-app",
        "version": "0.3.0",
    }


def test_unknown_api_route_returns_404() -> None:
    response = client.get("/api/v1/does-not-exist")

    assert response.status_code == 404


def test_serves_built_react_app() -> None:
    if not (WEB_DIST_DIR / "index.html").is_file():
        pytest.skip("web/dist is not built; run `npm --prefix web run build`")

    index = client.get("/")
    demo = client.get("/demo")

    assert index.status_code == 200
    assert '<div id="root"></div>' in index.text
    assert demo.status_code == 200
    assert '<div id="root"></div>' in demo.text


def test_fill_endpoint_returns_profile_suggestions() -> None:
    payload = {
        "url": "http://127.0.0.1:8000/demo",
        "title": "Auto Form demo",
        "fields": [
            {
                "id": "af-0",
                "tag": "input",
                "type": "text",
                "name": "fullName",
                "inputId": "full-name",
                "label": "Full name",
                "placeholder": "Your full name",
                "ariaLabel": None,
                "autocomplete": "name",
                "required": True,
                "options": [],
            },
            {
                "id": "af-1",
                "tag": "input",
                "type": "email",
                "name": "email",
                "inputId": "email",
                "label": "Email",
                "placeholder": "you@example.com",
                "ariaLabel": None,
                "autocomplete": "email",
                "required": True,
                "options": [],
            },
        ],
    }

    response = client.post("/api/v1/fill", json=payload)

    assert response.status_code == 200
    assert response.json() == {
        "fills": [
            {
                "id": "af-0",
                "value": "Ada Lovelace",
                "matchedKey": "full_name",
                "label": "Full name",
                "fieldType": "text",
                "kind": "matched",
                "needsReview": False,
            },
            {
                "id": "af-1",
                "value": "ada@example.com",
                "matchedKey": "email",
                "label": "Email",
                "fieldType": "email",
                "kind": "matched",
                "needsReview": False,
            },
        ],
        "aiStatus": "off",
        "needsYou": [],
    }


def test_other_websites_cannot_read_responses() -> None:
    origin = {"Origin": "https://evil.example"}

    preflight = client.options(
        "/api/v1/profile", headers={**origin, "Access-Control-Request-Method": "PUT"}
    )
    read = client.get("/api/v1/profile", headers=origin)

    assert "access-control-allow-origin" not in preflight.headers
    assert "access-control-allow-origin" not in read.headers
