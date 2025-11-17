"""
Camera schemas
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CameraBase(BaseModel):
    name: str = Field(..., description="Camera name")
    description: Optional[str] = Field(None, description="Camera description")
    rtsp_url: str = Field(..., description="RTSP stream URL")
    location: Optional[str] = Field(None, description="Camera location")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)


class CameraCreate(CameraBase):
    fps: int = Field(15, ge=1, le=30, description="Frames per second")
    resolution_width: int = Field(1280, ge=320, le=3840)
    resolution_height: int = Field(720, ge=240, le=2160)
    detection_enabled: bool = Field(True, description="Enable object detection")
    detection_classes: List[str] = Field(default_factory=list, description="Classes to detect")
    confidence_threshold: float = Field(0.5, ge=0.1, le=1.0)
    tracking_enabled: bool = Field(True, description="Enable object tracking")


class CameraUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    rtsp_url: Optional[str] = None
    location: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    is_active: Optional[bool] = None
    is_recording: Optional[bool] = None
    fps: Optional[int] = Field(None, ge=1, le=30)
    detection_enabled: Optional[bool] = None
    detection_classes: Optional[List[str]] = None
    confidence_threshold: Optional[float] = Field(None, ge=0.1, le=1.0)
    tracking_enabled: Optional[bool] = None
    schedule_enabled: Optional[bool] = None
    schedule_config: Optional[dict] = None


class CameraResponse(CameraBase):
    id: str
    is_active: bool
    is_recording: bool
    fps: int
    resolution_width: int
    resolution_height: int
    detection_enabled: bool
    detection_classes: List[str]
    confidence_threshold: float
    tracking_enabled: bool
    schedule_enabled: bool
    schedule_config: dict
    status: str
    last_frame_at: Optional[datetime]
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CameraStatus(BaseModel):
    camera_id: str
    status: str
    is_streaming: bool
    frame_count: int
    error_count: int
    last_frame_time: Optional[datetime]
    active_tracks: int
    recent_events: int
