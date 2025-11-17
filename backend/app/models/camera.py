"""
Camera model
"""
from sqlalchemy import Column, String, Boolean, DateTime, Integer, JSON, Float
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


class Camera(Base):
    """Camera model"""
    __tablename__ = "cameras"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    description = Column(String)
    rtsp_url = Column(String, nullable=False)
    location = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)

    # Camera settings
    is_active = Column(Boolean, default=True)
    is_recording = Column(Boolean, default=True)
    fps = Column(Integer, default=15)
    resolution_width = Column(Integer, default=1280)
    resolution_height = Column(Integer, default=720)

    # Detection settings
    detection_enabled = Column(Boolean, default=True)
    detection_classes = Column(JSON, default=list)  # List of classes to detect
    confidence_threshold = Column(Float, default=0.5)
    tracking_enabled = Column(Boolean, default=True)

    # Scheduling
    schedule_enabled = Column(Boolean, default=False)
    schedule_config = Column(JSON, default=dict)  # Time ranges for monitoring

    # Status
    status = Column(String, default="offline")  # online, offline, error
    last_frame_at = Column(DateTime)
    error_message = Column(String)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    zones = relationship("Zone", back_populates="camera", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="camera")
