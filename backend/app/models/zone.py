"""
Zone model for defining detection zones
"""
from sqlalchemy import Column, String, Boolean, DateTime, JSON, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

from app.core.database import Base


class ZoneType(str, enum.Enum):
    """Zone types"""
    RESTRICTED = "restricted"  # No entry allowed
    PERIMETER = "perimeter"  # Border monitoring
    COUNTING = "counting"  # Count objects crossing line
    LOITERING = "loitering"  # Detect stationary objects
    CROWDING = "crowding"  # Detect crowd density


class Zone(Base):
    """Zone model"""
    __tablename__ = "zones"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    camera_id = Column(String, ForeignKey("cameras.id"), nullable=False)
    name = Column(String, nullable=False)
    zone_type = Column(Enum(ZoneType), nullable=False)

    # Polygon coordinates [[x1,y1], [x2,y2], ...]
    coordinates = Column(JSON, nullable=False)

    # Zone settings
    is_active = Column(Boolean, default=True)
    alert_enabled = Column(Boolean, default=True)

    # Type-specific settings
    loitering_threshold = Column(Integer, default=30)  # seconds
    crowd_threshold = Column(Integer, default=10)  # number of people
    object_classes = Column(JSON, default=list)  # Classes to monitor in this zone

    # Schedule
    schedule_enabled = Column(Boolean, default=False)
    schedule_config = Column(JSON, default=dict)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    camera = relationship("Camera", back_populates="zones")
    events = relationship("Event", back_populates="zone")
