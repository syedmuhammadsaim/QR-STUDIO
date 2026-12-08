"""Payload builders and validation for every supported QR type.

Each builder turns structured user input into the exact string that is encoded
into the QR symbol, so the generated code is genuinely scannable by standard
reader applications.
"""

from __future__ import annotations

import re
from urllib.parse import quote, urlparse

MAX_PAYLOAD_LENGTH = 1200

QR_TYPES = [
    {
        "slug": "url",
        "label": "URL",
        "icon": "bi-link-45deg",
        "description": "Open a website, landing page or any web link.",
        "supports_dynamic": True,
    },
    {
        "slug": "text",
        "label": "Text",
        "icon": "bi-text-paragraph",
        "description": "Display a plain text note, instruction or message.",
        "supports_dynamic": False,
    },
    {
        "slug": "wifi",
        "label": "Wi-Fi",
        "icon": "bi-wifi",
        "description": "Join a wireless network without typing the password.",
        "supports_dynamic": False,
    },
    {
        "slug": "email",
        "label": "Email",
        "icon": "bi-envelope",
        "description": "Compose an email with recipient, subject and body.",
        "supports_dynamic": False,
    },
    {
        "slug": "phone",
        "label": "Phone",
        "icon": "bi-telephone",
        "description": "Start a phone call with one tap.",
        "supports_dynamic": False,
    },
    {
        "slug": "sms",
        "label": "SMS",
        "icon": "bi-chat-dots",
        "description": "Open a text message with a prepared body.",
        "supports_dynamic": False,
    },
    {
        "slug": "whatsapp",
        "label": "WhatsApp",
        "icon": "bi-whatsapp",
        "description": "Start a WhatsApp chat with a prefilled message.",
        "supports_dynamic": False,
    },
    {
        "slug": "vcard",
        "label": "vCard",
        "icon": "bi-person-vcard",
        "description": "Share contact details that save to the phone book.",
        "supports_dynamic": False,
    },
    {
        "slug": "location",
        "label": "Location",
        "icon": "bi-geo-alt",
        "description": "Point to a place with precise coordinates.",
        "supports_dynamic": False,
    },
]

QR_TYPE_SLUGS = {item["slug"] for item in QR_TYPES}

TYPE_LABELS = {item["slug"]: item["label"] for item in QR_TYPES}

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

# Fields persisted per type so a saved code can be edited later.
PAYLOAD_FIELDS = {
    "url": ("url",),
    "text": ("text",),
    "wifi": ("ssid", "encryption", "password", "hidden"),
    "email": ("to", "subject", "body"),
    "phone": ("phone",),
    "sms": ("phone", "message"),
    "whatsapp": ("phone", "message"),
    "vcard": (
        "first_name",
        "last_name",
        "org",
        "title",
        "phone",
        "email",
        "website",
        "address",
        "note",
    ),
    "location": ("latitude", "longitude", "label"),
}


class PayloadError(ValueError):
    """Raised when user input cannot produce a valid QR payload."""

    def __init__(self, message: str, errors: dict[str, str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.errors = errors or {}


def type_label(slug: str) -> str:
    return TYPE_LABELS.get(slug, slug.title())


def _text(data: dict, key: str) -> str:
    value = data.get(key, "")
    if value is None:
        return ""
    return str(value).strip()


def _require(data: dict, key: str, label: str, max_length: int = 300) -> str:
    value = _text(data, key)
    if not value:
        raise PayloadError(f"{label} is required.", {key: f"{label} is required."})
    if len(value) > max_length:
        raise PayloadError(
            f"{label} must be {max_length} characters or fewer.",
            {key: f"Maximum {max_length} characters."},
        )
    return value


def normalize_url(value: str, *, label: str = "URL", field: str = "url") -> str:
    """Validate an http(s) URL and add a scheme when it is missing."""
    candidate = (value or "").strip()
    if not candidate:
        raise PayloadError(f"{label} is required.", {field: f"{label} is required."})
    if len(candidate) > 2000:
        raise PayloadError("URL must be 2000 characters or fewer.", {field: "URL is too long."})
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://", candidate):
        candidate = "https://" + candidate
    parsed = urlparse(candidate)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise PayloadError(
            "Only http:// and https:// links are supported.",
            {field: "Only http and https links are supported."},
        )
    if not parsed.netloc or "." not in parsed.netloc and parsed.netloc != "localhost":
        raise PayloadError(
            "Enter a valid web address, for example https://example.com.",
            {field: "Enter a valid web address."},
        )
    if any(ch.isspace() for ch in candidate):
        raise PayloadError("URLs cannot contain spaces.", {field: "URLs cannot contain spaces."})
    return candidate


def _normalize_phone(value: str, *, label: str = "Phone number") -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        raise PayloadError(f"{label} is required.", {"phone": f"{label} is required."})
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 6 or len(digits) > 20:
        raise PayloadError(
            "Enter a phone number with 6 to 20 digits.",
            {"phone": "Enter a valid phone number."},
        )
    if not re.fullmatch(r"^\+?[0-9\s().\-]+$", cleaned):
        raise PayloadError(
            "Phone numbers may contain digits, spaces, +, -, dots and brackets.",
            {"phone": "Use digits, spaces, +, -, dots or brackets only."},
        )
    return cleaned


def _escape_wifi(value: str) -> str:
    return re.sub(r'([\\;,":])', r"\\\1", value)


def _escape_vcard(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return escaped.replace("\r\n", "\\n").replace("\n", "\\n")


def _build_url(data: dict) -> str:
    return normalize_url(_text(data, "url"))


def _build_text(data: dict) -> str:
    value = _text(data, "text")
    if not value:
        raise PayloadError("Enter the text you want to encode.", {"text": "Text is required."})
    if len(value) > 1000:
        raise PayloadError("Text must be 1000 characters or fewer.", {"text": "Maximum 1000 characters."})
    return value


def _build_wifi(data: dict) -> str:
    ssid = _require(data, "ssid", "Network name", 64)
    encryption = _text(data, "encryption").lower() or "wpa"
    if encryption in {"wpa2", "wpa3", "wpa/wpa2"}:
        encryption = "wpa"
    if encryption not in {"wpa", "wep", "nopass"}:
        raise PayloadError("Choose a valid security type.", {"encryption": "Invalid security type."})
    password = _text(data, "password")
    hidden = _text(data, "hidden").lower() in {"1", "true", "on", "yes"}
    encryption_out = "nopass" if encryption == "nopass" else encryption.upper()
    fields = [f"T:{encryption_out}", f"S:{_escape_wifi(ssid)}"]
    if encryption != "nopass":
        if not password:
            raise PayloadError(
                "A password is required for secured networks.",
                {"password": "Password is required."},
            )
        if len(password) > 63:
            raise PayloadError("Password must be 63 characters or fewer.", {"password": "Maximum 63 characters."})
        fields.append(f"P:{_escape_wifi(password)}")
    if hidden:
        fields.append("H:true")
    return "WIFI:" + ";".join(fields) + ";;"


def _build_email(data: dict) -> str:
    to = _require(data, "to", "Recipient email", 190)
    if not EMAIL_RE.match(to):
        raise PayloadError("Enter a valid email address.", {"to": "Enter a valid email address."})
    params = []
    subject = _text(data, "subject")
    body = _text(data, "body")
    if subject:
        params.append("subject=" + quote(subject[:200]))
    if body:
        params.append("body=" + quote(body[:1000]))
    query = ("?" + "&".join(params)) if params else ""
    return f"mailto:{to}{query}"


def _build_phone(data: dict) -> str:
    return "tel:" + _normalize_phone(_text(data, "phone"))


def _build_sms(data: dict) -> str:
    phone = _normalize_phone(_text(data, "phone"))
    message = _text(data, "message")[:500]
    return f"SMSTO:{phone}:{message}"


def _build_whatsapp(data: dict) -> str:
    phone = _normalize_phone(_text(data, "phone"))
    digits = re.sub(r"\D", "", phone)
    url = f"https://wa.me/{digits}"
    message = _text(data, "message")[:900]
    if message:
        url += "?text=" + quote(message)
    return url


def _build_vcard(data: dict) -> str:
    first = _text(data, "first_name")
    last = _text(data, "last_name")
    if not first and not last:
        raise PayloadError(
            "Enter at least a first or last name.",
            {"first_name": "A name is required."},
        )
    lines = ["BEGIN:VCARD", "VERSION:3.0"]
    lines.append(f"N:{_escape_vcard(last)};{_escape_vcard(first)};;;")
    full_name = " ".join(part for part in (first, last) if part)
    lines.append(f"FN:{_escape_vcard(full_name)}")
    org = _text(data, "org")
    if org:
        lines.append(f"ORG:{_escape_vcard(org)}")
    title = _text(data, "title")
    if title:
        lines.append(f"TITLE:{_escape_vcard(title)}")
    phone = _text(data, "phone")
    if phone:
        lines.append(f"TEL;TYPE=CELL:{_escape_vcard(phone)}")
    email = _text(data, "email")
    if email:
        if not EMAIL_RE.match(email):
            raise PayloadError("Enter a valid email address.", {"email": "Enter a valid email address."})
        lines.append(f"EMAIL:{_escape_vcard(email)}")
    website = _text(data, "website")
    if website:
        lines.append(f"URL:{_escape_vcard(normalize_url(website, label='Website', field='website'))}")
    address = _text(data, "address")
    if address:
        lines.append(f"ADR;TYPE=WORK:;;{_escape_vcard(address)};;;;")
    note = _text(data, "note")
    if note:
        lines.append(f"NOTE:{_escape_vcard(note[:500])}")
    lines.append("END:VCARD")
    return "\r\n".join(lines)


def _build_location(data: dict) -> str:
    raw_lat = _text(data, "latitude")
    raw_lng = _text(data, "longitude")
    try:
        lat = float(raw_lat)
        lng = float(raw_lng)
    except (TypeError, ValueError):
        raise PayloadError(
            "Enter valid latitude and longitude values.",
            {"latitude": "Invalid latitude.", "longitude": "Invalid longitude."},
        ) from None
    if not -90 <= lat <= 90:
        raise PayloadError("Latitude must be between -90 and 90.", {"latitude": "Between -90 and 90."})
    if not -180 <= lng <= 180:
        raise PayloadError("Longitude must be between -180 and 180.", {"longitude": "Between -180 and 180."})
    lat_s = f"{lat:.6f}".rstrip("0").rstrip(".")
    lng_s = f"{lng:.6f}".rstrip("0").rstrip(".")
    label = _text(data, "label")[:120]
    base = f"geo:{lat_s},{lng_s}"
    if label:
        base += f"?q={lat_s},{lng_s}({quote(label)})"
    return base


BUILDERS = {
    "url": _build_url,
    "text": _build_text,
    "wifi": _build_wifi,
    "email": _build_email,
    "phone": _build_phone,
    "sms": _build_sms,
    "whatsapp": _build_whatsapp,
    "vcard": _build_vcard,
    "location": _build_location,
}


def build_payload(qr_type: str, data: dict) -> str:
    """Build the encoded payload for a QR type from structured input."""
    builder = BUILDERS.get((qr_type or "").strip().lower())
    if builder is None:
        raise PayloadError(
            "Choose a supported QR type.",
            {"qr_type": "Unsupported QR type."},
        )
    payload = builder(data)
    if len(payload) > MAX_PAYLOAD_LENGTH:
        raise PayloadError(
            "This content is too large for a reliable QR code. Shorten it and try again."
        )
    return payload


def sanitize_payload_data(qr_type: str, data: dict) -> dict:
    """Keep only the fields that belong to this QR type."""
    fields = PAYLOAD_FIELDS.get(qr_type, ())
    clean: dict[str, str] = {}
    for key in fields:
        value = data.get(key, "")
        clean[key] = "" if value is None else str(value).strip()
    return clean


def payload_data_from_form(qr_type: str, form) -> dict:
    """Extract a sanitized payload dict from a form/MultiDict."""
    raw = {}
    for key in PAYLOAD_FIELDS.get(qr_type, ()):
        raw[key] = form.get(key, "")
    return sanitize_payload_data(qr_type, raw)
