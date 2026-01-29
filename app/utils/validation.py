"""Input validation utilities."""
import re
from typing import Optional


def validate_phone_number(phone: str) -> bool:
    """
    Validate phone number format.

    Args:
        phone: Phone number string

    Returns:
        True if valid
    """
    # Simple validation: at least 10 digits
    digits = re.sub(r"\D", "", phone)
    return len(digits) >= 10


def validate_whatsapp_message(message: str) -> bool:
    """
    Validate WhatsApp message.

    Args:
        message: Message content

    Returns:
        True if valid
    """
    # Check if message is not empty and not too long
    return 1 <= len(message.strip()) <= 4096


def sanitize_text(text: str) -> str:
    """
    Sanitize text for storage.

    Args:
        text: Raw text

    Returns:
        Sanitized text
    """
    # Remove extra whitespace
    text = " ".join(text.split())
    # Limit length
    return text[:1000]
