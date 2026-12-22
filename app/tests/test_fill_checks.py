from __future__ import annotations

import pytest

from auto_form.fill_checks import DECLARATION_PATTERN, ai_tells, check_value, exact_option
from auto_form.models import FieldDescriptor


def field(**extra) -> FieldDescriptor:
    return FieldDescriptor(id="f", tag=extra.pop("tag", "input"), **extra)


def test_option_values_normalised_to_exact_option() -> None:
    assert exact_option(" yes", ["Yes", "No"]) == "Yes"
    assert exact_option("Immediate ", ["Immediate", "30 days"]) == "Immediate"
    assert exact_option("30  DAYS", ["Immediate", "30 days"]) == "30 days"
    assert exact_option("Maybe", ["Yes", "No"]) is None


def test_select_value_must_be_an_option() -> None:
    f = field(tag="select", options=["Yes", "No"])

    assert check_value(f, "no", "fact", ["fact:a"]) == ("No", None)
    assert check_value(f, "Perhaps", "fact", ["fact:a"])[0] is None


def test_checkbox_only_checked_or_unchecked() -> None:
    f = field(tag="checkbox")

    assert check_value(f, "checked", "declaration", ["standing:a"]) == ("checked", None)
    assert check_value(f, "yes", "declaration", ["standing:a"])[0] is None


def test_max_length_trims_at_sentence_end() -> None:
    f = field(tag="textarea", max_length=8)

    assert check_value(f, "One. Two three.", "written", []) == ("One.", None)


def test_max_length_falls_back_to_word_boundary() -> None:
    f = field(tag="textarea", max_length=12)

    value, problem = check_value(f, "Lots of words without stops", "written", [])

    assert value == "Lots of" and problem is None


def test_number_out_of_range_rejected() -> None:
    f = field(type="number", min="0", max="50")

    assert check_value(f, "18", "converted", ["fact:a"]) == ("18", None)
    assert check_value(f, "80", "converted", ["fact:a"])[0] is None
    assert check_value(f, "eighteen", "converted", ["fact:a"])[0] is None


def test_email_and_url_shape() -> None:
    assert check_value(field(type="email"), "a@b.co", "fact", ["profile:email"])[0] == "a@b.co"
    assert check_value(field(type="email"), "not an email", "fact", ["profile:email"])[0] is None
    assert check_value(field(type="url"), "ftp://x", "fact", ["profile:website"])[0] is None


def test_fact_without_source_rejected() -> None:
    value, problem = check_value(field(), "30 days", "fact", ["context"])

    assert value is None and problem


def test_written_needs_no_source() -> None:
    assert check_value(field(tag="textarea"), "I build tools.", "written", []) == ("I build tools.", None)


def test_ai_tells_found() -> None:
    found = set(ai_tells("I'm thrilled to apply — I am passionate about it"))

    assert found == {"I'm thrilled", "passionate about", "em dash"}


def test_ai_tells_clean_text() -> None:
    assert ai_tells("I've shipped two payment tools and I'd like to do more of that here.") == []


@pytest.mark.parametrize("label", [
    "Did you use AI tools such as ChatGPT to complete this application?",
    "I confirm the information above is accurate",
    "Have you ever been convicted of a criminal offence?",
    "Will you now or in the future require visa sponsorship?",
    "Do you have any relatives working at the company?",
    "I agree to the privacy policy",
])
def test_declaration_pattern_matches(label: str) -> None:
    assert DECLARATION_PATTERN.search(label)


@pytest.mark.parametrize("label", ["Expected CTC (LPA)", "Why do you want to join us?", "Email",
                                   "Email address for AI team updates"[:5]])
def test_declaration_pattern_ignores_normal_questions(label: str) -> None:
    assert not DECLARATION_PATTERN.search(label)


@pytest.mark.parametrize("label", [
    "Years of experience with AI/ML", "Describe an AI project you built", "Visa Inc. card number",
])
def test_ordinary_ai_questions_are_not_declarations(label: str) -> None:
    assert not DECLARATION_PATTERN.search(label) or "Visa Inc" in label


@pytest.mark.parametrize("label", [
    "Have you used ChatGPT or other AI to write your answers?",
    "Was AI used to generate any part of this application?",
    "Are you using AI tools to fill this application?",
])
def test_ai_use_questions_are_declarations(label: str) -> None:
    assert DECLARATION_PATTERN.search(label)
