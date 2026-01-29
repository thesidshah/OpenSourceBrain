"""Pydantic models for data validation."""
from pydantic import BaseModel
from typing import Optional, Literal, Dict, Any
from datetime import datetime


# Classification Models
class ClassificationResult(BaseModel):
    """Result from OpenAI classification."""

    category: Literal["people", "project", "idea"]
    confidence: float
    extracted: Dict[str, Any]


class PersonData(BaseModel):
    """Data for a person entry."""

    name: str
    contact: Optional[str] = None
    follow_up: str


class ProjectData(BaseModel):
    """Data for a project entry."""

    name: str
    status: Literal["active", "waiting", "blocked", "someday", "done"]
    action: str
    notes: Optional[str] = None


class IdeaData(BaseModel):
    """Data for an idea entry."""

    title: str
    one_liner: str
    elaboration: Optional[str] = None


# Inbox Log Models
class InboxLogEntry(BaseModel):
    """Entry in the inbox log."""

    input: str
    category: Literal["people", "project", "idea"]
    confidence: float
    status: Literal["captured", "needs_review", "corrected", "error"]
    stored_to: Optional[str] = None
    created: datetime


# WhatsApp Models
class WhatsAppMessage(BaseModel):
    """Incoming WhatsApp message."""

    from_number: str
    message: str
    timestamp: str


class WhatsAppSendRequest(BaseModel):
    """Request to send WhatsApp message."""

    to: str
    message: str


# API Response Models
class APIResponse(BaseModel):
    """Standard API response."""

    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


# Last Capture State
class LastCapture(BaseModel):
    """Tracks the last capture for a user."""

    user_id: str
    inbox_log_id: str
    category: str
    stored_entry_id: Optional[str] = None
    timestamp: datetime
