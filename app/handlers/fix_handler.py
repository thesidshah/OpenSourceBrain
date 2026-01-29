"""Fix handler for correcting misclassifications."""
import re
from typing import Optional, Dict
from loguru import logger

from app.models.schemas import LastCapture
from app.services.openai_service import openai_service
from app.services.notion_service import notion_service
from app.services.storage_service import store_to_database


class FixHandler:
    """Handler for fix/correction commands."""

    FIX_PATTERNS = [
        r"^fix$",  # Simple fix
        r"^fix[:\s]+(?:it'?s\s+)?(?:a\s+)?(\w+)",  # "fix: it's a project"
        r"^fix\s+(\w+)$",  # "fix project"
        r"^wrong[,\s]+(?:it'?s\s+)?(?:a\s+)?(\w+)",  # "wrong, it's a project"
    ]

    CATEGORY_ALIASES = {
        "person": "people",
        "ppl": "people",
        "contact": "people",
        "proj": "project",
        "task": "project",
        "thought": "idea",
        "concept": "idea",
    }

    async def handle_fix(
        self,
        user_id: str,
        fix_message: str,
        last_captures: Dict[str, LastCapture],
    ) -> str:
        """
        Handle a fix/correction command.

        Args:
            user_id: User's phone number
            fix_message: The fix command message
            last_captures: Dictionary tracking last captures per user

        Returns:
            Response message
        """
        # Check if user has a recent capture
        if user_id not in last_captures:
            return "❌ No recent capture to fix. Send a message first."

        last_capture = last_captures[user_id]

        # Parse fix message for target category
        target_category = self._extract_category(fix_message)

        if not target_category:
            # Simple "fix" without category - ask for clarification
            return (
                "What should it be?\n\n"
                "Reply with: people, project, or idea"
            )

        if target_category == last_capture.category:
            return f"✅ Already categorized as {target_category}!"

        # Get the original input from the specific inbox log entry
        inbox_entry = await notion_service.get_inbox_entry(last_capture.inbox_log_id)
        if not inbox_entry:
            return "❌ Could not find original entry."

        # Verify the entry belongs to the same user when the property exists
        user_property = inbox_entry["properties"].get("User", {})
        user_texts = user_property.get("rich_text") or []
        if user_texts:
            captured_user = user_texts[0].get("plain_text")
            if captured_user and captured_user != user_id:
                logger.warning(
                    f"User mismatch for fix: expected {user_id}, found {captured_user}"
                )
                return "❌ Could not verify the original entry owner."

        original_input = inbox_entry["properties"]["Input"]["title"][0]["text"]["content"]

        # Re-classify with forced category
        classification = await openai_service.classify_input(original_input)
        if not classification:
            return "❌ Failed to re-classify. Please try again."

        # Force the category
        classification.category = target_category

        # Delete from old database if it was stored
        if last_capture.stored_entry_id:
            await notion_service.delete_entry(last_capture.stored_entry_id)

        # Store to correct database
        new_entry_id = await store_to_database(
            target_category,
            classification.extracted,
        )

        if new_entry_id:
            # Update inbox log with status: corrected
            await notion_service.create_inbox_log(
                original_input,
                target_category,
                classification.confidence,
                "corrected",
                new_entry_id,
                user_id=user_id,
            )

            # Update last capture
            last_captures[user_id] = LastCapture(
                user_id=user_id,
                inbox_log_id=last_capture.inbox_log_id,
                category=target_category,
                stored_entry_id=new_entry_id,
                timestamp=last_capture.timestamp,
            )

            return (
                f"✅ Fixed! Now categorized as {target_category.upper()}\n"
                f"💾 Updated in Notion"
            )
        else:
            return "❌ Failed to save correction. Please try again."

    def _extract_category(self, message: str) -> Optional[str]:
        """
        Extract category from fix message.

        Args:
            message: Fix command message

        Returns:
            Category (people, project, idea) or None
        """
        message_lower = message.lower()

        # Try each pattern
        for pattern in self.FIX_PATTERNS:
            match = re.search(pattern, message_lower)
            if match and match.groups():
                # Pattern matched with a group
                category_str = match.group(1).lower()
                return self._normalize_category(category_str)

        # Try to find category keywords
        for keyword in ["people", "project", "idea"]:
            if keyword in message_lower:
                return keyword

        return None

    def _normalize_category(self, category_str: str) -> Optional[str]:
        """
        Normalize category string to standard format.

        Args:
            category_str: Raw category string

        Returns:
            Normalized category or None
        """
        category_str = category_str.lower().strip()

        # Check aliases
        if category_str in self.CATEGORY_ALIASES:
            return self.CATEGORY_ALIASES[category_str]

        # Check standard categories
        if category_str in ["people", "project", "idea"]:
            return category_str

        return None


# Global instance
fix_handler = FixHandler()
