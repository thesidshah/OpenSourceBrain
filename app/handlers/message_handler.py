"""Message handler for processing incoming WhatsApp messages."""
from datetime import datetime, timedelta
from typing import Dict, Optional
from loguru import logger

from app.config import settings
from app.models.schemas import LastCapture
from app.services.openai_service import openai_service
from app.services.notion_service import notion_service
from app.services.storage_service import store_to_database
from app.handlers.fix_handler import fix_handler
from app.utils.validation import validate_whatsapp_message, sanitize_text


# In-memory store for last captures (swap for Redis in production)
last_captures: Dict[str, LastCapture] = {}


async def process_message(from_number: str, message: str) -> str:
    """
    Process an incoming WhatsApp message.

    Args:
        from_number: Sender's phone number
        message: Message content

    Returns:
        Response message to send back
    """
    # Validate message
    if not validate_whatsapp_message(message):
        return "Message is empty or too long. Please try again."

    # Sanitize input
    message = sanitize_text(message)

    # Check if this is a help command
    if is_help_command(message):
        return get_help_message()

    # Check if this is a fix command
    if is_fix_command(message):
        return await fix_handler.handle_fix(from_number, message, last_captures)

    # Otherwise, classify and store
    return await classify_and_store(from_number, message)


async def classify_and_store(from_number: str, user_input: str) -> str:
    """
    Classify user input and store to appropriate database.

    Args:
        from_number: Sender's phone number
        user_input: User's message

    Returns:
        Response message
    """
    # Classify with OpenAI
    classification = await openai_service.classify_input(user_input)

    if not classification:
        logger.warning(f"Classification failed for: {user_input}")
        return "❌ Failed to process. Please try again."

    # Check confidence threshold
    if classification.confidence >= settings.confidence_threshold:
        # Store to appropriate database
        entry_id = await store_to_database(classification.category, classification.extracted)

        if entry_id:
            # Log to inbox with status: captured
            inbox_id = await notion_service.create_inbox_log(
                user_input,
                classification.category,
                classification.confidence,
                "captured",
                entry_id,
                user_id=from_number,
            )

            # Track last capture
            if inbox_id:
                last_captures[from_number] = LastCapture(
                    user_id=from_number,
                    inbox_log_id=inbox_id,
                    category=classification.category,
                    stored_entry_id=entry_id,
                    timestamp=datetime.now(),
                )

            # Return success message
            return (
                f"✅ Captured as {classification.category.upper()}\n"
                f"📊 Confidence: {classification.confidence:.2f}\n"
                f"💾 Saved\n\n"
                f"Reply 'fix' if I got this wrong."
            )
        else:
            # Store to inbox with status: error
            await notion_service.create_inbox_log(
                user_input,
                classification.category,
                classification.confidence,
                "error",
                user_id=from_number,
            )
            return "❌ Failed to save. Please try again."

    else:
        # Low confidence - store to inbox only
        inbox_id = await notion_service.create_inbox_log(
            user_input,
            classification.category,
            classification.confidence,
            "needs_review",
            user_id=from_number,
        )

        # Track last capture for fix command
        if inbox_id:
            last_captures[from_number] = LastCapture(
                user_id=from_number,
                inbox_log_id=inbox_id,
                category=classification.category,
                stored_entry_id=None,
                timestamp=datetime.now(),
            )

        return (
            f"⚠️ Low confidence ({classification.confidence:.2f})\n"
            f"Stored for review as: {classification.category.upper()}\n\n"
            f"Reply 'fix' to correct."
        )


def is_help_command(message: str) -> bool:
    """
    Check if message is a help command.

    Uses strict matching to avoid false positives.
    """
    message_lower = message.lower().strip()

    # Exact match for short commands
    exact_matches = ["help", "/help", "?", "commands", "/commands"]
    if message_lower in exact_matches:
        return True

    # Phrase match only for specific queries
    phrase_matches = ["what can you do", "how do i use", "show help"]
    if any(phrase in message_lower for phrase in phrase_matches):
        return True

    return False


def is_fix_command(message: str) -> bool:
    """Check if message is a fix command."""
    fix_keywords = ["fix", "wrong", "incorrect", "mistake"]
    return any(message.lower().startswith(keyword) for keyword in fix_keywords)


def get_help_message() -> str:
    """Get help message."""
    return """🧠 Second Brain Help

I help you capture and organize thoughts:

📝 Just send me any thought and I'll sort it:
• 👤 People - contacts & follow-ups
• 📋 Projects - tasks & actions
• 💡 Ideas - concepts to explore

Commands:
• "fix" - Correct my last categorization
• "help" - Show this message

Daily at 9 AM: Your active items
Sundays 4 PM: Weekly review"""


def cleanup_old_captures(max_age_hours: int = 24) -> int:
    """
    Remove old entries from last_captures to prevent memory leaks.

    Args:
        max_age_hours: Maximum age in hours before removal

    Returns:
        Number of entries removed
    """
    cutoff = datetime.now() - timedelta(hours=max_age_hours)
    expired = [k for k, v in last_captures.items() if v.timestamp < cutoff]
    for k in expired:
        del last_captures[k]
    if expired:
        logger.info(f"Cleaned up {len(expired)} old capture entries")
    return len(expired)
