"""
Alert schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.event import EventSeverity, EventType


class AlertSubscriptionBase(BaseModel):
    channel: str = Field(..., description="Notification channel: email, sms, push")
    contact: str = Field(..., description="Contact info (email, phone, token)")


class AlertSubscriptionCreate(AlertSubscriptionBase):
    camera_ids: List[str] = Field(default_factory=list, description="Camera IDs (empty = all)")
    event_types: List[EventType] = Field(default_factory=list, description="Event types (empty = all)")
    min_severity: EventSeverity = Field(EventSeverity.LOW)
    schedule_enabled: bool = Field(False)
    schedule_config: dict = Field(default_factory=dict)


class AlertSubscriptionUpdate(BaseModel):
    channel: Optional[str] = None
    contact: Optional[str] = None
    camera_ids: Optional[List[str]] = None
    event_types: Optional[List[EventType]] = None
    min_severity: Optional[EventSeverity] = None
    schedule_enabled: Optional[bool] = None
    schedule_config: Optional[dict] = None
    is_active: Optional[bool] = None


class AlertSubscriptionResponse(AlertSubscriptionBase):
    id: str
    user_id: str
    camera_ids: List[str]
    event_types: List[EventType]
    min_severity: EventSeverity
    schedule_enabled: bool
    schedule_config: dict
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    id: str
    event_id: str
    channel: str
    recipient: str
    status: str
    error_message: Optional[str]
    sent_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class TestNotificationRequest(BaseModel):
    channel: str = Field(..., description="Notification channel")
    recipient: str = Field(..., description="Recipient address")
