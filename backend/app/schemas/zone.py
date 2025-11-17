"""
Zone schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.zone import ZoneType


class ZoneBase(BaseModel):
    name: str = Field(..., description="Zone name")
    zone_type: ZoneType = Field(..., description="Zone type")
    coordinates: List[List[float]] = Field(..., description="Polygon coordinates [[x,y], ...]")


class ZoneCreate(ZoneBase):
    camera_id: str = Field(..., description="Camera ID")
    is_active: bool = Field(True)
    alert_enabled: bool = Field(True)
    loitering_threshold: int = Field(30, ge=5, le=300, description="Loitering threshold in seconds")
    crowd_threshold: int = Field(10, ge=1, le=100, description="Crowd threshold")
    object_classes: List[str] = Field(default_factory=list, description="Object classes to monitor")
    schedule_enabled: bool = Field(False)
    schedule_config: dict = Field(default_factory=dict)


class ZoneUpdate(BaseModel):
    name: Optional[str] = None
    zone_type: Optional[ZoneType] = None
    coordinates: Optional[List[List[float]]] = None
    is_active: Optional[bool] = None
    alert_enabled: Optional[bool] = None
    loitering_threshold: Optional[int] = Field(None, ge=5, le=300)
    crowd_threshold: Optional[int] = Field(None, ge=1, le=100)
    object_classes: Optional[List[str]] = None
    schedule_enabled: Optional[bool] = None
    schedule_config: Optional[dict] = None


class ZoneResponse(ZoneBase):
    id: str
    camera_id: str
    is_active: bool
    alert_enabled: bool
    loitering_threshold: int
    crowd_threshold: int
    object_classes: List[str]
    schedule_enabled: bool
    schedule_config: dict
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
