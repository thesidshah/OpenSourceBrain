"""FastAPI main application."""
import os
import sys
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from loguru import logger
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.models.schemas import WhatsAppMessage, APIResponse
from app.services.scheduler import scheduler_service
from app.services.whatsapp_service import whatsapp_service
from app.handlers.message_handler import process_message


# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)


# Configure logging
logger.remove()
logger.add(
    sys.stderr,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    level="INFO",
)
logger.add(
    "logs/error.log",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    level="ERROR",
    rotation="10 MB",
)
logger.add(
    "logs/combined.log",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    rotation="50 MB",
    retention="7 days",
)


# Rate limiter
limiter = Limiter(key_func=get_remote_address)


def validate_configuration() -> None:
    """Validate required configuration settings on startup."""
    missing = settings.validate_required()
    if missing:
        logger.error(f"Missing required configuration: {', '.join(missing)}")
        logger.error("Please check your .env file. See .env.example for reference.")
        raise SystemExit(f"Configuration error: Missing required settings: {', '.join(missing)}")
    logger.info("Configuration validated successfully")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown."""
    # Startup
    logger.info("Starting SecondBrain application...")

    # Validate configuration
    validate_configuration()

    # Start scheduler
    scheduler_service.start()
    logger.info("Scheduler started")

    yield

    # Shutdown
    logger.info("Shutting down SecondBrain application...")
    scheduler_service.stop()
    logger.info("Scheduler stopped")


# Create FastAPI app
app = FastAPI(
    title="SecondBrain API",
    description="Personal knowledge management system",
    version="1.0.0",
    lifespan=lifespan,
)

# Add rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.get("/health")
async def health_check() -> APIResponse:
    """Health check endpoint."""
    bridge_status = await whatsapp_service.check_bridge_status()
    return APIResponse(
        success=True,
        message="SecondBrain API is running",
        data={
            "bridge_connected": bridge_status,
            "scheduler_running": scheduler_service.scheduler.running,
        },
    )


@app.post("/webhook/whatsapp")
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
async def whatsapp_webhook(request: Request, message: WhatsAppMessage) -> APIResponse:
    """
    Webhook endpoint for incoming WhatsApp messages.

    Args:
        request: FastAPI request object (for rate limiting)
        message: Incoming WhatsApp message

    Returns:
        API response
    """
    try:
        logger.info(f"Received message from {message.from_number}: {message.message}")

        # Process message
        response_text = await process_message(message.from_number, message.message)

        # Send response back via WhatsApp
        sent = await whatsapp_service.send_message(message.from_number, response_text)
        if not sent:
            logger.error("Failed to deliver WhatsApp response to user")
            raise HTTPException(
                status_code=503,
                detail="Processed message but failed to send WhatsApp response",
            )

        return APIResponse(
            success=True,
            message="Message processed",
            data={"response": response_text},
        )

    except Exception as e:
        logger.error(f"Error processing WhatsApp message: {e}")
        raise HTTPException(status_code=500, detail="Failed to process message")


@app.get("/status/scheduler")
async def scheduler_status() -> APIResponse:
    """Get scheduler status."""
    return APIResponse(
        success=True,
        message="Scheduler status retrieved",
        data={
            "running": scheduler_service.scheduler.running,
            "jobs": [
                {
                    "id": job.id,
                    "name": job.name,
                    "next_run_time": str(job.next_run_time),
                }
                for job in scheduler_service.scheduler.get_jobs()
            ],
        },
    )


@app.get("/")
async def root() -> dict:
    """Root endpoint."""
    return {
        "name": "SecondBrain API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "webhook": "/webhook/whatsapp",
            "scheduler_status": "/status/scheduler",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.python_api_port,
        reload=True,
    )
