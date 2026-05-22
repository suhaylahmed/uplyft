import logging
import httpx
from typing import Optional
from app.config import get_settings

logger = logging.getLogger(__name__)

class NotificationService:
    """Service to send alerts to the developer (e.g. via Discord/Slack webhooks)."""
    
    def __init__(self):
        self.settings = get_settings()
        self.webhook_url = getattr(self.settings, "developer_alert_webhook_url", None)

    async def send_developer_alert(self, message: str):
        """Sends an alert to the configured webhook URL."""
        if not self.webhook_url:
            logger.info("Developer alert triggered but no webhook URL configured: %s", message)
            return

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Basic Discord/Slack compatible format
                payload = {"content": f"🚨 **Uplyft Developer Alert** 🚨\n{message}"}
                
                response = await client.post(self.webhook_url, json=payload)
                response.raise_for_status()
                logger.info("Developer alert sent successfully.")
        except Exception as e:
            logger.error("Failed to send developer alert: %s", e)

    async def notify_api_exhaustion(self, provider: str, error_detail: str):
        """Specific alert for API token exhaustion."""
        message = (
            f"**{provider} API Exhausted!**\n"
            f"Details: `{error_detail}`\n"
            "Action required: Top up your API credits to resume service."
        )
        await self.send_developer_alert(message)
