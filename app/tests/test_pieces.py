from __future__ import annotations

from auto_form.pieces import Piece, search_terms, split_pieces


def test_split_keeps_paragraphs_and_pages() -> None:
    page = "\n\n".join(("word " * 80).strip() for _ in range(10))  # ~4000 chars
    pieces = split_pieces([page, page])

    assert all(len(p.text) <= 1800 for p in pieces)
    assert {p.page for p in pieces} == {1, 2}
    assert [p.ordinal for p in pieces] == list(range(len(pieces)))
    assert pieces[0].page == 1 and pieces[-1].page == 2


def test_split_never_cuts_mid_word() -> None:
    text = " ".join(f"token{i}" for i in range(800))
    pieces = split_pieces([text])

    words = " ".join(p.text for p in pieces).split()
    assert words == text.split()


def test_split_single_huge_paragraph_hard_wraps_at_whitespace() -> None:
    pieces = split_pieces([("abc " * 2000).strip()])

    assert len(pieces) > 1 and all(len(p.text) <= 1800 for p in pieces)
    assert all(not p.text.startswith(" ") and not p.text.endswith(" ") for p in pieces)


def test_single_text_has_no_page() -> None:
    assert split_pieces(["hello"]) == [Piece(None, 0, "hello")]


def test_blank_pages_skipped() -> None:
    assert [p.page for p in split_pieces(["", "  ", "x"])] == [3]


def test_search_terms_drop_stop_words() -> None:
    assert search_terms(["What is your notice period?"]) == ["notice", "period"]


def test_search_terms_dedupe_and_limit() -> None:
    terms = search_terms(["Salary salary SALARY", " ".join(f"w{i}xx" for i in range(40))], limit=5)

    assert terms[0] == "salary" and len(terms) == 5
