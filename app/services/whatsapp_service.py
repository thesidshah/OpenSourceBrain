"""WhatsApp service for sending messages via bridge."""
import httpx
from loguru import logger
from typing import Optional

from app.config import settings


class WhatsAppService:
    """Service for WhatsApp communication via Node.js bridge."""

    def __init__(self):
        """Initialize WhatsApp service."""
        self.bridge_url = settings.whatsapp_bridge_url
        self.bridge_token = settings.whatsapp_bridge_token
        self.timeout = 10

    def _auth_headers(self) -> dict:
        """Build auth headers for bridge communication."""
        headers = {}
        if self.bridge_token:
            headers["x-bridge-token"] = self.bridge_token
        return headers

    async def send_message(self, to_number: str, message: str) -> bool:
        """
        Send a message via WhatsApp bridge.

        Args:
            to_number: Recipient phone number
            message: Message content

        Returns:
            True if successful
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.bridge_url}/send",
                    json={"to": to_number, "message": message},
                    headers=self._auth_headers(),
                    timeout=self.timeout,
                )

                if response.status_code == 200:
                    logger.info(f"Message sent to {to_number}")
                    return True
                else:
                    logger.error(
                        f"Failed to send message: {response.status_code} - {response.text}"
                    )
                    return False

        except Exception as e:
            logger.error(f"Error sending WhatsApp message: {e}")
            return False

    async def check_bridge_status(self) -> bool:
        """
        Check if WhatsApp bridge is running.

        Returns:
            True if bridge is accessible
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.bridge_url}/status",
                    headers=self._auth_headers(),
                    timeout=self.timeout,
                )
                return response.status_code == 200
        except Exception as e:
            logger.error(f"Bridge status check failed: {e}")
            return False


# Global instance
whatsapp_service = WhatsAppService()
