"""
AI-Powered Video Surveillance System - Main Application
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.core.database import engine, Base
from app.api.routes import cameras, events, users, analytics, zones, alerts
from app.services.video.stream_manager import StreamManager
from app.services.detection.detector_manager import DetectorManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global managers
stream_manager = StreamManager()
detector_manager = DetectorManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting AI Video Surveillance System...")

    # Create database tables
    Base.metadata.create_all(bind=engine)

    # Initialize detector manager
    await detector_manager.initialize()

    logger.info("System initialized successfully")

    yield

    # Shutdown
    logger.info("Shutting down system...")
    await stream_manager.stop_all_streams()
    await detector_manager.cleanup()
    logger.info("System shutdown complete")


app = FastAPI(
    title="AI Video Surveillance System",
    description="Real-time video surveillance with AI-powered object detection, tracking, and event alerts",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(cameras.router, prefix="/api/v1/cameras", tags=["cameras"])
app.include_router(events.router, prefix="/api/v1/events", tags=["events"])
app.include_router(users.router, prefix="/api/v1/users", tags=["users"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
app.include_router(zones.router, prefix="/api/v1/zones", tags=["zones"])
app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["alerts"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "AI Video Surveillance System",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_cameras": stream_manager.get_active_stream_count(),
        "detector_status": detector_manager.get_status()
    }


@app.websocket("/ws/live/{camera_id}")
async def websocket_live_feed(websocket: WebSocket, camera_id: str):
    """WebSocket endpoint for live camera feed with detections"""
    await websocket.accept()

    try:
        async for frame_data in stream_manager.stream_processed_frames(camera_id):
            await websocket.send_json(frame_data)
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for camera {camera_id}")
    except Exception as e:
        logger.error(f"WebSocket error for camera {camera_id}: {e}")
    finally:
        await websocket.close()


@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    """WebSocket endpoint for real-time event notifications"""
    await websocket.accept()

    try:
        # Subscribe to event stream
        async for event in stream_manager.event_stream():
            await websocket.send_json(event)
    except WebSocketDisconnect:
        logger.info("Events WebSocket disconnected")
    except Exception as e:
        logger.error(f"Events WebSocket error: {e}")
    finally:
        await websocket.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )
