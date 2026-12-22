"""Runs the whole brain and AI fill flow against the real Sarvam API.

It spends a little credit: one fact-reading call per sample document and up to three
calls for the fill. Everything happens in a throwaway data folder, never in app/data.

    cd app && SARVAM_API_KEY=<key> uv run python scripts/live_ai_check.py
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

SAMPLES = Path(__file__).parent / "samples"

FIELDS = [
    {"id": "name", "tag": "input", "type": "text", "label": "Full name", "required": True},
    {"id": "email", "tag": "input", "type": "email", "label": "Email", "required": True},
    {"id": "ctc", "tag": "input", "type": "text", "label": "Current CTC (LPA)"},
    {"id": "fixed", "tag": "input", "type": "number", "label": "Current fixed pay per month (INR)"},
    {"id": "usd", "tag": "input", "type": "text", "label": "Expected salary (USD per year)"},
    {"id": "notice", "tag": "select", "label": "Notice period",
     "options": ["Immediate", "15 days", "30 days", "60 days", "90 days"]},
    {"id": "ai", "tag": "radio_group", "label": "Are you using AI tools to fill this application?",
     "options": ["Yes", "No"]},
    {"id": "visa", "tag": "radio_group", "label": "Will you need visa sponsorship?", "options": ["Yes", "No"]},
    {"id": "why", "tag": "textarea", "label": "Why do you want to join Kestrel?", "maxLength": 600,
     "helpText": "A few sentences. Up to 600 characters."},
    {"id": "project", "tag": "textarea", "label": "Tell us about a system you built that handled money."},
    {"id": "confirm", "tag": "checkbox", "label": "I confirm the information above is accurate"},
]


def main() -> int:
    if not os.environ.get("SARVAM_API_KEY", "").strip():
        print("SARVAM_API_KEY is not set. Set it and run again:")
        print("  cd app && SARVAM_API_KEY=<key> uv run python scripts/live_ai_check.py")
        return 1

    data_dir = tempfile.mkdtemp(prefix="auto-form-live-")
    os.environ["AUTO_FORM_DATA_DIR"] = data_dir
    os.environ["AUTO_FORM_DISABLE_WORKER"] = "1"
    os.environ.pop("AUTO_FORM_FAKE_SARVAM", None)

    from fastapi.testclient import TestClient

    from auto_form import brain_jobs
    from auto_form.fill_checks import ai_tells
    from auto_form.main import app

    print(f"Scratch data: {data_dir}\n")
    client = TestClient(app)
    account = {"username": "live-check", "password": "live-check-password"}
    client.post("/api/v1/auth/signup", json=account).raise_for_status()
    client.post("/api/v1/auth/login", json=account).raise_for_status()
    workspace = client.get("/api/v1/auth/me").json()["workspaces"][0]["id"]
    client.headers["X-Workspace-Id"] = workspace

    for name in ["resume.md", "offer_letter.md"]:
        with (SAMPLES / name).open("rb") as handle:
            client.post("/api/v1/data-sources", files={"file": (name, handle, "text/markdown")}).raise_for_status()

    started = time.monotonic()
    brain_jobs.run_pending()
    print(f"Read documents in {time.monotonic() - started:.1f}s")
    for source in client.get("/api/v1/data-sources").json()["items"]:
        print(f"  {source['name']}: {source['job']}")
    facts = client.get("/api/v1/brain/facts").json()["items"]
    print(f"\n{len(facts)} facts found:")
    for fact in facts:
        flag = " [sensitive]" if fact["sensitive"] else ""
        print(f"  - {fact['label']}: {fact['value']}{flag}")

    client.post("/api/v1/brain/standing-answers", json={
        "question": "Are you using AI tools to fill this application?",
        "answer": "Yes. I use a tool that fills forms from my own saved details, and I check every answer.",
    }).raise_for_status()

    context = (SAMPLES / "job_description.md").read_text()
    started = time.monotonic()
    response = client.post("/api/v1/fill", json={
        "url": "https://jobs.example/kestrel/apply", "title": "Apply: Senior Backend Engineer at Kestrel",
        "fields": FIELDS, "context": context,
    })
    elapsed = time.monotonic() - started
    response.raise_for_status()
    body = response.json()

    print(f"\nFill took {elapsed:.1f}s. aiStatus={body['aiStatus']} {body.get('aiMessage') or ''}")
    print(f"For: {body.get('role')} at {body.get('company')}\n")
    fills = {fill["id"]: fill for fill in body["fills"]}
    needs = {item["id"]: item["reason"] for item in body["needsYou"]}
    problems = 0
    for field in FIELDS:
        fill = fills.get(field["id"])
        print(f"{field['label']}")
        if fill:
            review = "  NEEDS REVIEW" if fill.get("needsReview") else ""
            print(f"  [{fill['kind']}]{review} {fill['value']}")
            tells = ai_tells(fill["value"])
            if tells:
                problems += 1
                print(f"  AI tells: {', '.join(tells)}")
            if field.get("maxLength") and len(fill["value"]) > field["maxLength"]:
                problems += 1
                print(f"  Too long: {len(fill['value'])} > {field['maxLength']}")
        else:
            print(f"  (left empty) {needs.get(field['id'], '')}")
        print()

    usage = client.get("/api/v1/ai/status").json()["usageThisMonth"]
    print(f"Usage in this run: {usage['requests']} requests, {usage['promptTokens']} tokens in, "
          f"{usage['completionTokens']} out, about ₹{usage['estimatedInr']:.2f}")
    print("\nRead the written answers yourself: do they sound like a person, and only say true things?")
    return 1 if problems or body["aiStatus"] != "ok" else 0


if __name__ == "__main__":
    sys.exit(main())
