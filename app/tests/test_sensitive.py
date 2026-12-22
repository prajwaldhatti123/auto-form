from __future__ import annotations

import pytest

from auto_form.sensitive import is_sensitive, redact


@pytest.mark.parametrize("label,value", [
    ("PAN", "ABCDE1234F"), ("Aadhaar number", "1234 5678 9012"), ("Passport", "K1234567"),
    ("Bank account", "123456789012"), ("IFSC", "HDFC0001234"), ("Card", "4111 1111 1111 1111"),
    ("Date of birth", "1998-04-02"), ("Note", "my PAN is ABCDE1234F"),
])
def test_sensitive_detected(label: str, value: str) -> None:
    assert is_sensitive(label, value)


@pytest.mark.parametrize("label,value", [
    ("Annual CTC", "1800000"), ("Phone", "+91 98765 43210"), ("City", "Pune"),
    ("Start date", "2024-01-15"), ("Company", "Panorama Labs"),
])
def test_not_sensitive(label: str, value: str) -> None:
    assert not is_sensitive(label, value)


def test_redact_masks_ids() -> None:
    out = redact("PAN: ABCDE1234F, Aadhaar 1234 5678 9012, A/c 123456789012, IFSC HDFC0001234")

    for secret in ("ABCDE1234F", "1234 5678 9012", "123456789012", "HDFC0001234"):
        assert secret not in out
    assert out.count("[hidden]") == 4


def test_redact_masks_card_and_dob_and_passport() -> None:
    out = redact("Card 4111 1111 1111 1111. DOB: 02/04/1998. Passport no K1234567")

    assert "4111" not in out and "1998" not in out and "K1234567" not in out


def test_redact_keeps_salary_and_phone() -> None:
    text = "CTC 18,00,000; call +91 98765 43210; joined 2024-01-15"
    assert redact(text) == text
