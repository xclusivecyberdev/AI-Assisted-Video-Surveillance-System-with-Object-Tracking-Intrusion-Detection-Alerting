"""
Application Configuration
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""

    # Application
    APP_NAME: str = "AI Video Surveillance System"
    DEBUG: bool = False
    VERSION: str = "1.0.0"

    # API
    API_V1_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]

    # Database
    DATABASE_URL: str = "postgresql://surveillance:surveillance@db:5432/surveillance"

    # Redis
    REDIS_URL: str = "redis://redis:6379/0"

    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Video Processing
    MAX_CAMERAS: int = 32
    FRAME_WIDTH: int = 1280
    FRAME_HEIGHT: int = 720
    FPS_LIMIT: int = 15
    DETECTION_INTERVAL: int = 1  # Process every Nth frame

    # AI Models
    DETECTION_MODEL: str = "yolov8n"  # yolov8n, yolov8s, yolov8m, yolov8l, yolov8x
    DETECTION_CONFIDENCE: float = 0.5
    DETECTION_IOU_THRESHOLD: float = 0.45
    TRACKING_ALGORITHM: str = "bytetrack"  # bytetrack or deepsort
    MODEL_DEVICE: str = "cuda"  # cuda or cpu
    MODEL_PATH: str = "/app/models/weights"

    # Event Detection
    LOITERING_TIME_THRESHOLD: int = 30  # seconds
    ABANDONED_OBJECT_TIME: int = 60  # seconds
    CROWD_DENSITY_THRESHOLD: int = 10  # number of people
    PERIMETER_BUFFER_PIXELS: int = 20

    # Storage
    VIDEO_STORAGE_PATH: str = "/app/storage/videos"
    CLIP_DURATION: int = 30  # seconds
    CLIP_PRE_BUFFER: int = 5  # seconds before event
    CLIP_POST_BUFFER: int = 10  # seconds after event

    # Cloud Storage (Optional)
    S3_ENABLED: bool = False
    S3_BUCKET: Optional[str] = None
    S3_ACCESS_KEY: Optional[str] = None
    S3_SECRET_KEY: Optional[str] = None
    S3_ENDPOINT: Optional[str] = None

    # Notifications
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: Optional[str] = None

    # SMS (Twilio)
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_FROM_NUMBER: Optional[str] = None

    # Push Notifications (FCM)
    FCM_SERVER_KEY: Optional[str] = None

    # Data Retention
    EVENT_RETENTION_DAYS: int = 30
    VIDEO_RETENTION_DAYS: int = 7

    # Performance
    MAX_WORKERS: int = 4
    BATCH_SIZE: int = 1

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()
