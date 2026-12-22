"""Document text split into small pieces that can be searched by keyword."""

from __future__ import annotations

import re
from dataclasses import dataclass

TARGET_CHARS = 1500
_HARD_LIMIT = 1800

STOP_WORDS = frozenset(
    """a an the and or but if of to in on at by for with from as is are was were be been being
    this that these those it its your you yours our we us my me i what which who whom whose when
    where why how do does did have has had not no yes please enter provide select choose any all
    can could should would will may might must also than then there here about into over under
    per via etc field optional required""".split()
)
_WORD = re.compile(r"[^\W_]+", re.UNICODE)


@dataclass
class Piece:
    page: int | None
    ordinal: int
    text: str


def _wrap(paragraph: str, limit: int) -> list[str]:
    """Break a paragraph longer than limit at whitespace."""
    parts: list[str] = []
    current = ""
    for word in paragraph.split():
        candidate = f"{current} {word}" if current else word
        if len(candidate) > limit and current:
            parts.append(current)
            current = word
        else:
            current = candidate
    if current:
        parts.append(current)
    return parts


def _split_page(text: str, target: int) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        pieces = _wrap(paragraph, target) if len(paragraph) > target else [paragraph]
        for part in pieces:
            candidate = f"{current}\n\n{part}" if current else part
            if len(candidate) > target and current:
                chunks.append(current)
                current = part
            else:
                current = candidate
    if current:
        chunks.append(current)
    return [chunk[:_HARD_LIMIT] for chunk in chunks]


def split_pieces(pages: list[str], *, target: int = TARGET_CHARS) -> list[Piece]:
    paged = len(pages) > 1
    pieces: list[Piece] = []
    for number, text in enumerate(pages, start=1):
        for chunk in _split_page(text or "", target):
            pieces.append(Piece(number if paged else None, len(pieces), chunk))
    return pieces


def search_terms(texts: list[str], *, limit: int = 24) -> list[str]:
    terms: list[str] = []
    for text in texts:
        for word in _WORD.findall((text or "").lower()):
            if len(word) < 3 or word in STOP_WORDS or word in terms:
                continue
            terms.append(word)
            if len(terms) >= limit:
                return terms
    return terms
