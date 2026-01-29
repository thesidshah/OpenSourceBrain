"""OpenAI service for classification and summarization."""
import json
import re
from typing import Optional
from openai import AsyncOpenAI
from loguru import logger
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.config import settings
from app.models.schemas import ClassificationResult
from app.prompts.classifier import CLASSIFIER_PROMPT
from app.prompts.summaries import DAILY_SUMMARY_PROMPT, WEEKLY_REVIEW_PROMPT


class OpenAIService:
    """Service for OpenAI API interactions."""

    def __init__(self):
        """Initialize OpenAI client with lazy loading."""
        self._client: Optional[AsyncOpenAI] = None

    @property
    def client(self) -> AsyncOpenAI:
        """Get or create OpenAI client (lazy initialization)."""
        if self._client is None:
            self._client = AsyncOpenAI(api_key=settings.openai_api_key)
        return self._client

    @property
    def model(self) -> str:
        """Get configured model name."""
        return settings.openai_model

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError)),
        reraise=True,
    )
    async def _call_openai(
        self,
        messages: list,
        temperature: float = 0.3,
    ) -> Optional[str]:
        """
        Call OpenAI API with retry logic.

        Args:
            messages: List of messages for the API
            temperature: Temperature for response generation

        Returns:
            Response content or None
        """
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
        )
        return response.choices[0].message.content

    async def classify_input(self, user_input: str) -> Optional[ClassificationResult]:
        """
        Classify user input into people, project, or idea.

        Args:
            user_input: Raw user message

        Returns:
            ClassificationResult with category, confidence, and extracted data
        """
        try:
            content = await self._call_openai(
                messages=[
                    {"role": "system", "content": CLASSIFIER_PROMPT},
                    {"role": "user", "content": user_input},
                ],
                temperature=0.3,
            )

            if not content:
                logger.warning("Empty response from OpenAI")
                return None

            # Extract JSON from response
            json_match = re.search(r"\{.*\}", content, re.DOTALL)

            if not json_match:
                logger.warning(f"No JSON found in GPT response: {content}")
                return None

            result_dict = json.loads(json_match.group())
            return ClassificationResult(**result_dict)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from GPT: {e}")
            return None
        except Exception as e:
            logger.error(f"Error in classification: {e}")
            return None

    async def generate_daily_summary(
        self, projects: list, followups: list
    ) -> Optional[str]:
        """
        Generate a daily summary of active items.

        Args:
            projects: List of active projects
            followups: List of people to follow up with

        Returns:
            Formatted summary message
        """
        try:
            prompt = DAILY_SUMMARY_PROMPT.format(
                projects=self._format_items(projects),
                followups=self._format_items(followups),
            )

            return await self._call_openai(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )

        except Exception as e:
            logger.error(f"Error generating daily summary: {e}")
            return None

    async def generate_weekly_review(
        self, activity: list, projects: list, people: list
    ) -> Optional[str]:
        """
        Generate a weekly review.

        Args:
            activity: List of captured items this week
            projects: List of all active projects
            people: List of all people

        Returns:
            Formatted review message
        """
        try:
            prompt = WEEKLY_REVIEW_PROMPT.format(
                activity=self._format_items(activity),
                projects=self._format_items(projects),
                people=self._format_items(people),
            )

            return await self._call_openai(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )

        except Exception as e:
            logger.error(f"Error generating weekly review: {e}")
            return None

    @staticmethod
    def _format_items(items: list) -> str:
        """Format items for prompt inclusion."""
        if not items:
            return "No items"
        return "\n".join([f"- {str(item)}" for item in items])


# Global instance
openai_service = OpenAIService()
