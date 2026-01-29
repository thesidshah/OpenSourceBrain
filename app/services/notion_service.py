"""Notion service for database operations."""
from typing import Optional, List, Dict, Any
from notion_client import AsyncClient
from loguru import logger
from datetime import datetime, timedelta

from app.config import settings
from app.models.schemas import PersonData, ProjectData, IdeaData


class NotionService:
    """Service for Notion API interactions using async client."""

    def __init__(self):
        """Initialize Notion async client."""
        self.client: Optional[AsyncClient] = None
        self.people_db_id = settings.notion_people_db_id
        self.projects_db_id = settings.notion_projects_db_id
        self.ideas_db_id = settings.notion_ideas_db_id
        self.inbox_log_db_id = settings.notion_inbox_log_db_id

    def _get_client(self) -> AsyncClient:
        """Get or create async client (lazy initialization)."""
        if self.client is None:
            self.client = AsyncClient(auth=settings.notion_api_key)
        return self.client

    async def create_person(self, data: PersonData) -> Optional[str]:
        """
        Create a new person entry in Notion.

        Args:
            data: PersonData with name, contact, follow_up

        Returns:
            Page ID of created entry
        """
        try:
            client = self._get_client()
            response = await client.pages.create(
                parent={"database_id": self.people_db_id},
                properties={
                    "Name": {"title": [{"text": {"content": data.name}}]},
                    "Contact": {"rich_text": [{"text": {"content": data.contact or ""}}]},
                    "Follow Ups": {
                        "rich_text": [{"text": {"content": data.follow_up}}]
                    },
                    "Last Spoke": {"date": {"start": datetime.now().isoformat()}},
                },
            )
            logger.info(f"Created person: {data.name}")
            return response["id"]
        except Exception as e:
            logger.error(f"Error creating person: {e}")
            return None

    async def create_project(self, data: ProjectData) -> Optional[str]:
        """
        Create a new project entry in Notion.

        Args:
            data: ProjectData with name, status, action, notes

        Returns:
            Page ID of created entry
        """
        try:
            client = self._get_client()
            response = await client.pages.create(
                parent={"database_id": self.projects_db_id},
                properties={
                    "Name": {"title": [{"text": {"content": data.name}}]},
                    "Status": {"select": {"name": data.status}},
                    "Action": {"rich_text": [{"text": {"content": data.action}}]},
                    "Notes": {"rich_text": [{"text": {"content": data.notes or ""}}]},
                },
            )
            logger.info(f"Created project: {data.name}")
            return response["id"]
        except Exception as e:
            logger.error(f"Error creating project: {e}")
            return None

    async def create_idea(self, data: IdeaData) -> Optional[str]:
        """
        Create a new idea entry in Notion.

        Args:
            data: IdeaData with title, one_liner, elaboration

        Returns:
            Page ID of created entry
        """
        try:
            client = self._get_client()
            response = await client.pages.create(
                parent={"database_id": self.ideas_db_id},
                properties={
                    "Title": {"title": [{"text": {"content": data.title}}]},
                    "One Liner": {"rich_text": [{"text": {"content": data.one_liner}}]},
                    "Elaboration": {
                        "rich_text": [{"text": {"content": data.elaboration or ""}}]
                    },
                },
            )
            logger.info(f"Created idea: {data.title}")
            return response["id"]
        except Exception as e:
            logger.error(f"Error creating idea: {e}")
            return None

    async def create_inbox_log(
        self,
        input_text: str,
        category: str,
        confidence: float,
        status: str,
        stored_to: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Optional[str]:
        """
        Create an inbox log entry.

        Args:
            input_text: Original user input
            category: Category (people, project, idea)
            confidence: Confidence score
            status: Status (captured, needs_review, corrected, error)
            stored_to: Optional relation to stored entry
            user_id: User identifier for scoping fixes

        Returns:
            Page ID of created entry
        """
        try:
            client = self._get_client()
            # Truncate to 250 chars for better context retention
            properties = {
                "Input": {"title": [{"text": {"content": input_text[:250]}}]},
                "Category": {"select": {"name": category}},
                "Confidence": {"number": confidence},
                "Status": {"select": {"name": status}},
            }

            if stored_to:
                properties["Stored To"] = {
                    "relation": [{"id": stored_to}]
                }

            if user_id:
                properties["User"] = {
                    "rich_text": [{"text": {"content": user_id}}]
                }

            response = await client.pages.create(
                parent={"database_id": self.inbox_log_db_id},
                properties=properties,
            )
            logger.info(f"Created inbox log entry: {status}")
            return response["id"]
        except Exception as e:
            logger.error(f"Error creating inbox log: {e}")
            return None

    async def delete_entry(self, page_id: str) -> bool:
        """
        Delete an entry by page ID.

        Args:
            page_id: Notion page ID

        Returns:
            True if successful
        """
        try:
            client = self._get_client()
            await client.pages.update(page_id, archived=True)
            logger.info(f"Archived page: {page_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting entry: {e}")
            return False

    async def query_active_projects(self) -> List[Dict[str, Any]]:
        """
        Query all active projects.

        Returns:
            List of active project entries
        """
        try:
            client = self._get_client()
            response = await client.databases.query(
                database_id=self.projects_db_id,
                filter={
                    "property": "Status",
                    "select": {"equals": "active"},
                },
            )
            return response.get("results", [])
        except Exception as e:
            logger.error(f"Error querying active projects: {e}")
            return []

    async def query_upcoming_followups(self) -> List[Dict[str, Any]]:
        """
        Query people with upcoming follow-ups.

        Returns:
            List of people entries
        """
        try:
            client = self._get_client()
            response = await client.databases.query(
                database_id=self.people_db_id,
            )
            return response.get("results", [])
        except Exception as e:
            logger.error(f"Error querying follow-ups: {e}")
            return []

    async def query_last_week_activity(self) -> List[Dict[str, Any]]:
        """
        Query inbox log entries from the last 7 days.

        Returns:
            List of inbox log entries
        """
        try:
            client = self._get_client()
            one_week_ago = (datetime.now() - timedelta(days=7)).isoformat()
            response = await client.databases.query(
                database_id=self.inbox_log_db_id,
                filter={
                    "timestamp": "created_time",
                    "created_time": {"after": one_week_ago},
                },
                sorts=[{"timestamp": "created_time", "direction": "descending"}],
            )
            return response.get("results", [])
        except Exception as e:
            logger.error(f"Error querying last week activity: {e}")
            return []

    async def query_all_people(self) -> List[Dict[str, Any]]:
        """
        Query all people entries.

        Returns:
            List of people entries
        """
        try:
            client = self._get_client()
            response = await client.databases.query(
                database_id=self.people_db_id,
            )
            return response.get("results", [])
        except Exception as e:
            logger.error(f"Error querying all people: {e}")
            return []

    async def get_last_capture(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the last captured entry for a user.

        Args:
            user_id: User identifier

        Returns:
            Last inbox log entry or None
        """
        try:
            client = self._get_client()
            response = await client.databases.query(
                database_id=self.inbox_log_db_id,
                filter={
                    "property": "User",
                    "rich_text": {"contains": user_id},
                },
                sorts=[{"timestamp": "created_time", "direction": "descending"}],
                page_size=1,
            )
            results = response.get("results", [])
            return results[0] if results else None
        except Exception as e:
            logger.error(f"Error getting last capture: {e}")
            return None

    async def get_inbox_entry(self, inbox_log_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific inbox log entry by page ID.

        Args:
            inbox_log_id: Notion page ID for the inbox log

        Returns:
            Inbox log entry or None
        """
        try:
            client = self._get_client()
            return await client.pages.retrieve(page_id=inbox_log_id)
        except Exception as e:
            logger.error(f"Error retrieving inbox entry {inbox_log_id}: {e}")
            return None


# Global instance
notion_service = NotionService()
