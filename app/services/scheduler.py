"""Scheduler service for daily and weekly summaries."""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger
from pytz import timezone as pytz_timezone

from app.config import settings
from app.services.openai_service import openai_service
from app.services.notion_service import notion_service
from app.services.whatsapp_service import whatsapp_service


class SchedulerService:
    """Service for scheduling recurring tasks."""

    def __init__(self):
        """Initialize scheduler."""
        self.scheduler = AsyncIOScheduler()
        self._jobs_configured = False

    def _setup_jobs(self):
        """Set up scheduled jobs with timezone support."""
        if self._jobs_configured:
            return

        # Get configured timezone
        try:
            user_tz = pytz_timezone(settings.timezone)
        except Exception as e:
            logger.warning(f"Invalid timezone '{settings.timezone}', using UTC: {e}")
            user_tz = pytz_timezone("UTC")

        # Parse time settings
        daily_hour, daily_minute = map(int, settings.daily_summary_time.split(":"))
        weekly_hour, weekly_minute = map(int, settings.weekly_summary_time.split(":"))

        # Daily summary
        self.scheduler.add_job(
            self._send_daily_summary,
            CronTrigger(hour=daily_hour, minute=daily_minute, timezone=user_tz),
            id="daily_summary",
            name="Daily Summary",
            replace_existing=True,
        )

        # Weekly review
        self.scheduler.add_job(
            self._send_weekly_review,
            CronTrigger(
                day_of_week=settings.weekly_summary_day,
                hour=weekly_hour,
                minute=weekly_minute,
                timezone=user_tz,
            ),
            id="weekly_review",
            name="Weekly Review",
            replace_existing=True,
        )

        # Cleanup old captures every hour
        self.scheduler.add_job(
            self._cleanup_old_captures,
            IntervalTrigger(hours=1),
            id="cleanup_captures",
            name="Cleanup Old Captures",
            replace_existing=True,
        )

        self._jobs_configured = True
        logger.info(f"Scheduler jobs configured with timezone: {settings.timezone}")

    async def _send_daily_summary(self):
        """Send daily summary to WhatsApp."""
        try:
            logger.info("Generating daily summary...")

            # Query data
            projects = await notion_service.query_active_projects()
            followups = await notion_service.query_upcoming_followups()

            # Generate summary
            summary = await openai_service.generate_daily_summary(projects, followups)

            if summary:
                # Send via WhatsApp
                sent = await whatsapp_service.send_message(
                    settings.your_whatsapp_number,
                    summary,
                )
                if sent:
                    logger.info("Daily summary sent")
                else:
                    logger.error("Failed to send daily summary via WhatsApp")
            else:
                logger.warning("Failed to generate daily summary")

        except Exception as e:
            logger.error(f"Error in daily summary job: {e}")

    async def _send_weekly_review(self):
        """Send weekly review to WhatsApp."""
        try:
            logger.info("Generating weekly review...")

            # Query data
            activity = await notion_service.query_last_week_activity()
            projects = await notion_service.query_active_projects()
            people = await notion_service.query_all_people()

            # Generate review
            review = await openai_service.generate_weekly_review(activity, projects, people)

            if review:
                # Send via WhatsApp
                sent = await whatsapp_service.send_message(
                    settings.your_whatsapp_number,
                    review,
                )
                if sent:
                    logger.info("Weekly review sent")
                else:
                    logger.error("Failed to send weekly review via WhatsApp")
            else:
                logger.warning("Failed to generate weekly review")

        except Exception as e:
            logger.error(f"Error in weekly review job: {e}")

    async def _cleanup_old_captures(self):
        """Clean up old capture entries from memory."""
        try:
            # Import here to avoid circular import
            from app.handlers.message_handler import cleanup_old_captures
            removed = cleanup_old_captures(max_age_hours=24)
            if removed > 0:
                logger.info(f"Cleaned up {removed} old capture entries")
        except Exception as e:
            logger.error(f"Error in cleanup job: {e}")

    def start(self):
        """Start the scheduler."""
        self._setup_jobs()
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started")

    def stop(self):
        """Stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")


# Global instance
scheduler_service = SchedulerService()
