"""Reads uploaded documents into pieces and facts, in the background.

A job per document moves through read -> facts -> done. Without a Sarvam key the
document is still split into searchable pieces from its local text, and waits for a key
before scans are read and facts extracted.
"""

from __future__ import annotations

import logging
import threading

from . import brain_db
from .db import UPLOADS_DIR, Scope, get_data_source
from .documents import IMAGE_EXTENSIONS, extract_pages, looks_scanned, split_pdf
from .fact_extraction import extract_facts
from .pieces import split_pieces
from .sarvam import AIUnavailable, get_client

log = logging.getLogger(__name__)

_run_lock = threading.Lock()
_wake = threading.Event()
_worker: threading.Thread | None = None
DOC_TIMEOUT_SECONDS = 600.0


def enqueue(scope: Scope, source_id: str) -> None:
    brain_db.upsert_job(scope, source_id, "read", "queued")
    _wake.set()


def _still_there(scope: Scope, source_id: str) -> bool:
    return get_data_source(scope, source_id) is not None


def _read_pages(source: dict, data: bytes, client) -> list[str] | None:
    """Text per page, or None when only Sarvam could read it and there is no key."""
    extension = source["extension"]
    if extension in IMAGE_EXTENSIONS:
        if client is None:
            return None
        return [client.parse_document(data, source["original_filename"], timeout=DOC_TIMEOUT_SECONDS)]
    pages = extract_pages(data, extension)
    if extension == ".pdf" and looks_scanned(pages):
        if client is None:
            return None
        parts = split_pdf(data)
        return [
            client.parse_document(part, source["original_filename"], timeout=DOC_TIMEOUT_SECONDS)
            for part in parts
        ]
    return pages


def process(scope: Scope, source_id: str) -> None:
    source = get_data_source(scope, source_id)
    if source is None:
        brain_db.delete_job(scope, source_id)
        return
    client = get_client()
    try:
        brain_db.upsert_job(scope, source_id, "read", "running")
        path = UPLOADS_DIR / source["stored_filename"]
        if not path.is_file():
            brain_db.upsert_job(scope, source_id, "read", "failed", "The original file is missing.")
            return
        pages = _read_pages(source, path.read_bytes(), client)
        if pages is None:
            brain_db.upsert_job(scope, source_id, "read", "waiting_for_key")
            return
        if not _still_there(scope, source_id):
            brain_db.delete_job(scope, source_id)
            return
        brain_db.replace_source_pieces(scope, source_id, split_pieces(pages))
        if client is None:
            brain_db.upsert_job(scope, source_id, "facts", "waiting_for_key")
            return

        brain_db.upsert_job(scope, source_id, "facts", "running")
        facts = extract_facts(client, document_name=source["name"], pages=pages)
        if not _still_there(scope, source_id):
            brain_db.delete_job(scope, source_id)
            brain_db.replace_source_pieces(scope, source_id, [])
            return
        brain_db.replace_source_facts(scope, source_id, facts)
        brain_db.upsert_job(scope, source_id, "done", "ready")
    except AIUnavailable as exc:
        if _still_there(scope, source_id):
            job = brain_db.get_job(scope, source_id) or {"step": "read"}
            brain_db.upsert_job(scope, source_id, job["step"], "failed", str(exc))
    except Exception:  # a broken file must not stop the worker
        log.exception("Reading document %s failed", source_id)
        if _still_there(scope, source_id):
            brain_db.upsert_job(scope, source_id, "read", "failed", "Could not read this document.")


def queue_missing() -> int:
    """Queue documents that have never been read (for example, uploaded before 0.3.0)."""
    missing = brain_db.sources_without_job()
    for scope, source_id in missing:
        enqueue(scope, source_id)
    return len(missing)


def run_pending() -> int:
    with _run_lock:
        jobs = brain_db.pending_jobs(key_set=get_client() is not None)
        for scope, source_id in jobs:
            process(scope, source_id)
        return len(jobs)


def _loop() -> None:
    while True:
        _wake.wait(timeout=30)
        _wake.clear()
        try:
            run_pending()
        except Exception:
            log.exception("Document worker pass failed")


def start_worker() -> None:
    global _worker
    if _worker is not None and _worker.is_alive():
        return
    queue_missing()
    _worker = threading.Thread(target=_loop, name="brain-documents", daemon=True)
    _worker.start()
    _wake.set()
