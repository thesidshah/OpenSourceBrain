"""Application configuration module."""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI
    openai_api_key: Optional[str] = Field(default=None)
    openai_model: str = Field(default="gpt-4-turbo")

    # Notion
    notion_api_key: Optional[str] = Field(default=None)
    notion_people_db_id: Optional[str] = Field(default=None)
    notion_projects_db_id: Optional[str] = Field(default=None)
    notion_ideas_db_id: Optional[str] = Field(default=None)
    notion_inbox_log_db_id: Optional[str] = Field(default=None)

    # WhatsApp Bridge
    whatsapp_bridge_url: str = Field(default="http://localhost:3001")
    whatsapp_bridge_token: Optional[str] = Field(default=None)
    your_whatsapp_number: Optional[str] = Field(default=None)

    # App
    python_api_port: int = Field(default=8000)
    node_bridge_port: int = Field(default=3001)
    confidence_threshold: float = Field(default=0.6)

    # Scheduler Settings
    daily_summary_time: str = Field(default="09:00")
    weekly_summary_day: int = Field(default=6)  # 0=Monday, 6=Sunday
    weekly_summary_time: str = Field(default="16:00")
    timezone: str = Field(default="UTC")

    # Rate Limiting
    rate_limit_per_minute: int = Field(default=30)

    model_config = {
        "env_file": ".env",
        "case_sensitive": False,
        "extra": "ignore",
    }

    def validate_required(self) -> list[str]:
        """
        Validate that required settings are present.

        Returns:
            List of missing required settings
        """
        missing = []
        required_fields = [
            ("openai_api_key", self.openai_api_key),
            ("notion_api_key", self.notion_api_key),
            ("notion_people_db_id", self.notion_people_db_id),
            ("notion_projects_db_id", self.notion_projects_db_id),
            ("notion_ideas_db_id", self.notion_ideas_db_id),
            ("notion_inbox_log_db_id", self.notion_inbox_log_db_id),
            ("whatsapp_bridge_token", self.whatsapp_bridge_token),
            ("your_whatsapp_number", self.your_whatsapp_number),
        ]
        for name, value in required_fields:
            if not value:
                missing.append(name)
        return missing


# Global settings instance
settings = Settings()
