"""Storage service for storing classified data to Notion databases."""
from typing import Optional
from loguru import logger

from app.models.schemas import PersonData, ProjectData, IdeaData
from app.services.notion_service import notion_service


async def store_to_database(category: str, extracted: dict) -> Optional[str]:
    """
    Store extracted data to appropriate Notion database.

    Args:
        category: Category (people, project, idea)
        extracted: Extracted data from classification

    Returns:
        Page ID of created entry or None
    """
    try:
        if category == "people":
            data = PersonData(
                name=extracted.get("name", ""),
                contact=extracted.get("contact"),
                follow_up=extracted.get("follow_up", ""),
            )
            return await notion_service.create_person(data)

        elif category == "project":
            data = ProjectData(
                name=extracted.get("name", ""),
                status=extracted.get("status", "active"),
                action=extracted.get("action", ""),
                notes=extracted.get("notes"),
            )
            return await notion_service.create_project(data)

        elif category == "idea":
            data = IdeaData(
                title=extracted.get("title", ""),
                one_liner=extracted.get("one_liner", ""),
                elaboration=extracted.get("elaboration"),
            )
            return await notion_service.create_idea(data)

    except Exception as e:
        logger.error(f"Error storing to database: {e}")

    return None
