from __future__ import annotations

import atexit
import os
import shutil
import tempfile

_TEST_DATA_DIR = tempfile.mkdtemp(prefix="auto-form-test-data-")
atexit.register(shutil.rmtree, _TEST_DATA_DIR, True)
os.environ["AUTO_FORM_DATA_DIR"] = _TEST_DATA_DIR
# Tests run documents jobs by hand and never reach the real Sarvam API.
os.environ["AUTO_FORM_DISABLE_WORKER"] = "1"
os.environ.pop("SARVAM_API_KEY", None)
os.environ.pop("AUTO_FORM_FAKE_SARVAM", None)


def signed_in_client(username: str, *, demo_profile: bool = False):
    """A client with its own new account, working in its own workspace."""
    from fastapi.testclient import TestClient

    from auto_form.main import app
    from auto_form.profile_fields import DEFAULT_PROFILE_VALUES

    client = TestClient(app)
    response = client.post(
        "/api/v1/auth/signup", json={"username": username, "password": "correct horse"}
    )
    assert response.status_code == 201, response.text
    client.headers["X-Workspace-Id"] = response.json()["workspaces"][0]["id"]
    if demo_profile:
        saved = client.put("/api/v1/profile", json={"values": DEFAULT_PROFILE_VALUES})
        assert saved.status_code == 200
    return client


def _offline_rates() -> None:
    """No test ever calls the real rate service."""
    from auto_form import rates

    rates.set_rate_fetcher(lambda codes: {})


_offline_rates()
