"""Ready-made categories. Each template is a starting list of empty, editable fields.

Labels double as match phrases when filling, so they are worded the way forms word them and
avoid bare words like "Name" or "Date" that would match unrelated questions.
"""

from __future__ import annotations

from typing import Any

Field = tuple[str, str]

_LINKS: tuple[Field, ...] = (("LinkedIn", "url"), ("Portfolio", "url"))
_DEV_LINKS: tuple[Field, ...] = (("LinkedIn", "url"), ("GitHub", "url"), ("Portfolio", "url"))
_JOB: tuple[Field, ...] = (
    ("Years of experience", "number"),
    ("Current salary", "text"),
    ("Expected salary", "text"),
    ("Notice period", "text"),
    ("Available from", "date"),
    ("Work authorization", "text"),
    ("Require sponsorship", "text"),
    ("Willing to relocate", "text"),
    ("Preferred location", "text"),
    ("Highest education", "text"),
    ("Professional summary", "long_text"),
    ("Cover letter", "long_text"),
    ("Why do you want to work here", "long_text"),
)


def _template(
    template_id: str, group: str, name: str, description: str, *fields: Field
) -> dict[str, Any]:
    return {
        "id": template_id,
        "group": group,
        "name": name,
        "description": description,
        "fields": [{"label": label, "type": kind, "value": ""} for label, kind in fields],
    }


def _job(
    template_id: str, group: str, name: str, links: tuple[Field, ...], *skills: Field
) -> dict[str, Any]:
    return _template(
        template_id, group, name, f"Job applications for {name} roles.", *links, *skills, *_JOB
    )


_DESIGN = "Design"
_ENGINEERING = "Engineering"
_DATA = "Data and AI"
_BUSINESS = "Business"
_FOUNDERS = "Founders"
_PERSONAL = "Personal"

TEMPLATES: tuple[dict[str, Any], ...] = (
    _template(
        "job-application", _BUSINESS, "Job application", "General job applications for any role.",
        *_LINKS, *_JOB, ("How did you hear about us", "text"), ("Reference details", "long_text"),
    ),
    _template(
        "internship", _BUSINESS, "Internship", "Internships and graduate programmes.",
        *_LINKS, ("University", "text"), ("Degree", "text"), ("Major", "text"), ("GPA", "text"),
        ("Graduation date", "date"), ("Current year of study", "text"),
        ("Internship start date", "date"), ("Internship duration", "text"),
        ("Relevant coursework", "long_text"), ("Skills", "long_text"),
        ("Projects", "long_text"), ("Cover letter", "long_text"),
    ),
    # Design
    _job("ui-ux-designer", _DESIGN, "UI/UX Designer", _LINKS,
         ("Dribbble", "url"), ("Behance", "url"), ("Portfolio password", "text"),
         ("Design tools", "text"), ("Figma experience", "text"), ("User research experience", "long_text"),
         ("Design process", "long_text"), ("Case study", "long_text")),
    _job("product-designer", _DESIGN, "Product Designer", _LINKS,
         ("Portfolio password", "text"), ("Design tools", "text"), ("Design systems experience", "long_text"),
         ("Design process", "long_text"), ("Case study", "long_text"), ("Measurable impact", "long_text")),
    _job("graphic-designer", _DESIGN, "Graphic Designer", _LINKS,
         ("Behance", "url"), ("Dribbble", "url"), ("Design software", "text"),
         ("Branding experience", "long_text"), ("Print experience", "long_text")),
    # Engineering
    _job("frontend-developer", _ENGINEERING, "Frontend Developer", _DEV_LINKS,
         ("Primary framework", "text"), ("Frontend skills", "long_text"), ("React experience", "text"),
         ("TypeScript experience", "text"), ("Accessibility experience", "long_text"),
         ("Web performance experience", "long_text"), ("Project you are proud of", "long_text")),
    _job("backend-developer", _ENGINEERING, "Backend Developer", _DEV_LINKS,
         ("Primary programming language", "text"), ("Backend skills", "long_text"),
         ("Databases", "text"), ("Cloud platforms", "text"), ("API design experience", "long_text"),
         ("System design experience", "long_text"), ("Project you are proud of", "long_text")),
    _job("fullstack-developer", _ENGINEERING, "Full-stack Developer", _DEV_LINKS,
         ("Primary tech stack", "text"), ("Frontend skills", "long_text"), ("Backend skills", "long_text"),
         ("Databases", "text"), ("Cloud platforms", "text"), ("Project you are proud of", "long_text")),
    _job("mobile-developer", _ENGINEERING, "Mobile Developer", _DEV_LINKS,
         ("App Store link", "url"), ("Google Play link", "url"), ("Mobile platforms", "text"),
         ("Mobile frameworks", "text"), ("Published apps", "long_text")),
    _job("devops-engineer", _ENGINEERING, "DevOps Engineer", _DEV_LINKS,
         ("Cloud platforms", "text"), ("Certifications", "text"), ("Kubernetes experience", "text"),
         ("Infrastructure as code", "text"), ("CI/CD tools", "text"), ("Monitoring tools", "text"),
         ("On-call experience", "text")),
    _job("qa-engineer", _ENGINEERING, "QA Engineer", _DEV_LINKS,
         ("Testing tools", "text"), ("Automation frameworks", "text"),
         ("Manual testing experience", "long_text"), ("Test strategy", "long_text")),
    # Data and AI
    _job("data-analyst", _DATA, "Data Analyst", _LINKS,
         ("SQL experience", "text"), ("BI tools", "text"), ("Analysis tools", "text"),
         ("Dashboard link", "url"), ("Analysis example", "long_text")),
    _job("data-scientist", _DATA, "Data Scientist", _DEV_LINKS,
         ("Kaggle", "url"), ("Google Scholar", "url"), ("Python experience", "text"),
         ("SQL experience", "text"), ("Statistical methods", "long_text"), ("Project you are proud of", "long_text")),
    _job("ml-engineer", _DATA, "AI/ML Engineer", _DEV_LINKS,
         ("Hugging Face", "url"), ("Google Scholar", "url"), ("ML frameworks", "text"),
         ("LLM experience", "long_text"), ("Model deployment experience", "long_text"), ("Publications", "long_text")),
    # Business
    _job("product-manager", _BUSINESS, "Product Manager", _LINKS,
         ("Products managed", "long_text"), ("Product metrics", "long_text"), ("Team size", "number"),
         ("Roadmap experience", "long_text"), ("Product launch example", "long_text")),
    _job("marketing", _BUSINESS, "Marketing", _LINKS,
         ("Marketing channels", "text"), ("Marketing tools", "text"), ("Largest budget managed", "text"),
         ("Campaign example", "long_text"), ("Growth results", "long_text")),
    _job("sales", _BUSINESS, "Sales", (("LinkedIn", "url"),),
         ("Annual quota", "text"), ("Quota attainment", "text"), ("Average deal size", "text"),
         ("Sales cycle", "text"), ("CRM tools", "text"), ("Industries sold to", "text"), ("Biggest deal", "long_text")),
    _template(
        "freelance-client", _BUSINESS, "Freelance client onboarding",
        "Vendor, contractor and client onboarding forms.",
        ("Business name", "text"), ("Business type", "text"), ("Business registration number", "text"),
        ("VAT number", "text"), ("Tax ID", "text"), ("Services offered", "long_text"),
        ("Hourly rate", "text"), ("Payment terms", "text"), ("Preferred currency", "text"),
        ("Billing email", "email"), ("Billing address", "text"), ("Portfolio", "url"),
        ("Insurance details", "text"),
    ),
    # Founders
    _template(
        "vc-application", _FOUNDERS, "VC application", "Pitch and intake forms for venture investors.",
        ("Company website", "url"), ("Pitch deck", "url"), ("Demo link", "url"), ("Founder LinkedIn", "url"),
        ("One-line description", "text"), ("Company description", "long_text"), ("Problem", "long_text"),
        ("Solution", "long_text"), ("Target market", "long_text"), ("Market size", "text"),
        ("Business model", "long_text"), ("Traction", "long_text"), ("Monthly revenue", "text"),
        ("Growth rate", "text"), ("Number of users", "number"), ("Competitors", "long_text"),
        ("Competitive advantage", "long_text"), ("Founding team", "long_text"), ("Full-time employees", "number"),
        ("Funding stage", "text"), ("Amount raising", "text"), ("Valuation", "text"),
        ("Previous funding", "text"), ("Use of funds", "long_text"), ("Runway", "text"),
        ("Founded date", "date"), ("Incorporation country", "text"), ("Industry", "text"),
    ),
    _template(
        "accelerator", _FOUNDERS, "Accelerator application", "Startup accelerators and incubators.",
        ("Company website", "url"), ("Demo video", "url"), ("Founder video", "url"),
        ("Describe what your company does", "text"), ("What are you building", "long_text"),
        ("Why did you pick this idea", "long_text"), ("How far along are you", "long_text"),
        ("How long have you been working on this", "text"), ("Who are your competitors", "long_text"),
        ("How will you make money", "long_text"), ("Do you have users", "long_text"),
        ("Do you have revenue", "text"), ("How do the founders know each other", "long_text"),
        ("Who writes the code", "long_text"), ("Equity split", "text"), ("Money raised", "text"),
        ("Why this accelerator", "long_text"),
    ),
    _template(
        "grant", _FOUNDERS, "Grant application", "Startup, research and non-profit grants.",
        ("Organization type", "text"), ("Registration number", "text"), ("Project title", "text"),
        ("Project summary", "long_text"), ("Project goals", "long_text"), ("Expected impact", "long_text"),
        ("Target beneficiaries", "long_text"), ("Amount requested", "text"), ("Total project budget", "text"),
        ("Budget breakdown", "long_text"), ("Project start date", "date"), ("Project end date", "date"),
        ("Team background", "long_text"), ("Previous grants", "long_text"),
    ),
    # Personal
    _template(
        "tax-filing", _PERSONAL, "Tax filing",
        "Common tax return details. Not specific to one country, so rename fields to match yours.",
        ("Tax ID", "text"), ("Tax year", "text"), ("Filing status", "text"), ("Date of birth", "date"),
        ("Occupation", "text"), ("Tax residency", "text"), ("Employer name", "text"),
        ("Employer tax ID", "text"), ("Gross income", "number"), ("Taxable income", "number"),
        ("Tax withheld", "number"), ("Self-employment income", "number"), ("Interest income", "number"),
        ("Dividend income", "number"), ("Capital gains", "number"), ("Rental income", "number"),
        ("Total deductions", "number"), ("Charitable contributions", "number"),
        ("Number of dependents", "number"), ("Spouse name", "text"), ("Spouse tax ID", "text"),
        ("Accountant name", "text"),
    ),
    _template(
        "visa-application", _PERSONAL, "Visa application",
        "Travel, work and study visas. Not specific to one country.",
        ("Nationality", "text"), ("Date of birth", "date"), ("Place of birth", "text"),
        ("Gender", "text"), ("Marital status", "text"), ("Passport number", "text"),
        ("Passport issue date", "date"), ("Passport expiry date", "date"), ("Passport issuing country", "text"),
        ("Visa type", "text"), ("Purpose of visit", "long_text"), ("Arrival date", "date"),
        ("Departure date", "date"), ("Accommodation address", "text"), ("Previous visits", "long_text"),
        ("Occupation", "text"), ("Employer name", "text"), ("Monthly income", "text"),
        ("Father's name", "text"), ("Mother's name", "text"), ("Emergency contact name", "text"),
        ("Emergency contact phone", "phone"),
    ),
    _template(
        "university", _PERSONAL, "University application", "Undergraduate and postgraduate admissions.",
        ("Date of birth", "date"), ("Nationality", "text"), ("Intended program", "text"),
        ("Intended start term", "text"), ("Previous institution", "text"), ("Degree", "text"),
        ("Major", "text"), ("GPA", "text"), ("Graduation date", "date"), ("English test score", "text"),
        ("Standardized test score", "text"), ("Extracurricular activities", "long_text"),
        ("Honors and awards", "long_text"), ("Personal statement", "long_text"),
        ("Referee name", "text"), ("Referee email", "email"),
    ),
    _template(
        "scholarship", _PERSONAL, "Scholarship application", "Scholarships and fellowships.",
        ("Date of birth", "date"), ("Nationality", "text"), ("University", "text"),
        ("Field of study", "text"), ("GPA", "text"), ("Household income", "text"),
        ("Financial need statement", "long_text"), ("Academic achievements", "long_text"),
        ("Leadership experience", "long_text"), ("Community service", "long_text"),
        ("Career goals", "long_text"), ("Why do you deserve this scholarship", "long_text"),
        ("Referee name", "text"), ("Referee email", "email"),
    ),
    _template(
        "rental-application", _PERSONAL, "Rental application", "Apartment and house rental forms.",
        ("Date of birth", "date"), ("Desired move-in date", "date"), ("Lease length", "text"),
        ("Number of occupants", "number"), ("Pets", "text"), ("Current landlord name", "text"),
        ("Current landlord phone", "phone"), ("Current rent", "text"), ("Reason for moving", "long_text"),
        ("Employer name", "text"), ("Monthly income", "text"), ("Employment start date", "date"),
        ("Vehicle details", "text"), ("Emergency contact name", "text"), ("Emergency contact phone", "phone"),
    ),
    _template(
        "event-speaker", _PERSONAL, "Event speaker", "Conference talks and calls for papers.",
        ("Talk title", "text"), ("Talk abstract", "long_text"), ("Talk format", "text"),
        ("Audience level", "text"), ("Key takeaways", "long_text"), ("Speaker bio", "long_text"),
        ("Previous talks", "long_text"), ("Speaker photo", "url"), ("Slides link", "url"),
        ("LinkedIn", "url"), ("Travel support needed", "text"), ("Dietary requirements", "text"),
    ),
)

_BY_ID = {template["id"]: template for template in TEMPLATES}


def get_template(template_id: str) -> dict[str, Any] | None:
    return _BY_ID.get(template_id)
