"""Database models."""

from .contact_message import ContactMessage
from .qr_code import QRCode, utcnow
from .qr_scan import QRScan
from .qr_template import QRTemplate

__all__ = ["QRCode", "QRScan", "QRTemplate", "ContactMessage", "utcnow"]
