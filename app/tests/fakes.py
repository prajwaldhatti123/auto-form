"""Test doubles: no test ever calls the real Sarvam API."""

from __future__ import annotations

import time
from typing import Any

from auto_form.sarvam import SarvamClient


class FakeSarvam(SarvamClient):
    """Answers chat_json calls from a list, in order. Entries may be dicts, exceptions,
    or callables taking the call record and returning either."""

    def __init__(self, responses: list[Any] | None = None, *, delay: float = 0.0) -> None:
        super().__init__("fake")
        self.responses: list[Any] = list(responses or [])
        self.calls: list[dict[str, Any]] = []
        self.parsed_documents: dict[str, str] = {}
        self.parse_calls: list[tuple[str, int]] = []
        self.delay = delay

    def chat_json(self, messages, schema, *, name, max_tokens, reasoning_effort="low", timeout):
        call = {"name": name, "messages": messages, "schema": schema, "timeout": timeout,
                "max_tokens": max_tokens}
        self.calls.append(call)
        if self.delay:
            time.sleep(min(self.delay, timeout))
            if self.delay > timeout:
                from auto_form.sarvam import AIUnavailable
                raise AIUnavailable("The AI took too long to answer.")
        if not self.responses:
            raise AssertionError(f"FakeSarvam has no response left for call {name!r}")
        item = self.responses.pop(0)
        if callable(item) and not isinstance(item, type):
            item = item(call)
        if isinstance(item, BaseException):
            raise item
        return item

    def parse_document(self, data: bytes, filename: str, *, timeout: float) -> str:
        self.parse_calls.append((filename, len(data)))
        return self.parsed_documents.get(filename, f"# {filename}\n\nparsed text")

    def text_of_calls(self) -> str:
        return "\n".join(str(message.get("content", "")) for call in self.calls
                         for message in call["messages"])
