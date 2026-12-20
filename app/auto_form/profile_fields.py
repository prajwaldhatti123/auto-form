from __future__ import annotations

PROFILE_FIELD_TYPES: tuple[str, ...] = (
    "text",
    "email",
    "phone",
    "url",
    "long_text",
    "number",
    "date",
)

PROFILE_FIELD_TYPE_LABELS: dict[str, str] = {
    "text": "Text",
    "email": "Email",
    "phone": "Phone",
    "url": "URL",
    "long_text": "Long text",
    "number": "Number",
    "date": "Date",
}

BUILTIN_PROFILE_FIELDS: tuple[tuple[str, str, str, str], ...] = (
    ("full_name", "Full name", "Identity", "text"),
    ("first_name", "First name", "Identity", "text"),
    ("last_name", "Last name", "Identity", "text"),
    ("email", "Email", "Contact", "email"),
    ("phone", "Phone", "Contact", "phone"),
    ("website", "Website", "Contact", "url"),
    ("company", "Company", "Work", "text"),
    ("role", "Role", "Work", "text"),
    ("message", "Default message", "Work", "long_text"),
    ("address", "Street address", "Address", "text"),
    ("city", "City", "Address", "text"),
    ("postal_code", "Postal code", "Address", "text"),
    ("country", "Country", "Address", "text"),
)

DEFAULT_PROFILE_VALUES: dict[str, str] = {
    "full_name": "Ada Lovelace",
    "first_name": "Ada",
    "last_name": "Lovelace",
    "email": "ada@example.com",
    "phone": "+44 20 7946 0958",
    "company": "Analytical Engines Ltd",
    "role": "Software Engineer",
    "website": "https://example.com/ada",
    "address": "12 St James's Square",
    "city": "London",
    "country": "United Kingdom",
    "postal_code": "SW1Y 4LB",
    "message": "I enjoy turning complex problems into simple, reliable software.",
}
