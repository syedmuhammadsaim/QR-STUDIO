"""Seed data for the ready-to-use QR templates."""

from __future__ import annotations

import json

from ..extensions import db
from ..models import QRTemplate

TEMPLATES = [
    {
        "slug": "business-website",
        "name": "Business Website",
        "category": "Business",
        "icon": "bi-globe2",
        "description": "Send visitors straight to your homepage, product page or booking form.",
        "qr_type": "url",
        "sort_order": 1,
        "payload_data": {"url": "https://example.com"},
    },
    {
        "slug": "restaurant-menu",
        "name": "Restaurant Menu",
        "category": "Hospitality",
        "icon": "bi-cup-hot",
        "description": "Table-top QR code that opens your digital menu instantly.",
        "qr_type": "url",
        "sort_order": 2,
        "payload_data": {"url": "https://example.com/menu"},
    },
    {
        "slug": "wifi-access",
        "name": "Wi-Fi Access",
        "category": "Hospitality",
        "icon": "bi-wifi",
        "description": "Guests connect to your network without typing a password.",
        "qr_type": "wifi",
        "sort_order": 3,
        "payload_data": {
            "ssid": "QR-STUDIO Guest",
            "encryption": "WPA",
            "password": "welcome2024",
            "hidden": "",
        },
    },
    {
        "slug": "business-contact",
        "name": "Business Contact",
        "category": "Networking",
        "icon": "bi-person-vcard",
        "description": "A digital business card that saves name, phone and email.",
        "qr_type": "vcard",
        "sort_order": 4,
        "payload_data": {
            "first_name": "Alex",
            "last_name": "Morgan",
            "org": "QR-STUDIO",
            "title": "Account Manager",
            "phone": "+1 555 010 2030",
            "email": "alex@example.com",
            "website": "https://example.com",
            "address": "44 Market Street, Springfield",
            "note": "",
        },
    },
    {
        "slug": "social-media",
        "name": "Social Media",
        "category": "Marketing",
        "icon": "bi-instagram",
        "description": "Grow your following with a one-scan link to your profile.",
        "qr_type": "url",
        "sort_order": 5,
        "payload_data": {"url": "https://instagram.com/yourbrand"},
    },
    {
        "slug": "whatsapp-contact",
        "name": "WhatsApp Contact",
        "category": "Support",
        "icon": "bi-whatsapp",
        "description": "Customers start a chat with your team in a single tap.",
        "qr_type": "whatsapp",
        "sort_order": 6,
        "payload_data": {
            "phone": "+1 555 010 4455",
            "message": "Hi! I'd like to know more about your services.",
        },
    },
    {
        "slug": "event-information",
        "name": "Event Information",
        "category": "Events",
        "icon": "bi-calendar-event",
        "description": "Share schedule, venue and ticketing details on printed material.",
        "qr_type": "url",
        "sort_order": 7,
        "payload_data": {"url": "https://example.com/events/launch-night"},
    },
]


def seed_templates() -> int:
    """Create missing templates and refresh the shipped definitions."""
    from flask import current_app

    existing = {tpl.slug: tpl for tpl in QRTemplate.query.all()}
    created = 0
    for item in TEMPLATES:
        data = {key: value for key, value in item.items() if key != "payload_data"}
        payload_data = json.dumps(item["payload_data"])
        template = existing.get(item["slug"])
        if template is None:
            db.session.add(QRTemplate(payload_data=payload_data, **data))
            created += 1
        else:
            template.name = data["name"]
            template.category = data["category"]
            template.icon = data["icon"]
            template.description = data["description"]
            template.qr_type = data["qr_type"]
            template.sort_order = data["sort_order"]
            if not template.payload_data or template.payload_data == "{}":
                template.payload_data = payload_data
    db.session.commit()
    if created:
        current_app.logger.info("Seeded %s QR templates", created)
    return created
