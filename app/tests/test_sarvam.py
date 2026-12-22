from __future__ import annotations

import json

import httpx
import pytest

from auto_form import sarvam
from auto_form.sarvam import AIUnavailable, SarvamClient

SCHEMA = {"type": "object", "properties": {"a": {"type": "integer"}}, "required": ["a"]}


def _reply(content: str, usage: dict | None = None) -> httpx.Response:
    body = {"choices": [{"message": {"role": "assistant", "content": content}}]}
    if usage is not None:
        body["usage"] = usage
    return httpx.Response(200, json=body)


def _client(handler, **kwargs) -> tuple[SarvamClient, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request, len(seen))

    client = SarvamClient("k", transport=httpx.MockTransport(record), backoff_seconds=0, **kwargs)
    return client, seen


def _call(client: SarvamClient) -> dict:
    return client.chat_json(
        [{"role": "user", "content": "hi"}], SCHEMA, name="x", max_tokens=500, timeout=5
    )


def test_chat_json_sends_key_model_schema_and_limits() -> None:
    client, seen = _client(lambda request, n: _reply('{"a": 1}'))

    assert _call(client) == {"a": 1}

    request = seen[0]
    body = json.loads(request.content)
    assert str(request.url) == "https://api.sarvam.ai/v2/chat/completions"
    assert request.headers["api-subscription-key"] == "k"
    assert body["model"] == "sarvam-105b"
    assert body["max_tokens"] == 500
    assert body["reasoning_effort"] == "low"
    assert body["response_format"]["type"] == "json_schema"
    assert body["response_format"]["json_schema"]["strict"] is True
    assert body["response_format"]["json_schema"]["schema"] == SCHEMA


def test_chat_json_accepts_fenced_json() -> None:
    client, _ = _client(lambda request, n: _reply('```json\n{"a": 2}\n```'))

    assert _call(client) == {"a": 2}


def test_chat_json_retries_once_on_bad_json() -> None:
    client, seen = _client(lambda request, n: _reply("" if n == 1 else '{"a": 1}'))

    assert _call(client) == {"a": 1}
    assert len(seen) == 2


def test_chat_json_raises_after_second_bad_json() -> None:
    client, seen = _client(lambda request, n: _reply(""))

    with pytest.raises(AIUnavailable):
        _call(client)
    assert len(seen) == 2


def test_429_retried_once_then_ok() -> None:
    client, seen = _client(
        lambda request, n: httpx.Response(429, json={}) if n == 1 else _reply('{"a": 3}')
    )

    assert _call(client) == {"a": 3}
    assert len(seen) == 2


def test_402_not_retried() -> None:
    client, seen = _client(lambda request, n: httpx.Response(402, json={}))

    with pytest.raises(AIUnavailable, match="credits are used up"):
        _call(client)
    assert len(seen) == 1


def test_timeout_raises_ai_unavailable() -> None:
    def slow(request: httpx.Request, n: int) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=request)

    client, _ = _client(slow)

    with pytest.raises(AIUnavailable, match="took too long"):
        _call(client)


def test_usage_callback_receives_token_counts() -> None:
    usage: list[tuple[str, int, int]] = []
    client, _ = _client(
        lambda request, n: _reply('{"a": 1}', {"prompt_tokens": 10, "completion_tokens": 4}),
        on_usage=lambda name, prompt, completion: usage.append((name, prompt, completion)),
    )

    _call(client)

    assert usage == [("x", 10, 4)]


def test_get_client_none_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    sarvam.set_client(None)
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)

    assert sarvam.get_client() is None


def test_get_client_built_from_key(monkeypatch: pytest.MonkeyPatch) -> None:
    sarvam.set_client(None)
    monkeypatch.setenv("SARVAM_API_KEY", "secret")

    client = sarvam.get_client()

    assert isinstance(client, SarvamClient)


def test_ai_timeout_default_and_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AUTO_FORM_AI_TIMEOUT_SECONDS", raising=False)
    assert sarvam.ai_timeout_seconds() == 90.0
    monkeypatch.setenv("AUTO_FORM_AI_TIMEOUT_SECONDS", "12")
    assert sarvam.ai_timeout_seconds() == 12.0


def test_parse_document_creates_polls_and_reads_zip() -> None:
    import io
    import zipfile

    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("bill/bill.md", "# Bill\n\nAmount due 1,234")
        z.writestr("bill/manifest.json", "{}")
    states = iter(["running", "completed"])

    def handler(request: httpx.Request, n: int) -> httpx.Response:
        path = request.url.path
        if path.endswith("/job/parse"):
            assert request.headers["api-subscription-key"] == "k"
            assert b'name="output_format"' in request.content and b"md" in request.content
            return httpx.Response(200, json={"job_id": "j1", "status": "pending"})
        if path.endswith("/j1/status"):
            return httpx.Response(200, json={"status": next(states)})
        if path.endswith("/j1/download-url"):
            return httpx.Response(200, json={"method": "GET", "url": "https://files.example/z"})
        return httpx.Response(200, content=archive.getvalue())

    client, seen = _client(handler, doc_poll_seconds=0)

    assert client.parse_document(b"%PDF", "bill.pdf", timeout=5) == "# Bill\n\nAmount due 1,234"
    assert [r.url.path for r in seen][-1] == "/z"


def test_parse_document_failed_job_raises() -> None:
    def handler(request: httpx.Request, n: int) -> httpx.Response:
        if request.url.path.endswith("/job/parse"):
            return httpx.Response(200, json={"job_id": "j2"})
        return httpx.Response(200, json={"status": "failed"})

    client, _ = _client(handler, doc_poll_seconds=0)

    with pytest.raises(AIUnavailable, match="could not read"):
        client.parse_document(b"x", "a.png", timeout=5)
