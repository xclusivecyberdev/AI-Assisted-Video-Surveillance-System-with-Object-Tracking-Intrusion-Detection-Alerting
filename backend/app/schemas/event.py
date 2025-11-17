"""
Event schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.event import EventType, EventSeverity


class EventBase(BaseModel):
    event_type: EventType
    severity: EventSeverity
    description: Optional[str] = None


class EventCreate(EventBase):
    camera_id: str
    zone_id: Optional[str] = None
    object_class: Optional[str] = None
    object_id: Optional[str] = None
    bounding_box: Optional[List[float]] = None
    confidence: Optional[float] = None
    metadata: dict = Field(default_factory=dict)


class EventUpdate(BaseModel):
    is_acknowledged: Optional[bool] = None
    acknowledged_by: Optional[str] = None


class EventResponse(EventBase):
    id: str
    camera_id: str
    zone_id: Optional[str]
    object_class: Optional[str]
    object_id: Optional[str]
    bounding_box: Optional[List[float]]
    confidence: Optional[float]
    metadata: dict
    thumbnail_path: Optional[str]
    video_clip_path: Optional[str]
    frame_path: Optional[str]
    started_at: datetime
    ended_at: Optional[datetime]
    created_at: datetime
    is_acknowledged: bool
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[datetime]
    alert_sent: bool
    alert_sent_at: Optional[datetime]

    class Config:
        from_attributes = True


class EventFilter(BaseModel):
    camera_ids: Optional[List[str]] = None
    event_types: Optional[List[EventType]] = None
    severities: Optional[List[EventSeverity]] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_acknowledged: Optional[bool] = None
    limit: int = Field(100, ge=1, le=1000)
    offset: int = Field(0, ge=0)
