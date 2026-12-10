import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s.]+\.[^@\s]{2,}$")
PHONE_RE = re.compile(r"^(\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}$")
URL_RE = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.IGNORECASE)

SHORTENER_HOSTS = (
    "bit.ly",
    "tinyurl.com",
    "goo.gl",
    "t.co",
    "is.gd",
    "cutt.ly",
    "rb.gy",
    "shorturl.at",
    "rebrand.ly",
)

INVALID_URL_VALUES = {"#", "", "javascript:void(0)", "javascript:void(0);", "null", "none", "-"}

REQUIRED_COLUMNS = (
    "name_en",
    "code",
    "type",
    "district",
    "address",
)


def normalize_phone(value: str) -> str:
    return re.sub(r"[\s-]", "", (value or "").strip())


def valid_email(value: str) -> bool:
    return bool(EMAIL_RE.match((value or "").strip()))


def valid_phone(value: str) -> bool:
    return bool(PHONE_RE.match((value or "").strip()))


def valid_website(value: str) -> tuple[bool, str]:
    url = (value or "").strip()
    if not url:
        return True, ""
    if url.lower() in INVALID_URL_VALUES:
        return False, "Website is a placeholder value."
    if not URL_RE.match(url):
        return False, "Website must be a full http(s) URL."
    host = re.sub(r"^https?://", "", url, flags=re.IGNORECASE).split("/")[0].lower()
    if host in SHORTENER_HOSTS:
        return False, "Shortened URLs are not allowed."
    return True, ""


def validate_college_row(row: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    for column in REQUIRED_COLUMNS:
        if not (row.get(column) or "").strip():
            errors.append(f"Missing required field '{column}'.")

    ctype = (row.get("type") or "").strip().lower().replace(" ", "_").replace("-", "_")
    if ctype and ctype not in (
        "constituent",
        "affiliated",
        "minority",
        "new_government_degree",
        "bed",
        "law",
        "vocational",
    ):
        errors.append(f"Unknown college type '{row.get('type')}'.")

    for field in ("email", "principal_email"):
        value = (row.get(field) or "").strip()
        if value and not valid_email(value):
            errors.append(f"Invalid email in '{field}'.")

    for field in ("phone", "principal_phone"):
        value = (row.get(field) or "").strip()
        if value and not valid_phone(value):
            errors.append(f"Invalid Indian phone number in '{field}'.")

    ok, message = valid_website(row.get("website"))
    if not ok:
        errors.append(message)

    for field in ("established_year",):
        value = (row.get(field) or "").strip()
        if value and not value.isdigit():
            errors.append(f"'{field}' must be a year.")

    return errors, warnings
