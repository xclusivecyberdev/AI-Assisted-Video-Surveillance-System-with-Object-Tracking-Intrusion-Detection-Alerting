"""
Event model for detected events
"""
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, Float, Integer, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class EventType(str, enum.Enum):
    """Event types"""
    INTRUSION = "intrusion"
    PERIMETER_BREACH = "perimeter_breach"
    LOITERING = "loitering"
    ABANDONED_OBJECT = "abandoned_object"
    CROWD_DENSITY = "crowd_density"
    VEHICLE_COUNTING = "vehicle_counting"
    PERSON_COUNTING = "person_counting"
    UNUSUAL_MOVEMENT = "unusual_movement"
    LINE_CROSSING = "line_crossing"


class EventSeverity(str, enum.Enum):
    """Event severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Event(Base):
    """Event model"""
    __tablename__ = "events"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    camera_id = Column(String, ForeignKey("cameras.id"), nullable=False)
    zone_id = Column(String, ForeignKey("zones.id"), nullable=True)

    event_type = Column(Enum(EventType), nullable=False)
    severity = Column(Enum(EventSeverity), default=EventSeverity.MEDIUM)

    # Event details
    description = Column(String)
    confidence = Column(Float)

    # Detection details
    object_class = Column(String)
    object_id = Column(String)  # Tracking ID
    bounding_box = Column(JSON)  # [x, y, w, h]
    frame_coordinates = Column(JSON)  # Additional position data

    # Event metadata
    metadata = Column(JSON, default=dict)  # Additional event-specific data

    # Media
    thumbnail_path = Column(String)
    video_clip_path = Column(String)
    frame_path = Column(String)

    # Timestamps
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Status
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_by = Column(String)
    acknowledged_at = Column(DateTime)

    # Alert status
    alert_sent = Column(Boolean, default=False)
    alert_sent_at = Column(DateTime)

    # Relationships
    camera = relationship("Camera", back_populates="events")
    zone = relationship("Zone", back_populates="events")
    alerts = relationship("Alert", back_populates="event")


class Alert(Base):
    """Alert notifications sent for events"""
    __tablename__ = "alerts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    event_id = Column(String, ForeignKey("events.id"), nullable=False)

    channel = Column(String, nullable=False)  # email, sms, push, webhook
    recipient = Column(String, nullable=False)
    status = Column(String, default="pending")  # pending, sent, failed
    error_message = Column(String)

    sent_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    event = relationship("Event", back_populates="alerts")


class AlertSubscription(Base):
    """User alert subscriptions"""
    __tablename__ = "alert_subscriptions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)

    # Subscription settings
    channel = Column(String, nullable=False)  # email, sms, push
    contact = Column(String, nullable=False)  # email address, phone number, etc.

    # Filters
    camera_ids = Column(JSON, default=list)  # Empty = all cameras
    event_types = Column(JSON, default=list)  # Empty = all types
    min_severity = Column(Enum(EventSeverity), default=EventSeverity.LOW)

    # Schedule
    schedule_enabled = Column(Boolean, default=False)
    schedule_config = Column(JSON, default=dict)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="alert_subscriptions")
