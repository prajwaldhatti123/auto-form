"""Calls to Sarvam's API.

The key comes only from the server's environment (SARVAM_API_KEY); it is never sent to
the browser or the extension. Every call asks for JSON that fits a schema, so callers
get a parsed object or an AIUnavailable error, never half-read text.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Callable
from typing import Any

import httpx

API_BASE = "https://api.sarvam.ai"
CHAT_URL = f"{API_BASE}/v2/chat/completions"
MODEL = os.environ.get("AUTO_FORM_SARVAM_MODEL", "sarvam-105b")

DOC_PARSE_URL = f"{API_BASE}/doc-ai/v1/job/parse"
DOC_JOB_URL = f"{API_BASE}/doc-ai/v1/job"
DOC_DONE = frozenset({"completed", "partially_completed", "failed", "rejected"})

UsageCallback = Callable[[str, int, int], None]

_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.DOTALL)


class AIUnavailable(Exception):
    """The AI could not give a usable answer. str(exc) is a short reason for people."""


def ai_timeout_seconds() -> float:
    raw = os.environ.get("AUTO_FORM_AI_TIMEOUT_SECONDS", "").strip()
    try:
        value = float(raw) if raw else 90.0
    except ValueError:
        value = 90.0
    return value if value > 0 else 90.0


def _parse_json(content: str | None) -> dict[str, Any] | None:
    if not content or not content.strip():
        return None
    match = _FENCE.match(content)
    text = match.group(1) if match else content.strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def _markdown_from_zip(content: bytes) -> str:
    import io
    import zipfile

    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        names = sorted(name for name in archive.namelist() if name.lower().endswith(".md"))
        return "\n\n".join(archive.read(name).decode("utf-8", errors="replace") for name in names).strip()


class SarvamClient:
    def __init__(
        self,
        api_key: str,
        *,
        on_usage: UsageCallback | None = None,
        transport: httpx.BaseTransport | None = None,
        backoff_seconds: float = 1.0,
        doc_poll_seconds: float = 3.0,
    ) -> None:
        self._doc_poll = doc_poll_seconds
        self._api_key = api_key
        self._on_usage = on_usage
        self._transport = transport
        self._backoff = backoff_seconds

    def _headers(self) -> dict[str, str]:
        return {"api-subscription-key": self._api_key}

    def _http(self, timeout: float) -> httpx.Client:
        return httpx.Client(timeout=timeout, transport=self._transport)

    def _post(self, url: str, body: dict[str, Any], timeout: float) -> httpx.Response:
        """POST with one backoff retry for 429/503. Raises AIUnavailable on failure."""
        deadline = time.monotonic() + timeout
        for attempt in range(2):
            remaining = max(deadline - time.monotonic(), 0.5)
            try:
                with self._http(remaining) as http:
                    response = http.post(url, json=body, headers=self._headers())
            except httpx.TimeoutException as exc:
                raise AIUnavailable("The AI took too long to answer.") from exc
            except httpx.HTTPError as exc:
                raise AIUnavailable("Could not reach Sarvam.") from exc

            if response.status_code in (429, 503) and attempt == 0:
                time.sleep(self._backoff)
                continue
            if response.status_code == 402:
                raise AIUnavailable("Sarvam credits are used up.")
            if response.status_code in (401, 403):
                raise AIUnavailable("Sarvam rejected the API key.")
            if response.status_code == 429:
                raise AIUnavailable("Sarvam's rate limit was reached. Try again in a minute.")
            if response.status_code >= 400:
                raise AIUnavailable(f"Sarvam answered with an error (HTTP {response.status_code}).")
            return response
        raise AIUnavailable("Sarvam is busy. Try again in a minute.")

    def chat_json(
        self,
        messages: list[dict[str, Any]],
        schema: dict[str, Any],
        *,
        name: str,
        max_tokens: int,
        reasoning_effort: str | None = "low",
        timeout: float,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": MODEL,
            "messages": messages,
            "max_tokens": max_tokens,
            "reasoning_effort": reasoning_effort,
            "temperature": 0.4,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": name, "schema": schema, "strict": True},
            },
        }
        deadline = time.monotonic() + timeout
        for _attempt in range(2):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AIUnavailable("The AI took too long to answer.")
            response = self._post(CHAT_URL, body, remaining)
            try:
                payload = response.json()
            except ValueError:
                payload = {}
            usage = payload.get("usage") or {}
            if self._on_usage is not None:
                self._on_usage(
                    name,
                    int(usage.get("prompt_tokens") or 0),
                    int(usage.get("completion_tokens") or 0),
                )
            choices = payload.get("choices") or [{}]
            content = (choices[0].get("message") or {}).get("content")
            parsed = _parse_json(content)
            if parsed is not None:
                return parsed
        raise AIUnavailable("The AI's answer could not be read.")

    def parse_document(self, data: bytes, filename: str, *, timeout: float) -> str:
        """Turn one PDF (at most 20 pages) or image into markdown with Document AI.

        One multipart POST creates and starts the job; then poll its status and fetch the
        ZIP of results. See https://docs.sarvam.ai/doc-ai/parse/configuration and
        https://docs.sarvam.ai/doc-ai/parse/response-format.
        """
        deadline = time.monotonic() + timeout
        language = os.environ.get("AUTO_FORM_DOC_LANGUAGE", "en-IN")
        try:
            with self._http(timeout) as http:
                created = http.post(
                    DOC_PARSE_URL,
                    headers=self._headers(),
                    data={"language": language, "output_format": "md", "content_type": "mixed"},
                    files={"file": (filename, data)},
                )
                self._raise_for_doc(created)
                job_id = created.json()["job_id"]
                status = "pending"
                while status not in DOC_DONE:
                    if time.monotonic() > deadline:
                        raise AIUnavailable("Reading the scanned document took too long.")
                    time.sleep(self._doc_poll)
                    polled = http.get(f"{DOC_JOB_URL}/{job_id}/status", headers=self._headers())
                    self._raise_for_doc(polled)
                    status = str(polled.json().get("status", "")).lower()
                if status in {"failed", "rejected"}:
                    raise AIUnavailable("Sarvam could not read this document.")
                link = http.get(f"{DOC_JOB_URL}/{job_id}/download-url", headers=self._headers())
                self._raise_for_doc(link)
                info = link.json()
                archive = http.request(info.get("method", "GET"), info["url"],
                                       headers=info.get("headers") or {})
                archive.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AIUnavailable("Reading the scanned document took too long.") from exc
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise AIUnavailable("Could not read the document with Sarvam.") from exc
        return _markdown_from_zip(archive.content)

    @staticmethod
    def _raise_for_doc(response: httpx.Response) -> None:
        if response.status_code == 402:
            raise AIUnavailable("Sarvam credits are used up.")
        if response.status_code in (401, 403):
            raise AIUnavailable("Sarvam rejected the API key.")
        if response.status_code >= 400:
            raise AIUnavailable(f"Sarvam could not read the document (HTTP {response.status_code}).")


_override: SarvamClient | None = None
_override_set = False


def set_client(client: SarvamClient | None) -> None:
    """Tests: make get_client() return this client (None clears the override)."""
    global _override, _override_set
    _override = client
    _override_set = client is not None


def get_client() -> SarvamClient | None:
    if _override_set:
        return _override
    if os.environ.get("AUTO_FORM_FAKE_SARVAM") == "1":
        from .demo_ai import DemoSarvam

        return DemoSarvam()  # type: ignore[return-value]
    key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not key:
        return None
    return SarvamClient(key, on_usage=_usage_hook())


def _usage_hook() -> UsageCallback | None:
    from .brain_db import record_usage

    return record_usage
