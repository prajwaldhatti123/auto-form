from __future__ import annotations

import io

import pytest
from conftest import signed_in_client
from fakes import FakeSarvam
from pypdf import PdfWriter

from auto_form import brain_db, brain_jobs, db, sarvam
from auto_form.sarvam import AIUnavailable

import itertools

_numbers = itertools.count()
client = None


def scope() -> db.Scope:
    return db.Scope(client.headers["X-Workspace-Id"], "jobs-tests")


def _finish_leftover_jobs() -> None:
    """Jobs from other tests must not eat this test's fake answers."""
    with db._connect() as conn:
        conn.execute("UPDATE document_jobs SET status = 'ready', step = 'done'")


@pytest.fixture(autouse=True)
def fresh_account():
    global client
    sarvam.set_client(None)
    client = signed_in_client(f"jobs-tests-{next(_numbers)}")
    _finish_leftover_jobs()
    yield
    sarvam.set_client(None)


def text_pdf(text: str) -> bytes:
    """A one-page PDF with real text, built by hand so pypdf can read it back."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return out.getvalue()


def blank_pdf(pages: int) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=612, height=792)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def upload(name: str, data: bytes, content_type: str) -> dict:
    response = client.post("/api/v1/data-sources", files={"file": (name, data, content_type)})
    assert response.status_code == 201, response.text
    return response.json()


def facts_reply(*facts: dict) -> dict:
    return {"facts": [
        {"label": "Annual CTC", "value": "1800000", "unit": "INR", "period": "year",
         "kind": "fact", "page": 1, "confidence": 0.9, **fact} for fact in facts
    ]}


def test_text_pdf_makes_pieces_and_suggested_facts() -> None:
    fake = FakeSarvam([facts_reply({})])
    sarvam.set_client(fake)
    source = upload("offer.pdf", text_pdf("Annual CTC of Rs 18,00,000 offered to Maya Rao. " * 6), "application/pdf")

    assert brain_jobs.run_pending() >= 1

    job = brain_db.get_job(scope(), source["id"])
    facts = [f for f in brain_db.list_facts(scope()) if f["source_id"] == source["id"]]
    assert job["status"] == "ready" and job["step"] == "done"
    assert brain_db.count_pieces(scope(), source["id"]) >= 1
    assert [f["status"] for f in facts] == ["suggested"]
    assert fake.parse_calls == []
    assert "18,00,000" in fake.text_of_calls()


def test_upload_response_shows_queued_job() -> None:
    source = upload("note.txt", b"I like Pune", "text/plain")

    assert source["job"]["status"] in {"queued", "waiting_for_key"}
    listed = client.get("/api/v1/data-sources").json()["items"]
    assert next(s for s in listed if s["id"] == source["id"])["job"] is not None


def test_scanned_pdf_goes_to_document_ai() -> None:
    fake = FakeSarvam([facts_reply({})])
    sarvam.set_client(fake)
    source = upload("scan.pdf", blank_pdf(2), "application/pdf")

    brain_jobs.run_pending()

    assert len(fake.parse_calls) == 1
    assert brain_db.get_job(scope(), source["id"])["status"] == "ready"


def test_scan_split_into_20_page_parts() -> None:
    fake = FakeSarvam([facts_reply({})])
    fake.parsed_documents = {}
    sarvam.set_client(fake)
    upload("long-scan.pdf", blank_pdf(45), "application/pdf")

    brain_jobs.run_pending()

    assert len(fake.parse_calls) == 3


def test_image_upload_accepted_and_parsed() -> None:
    fake = FakeSarvam([facts_reply({})])
    sarvam.set_client(fake)
    png = b"\x89PNG\r\n\x1a\n" + b"\0" * 64
    source = upload("bill.png", png, "image/png")

    brain_jobs.run_pending()

    assert fake.parse_calls and fake.parse_calls[0][0].endswith(".png")
    assert brain_db.get_job(scope(), source["id"])["status"] == "ready"


def test_no_key_keeps_pieces_and_waits() -> None:
    source = upload("resume.txt", b"Built a payments dashboard used by 40k users", "text/plain")

    brain_jobs.run_pending()

    assert brain_db.get_job(scope(), source["id"])["status"] == "waiting_for_key"
    assert brain_db.count_pieces(scope(), source["id"]) == 1
    assert not [f for f in brain_db.list_facts(scope()) if f["source_id"] == source["id"]]


def test_image_without_key_waits_with_no_pieces() -> None:
    source = upload("photo.jpg", b"\xff\xd8\xff" + b"\0" * 32, "image/jpeg")

    brain_jobs.run_pending()

    assert brain_db.get_job(scope(), source["id"])["status"] == "waiting_for_key"


def test_ai_failure_marks_failed_and_retry_works() -> None:
    sarvam.set_client(FakeSarvam([AIUnavailable("x"), AIUnavailable("x")]))
    source = upload("cv.txt", b"Worked at Acme", "text/plain")

    brain_jobs.run_pending()
    job = brain_db.get_job(scope(), source["id"])
    assert job["status"] == "failed" and job["error"] == "x"

    sarvam.set_client(FakeSarvam([facts_reply({"label": "Employer", "value": "Acme"})]))
    again = client.post(f"/api/v1/data-sources/{source['id']}/read-again")
    assert again.status_code == 200 and again.json()["job"]["status"] == "queued"
    brain_jobs.run_pending()

    assert brain_db.get_job(scope(), source["id"])["status"] == "ready"


def test_job_stops_when_source_deleted() -> None:
    source_holder: dict = {}

    def delete_then_answer(call: dict) -> dict:
        client.delete(f"/api/v1/data-sources/{source_holder['id']}")
        return facts_reply({})

    sarvam.set_client(FakeSarvam([delete_then_answer]))
    source_holder.update(upload("gone.txt", b"Temporary words", "text/plain"))

    brain_jobs.run_pending()

    sid = source_holder["id"]
    assert brain_db.get_job(scope(), sid) is None
    assert brain_db.count_pieces(scope(), sid) == 0
    assert not [f for f in brain_db.list_facts(scope()) if f["source_id"] == sid]


def test_sensitive_fact_flagged() -> None:
    sarvam.set_client(FakeSarvam([facts_reply({"label": "PAN", "value": "ABCDE1234F"})]))
    source = upload("form16.txt", b"PAN ABCDE1234F", "text/plain")

    brain_jobs.run_pending()

    fact = next(f for f in brain_db.list_facts(scope()) if f["source_id"] == source["id"])
    assert fact["sensitive"] is True


def test_duplicate_facts_from_parts_merged() -> None:
    long_text = ("Annual CTC 1800000. " * 2000).encode()  # 40,000 chars -> 2 parts
    sarvam.set_client(FakeSarvam([facts_reply({}), facts_reply({})]))
    source = upload("long.txt", long_text, "text/plain")

    brain_jobs.run_pending()

    facts = [f for f in brain_db.list_facts(scope()) if f["source_id"] == source["id"]]
    assert len(facts) == 1


def test_read_again_rejects_other_workspace() -> None:
    other = signed_in_client("jobs-other")
    source = upload("mine.txt", b"hello", "text/plain")

    assert other.post(f"/api/v1/data-sources/{source['id']}/read-again").status_code == 404


def test_existing_sources_without_job_are_queued() -> None:
    sarvam.set_client(FakeSarvam([facts_reply({})]))
    stored = f"{'a' * 32}.txt"
    (db.UPLOADS_DIR / stored).write_text("Old upload about Pune")
    old = db.create_data_source(
        scope(), name="Old", original_filename="old.txt", stored_filename=stored, extension=".txt",
        kind="note", content_type="text/plain", size_bytes=21, preview_text="Old upload", char_count=21,
    )

    assert brain_jobs.queue_missing() >= 1
    brain_jobs.run_pending()

    assert brain_db.get_job(scope(), old["id"])["status"] == "ready"
    assert brain_db.search_pieces(scope(), ["pune"])


def test_extraction_parts_leave_room_for_the_answer() -> None:
    fake = FakeSarvam([facts_reply({}), facts_reply({})])
    sarvam.set_client(fake)
    upload("long2.txt", ("Notice period 60 days. " * 2000).encode(), "text/plain")

    brain_jobs.run_pending()

    calls = [c for c in fake.calls if c["name"] == "facts"]
    assert len(calls) == 2 and all(c["max_tokens"] >= 8000 for c in calls)
