"""
Camera API routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_active_user, require_admin
from app.models.camera import Camera
from app.models.user import User
from app.schemas.camera import CameraCreate, CameraUpdate, CameraResponse, CameraStatus
from app.services.video.stream_manager import StreamManager

router = APIRouter()

# This will be injected from main app
stream_manager: StreamManager = None


def get_stream_manager():
    """Get stream manager instance"""
    from app.main import stream_manager as sm
    return sm


@router.post("/", response_model=CameraResponse, status_code=status.HTTP_201_CREATED)
async def create_camera(
    camera_data: CameraCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Create a new camera"""
    camera = Camera(**camera_data.model_dump())
    db.add(camera)
    db.commit()
    db.refresh(camera)

    # Start stream if active
    if camera.is_active:
        sm = get_stream_manager()
        await sm.add_stream(camera.id, camera.rtsp_url)

    return camera


@router.get("/", response_model=List[CameraResponse])
async def list_cameras(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all cameras"""
    cameras = db.query(Camera).offset(skip).limit(limit).all()
    return cameras


@router.get("/{camera_id}", response_model=CameraResponse)
async def get_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get camera by ID"""
    camera = db.query(Camera).filter(Camera.id == camera_id).first()

    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    return camera


@router.put("/{camera_id}", response_model=CameraResponse)
async def update_camera(
    camera_id: str,
    camera_data: CameraUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Update camera"""
    camera = db.query(Camera).filter(Camera.id == camera_id).first()

    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    # Update fields
    update_dict = camera_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(camera, field, value)

    db.commit()
    db.refresh(camera)

    # Handle stream state changes
    sm = get_stream_manager()

    if camera.is_active:
        # Start or restart stream
        await sm.remove_stream(camera_id)
        await sm.add_stream(camera.id, camera.rtsp_url)
    else:
        # Stop stream
        await sm.remove_stream(camera_id)

    return camera


@router.delete("/{camera_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Delete camera"""
    camera = db.query(Camera).filter(Camera.id == camera_id).first()

    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    # Stop stream
    sm = get_stream_manager()
    await sm.remove_stream(camera_id)

    db.delete(camera)
    db.commit()

    return None


@router.get("/{camera_id}/status", response_model=CameraStatus)
async def get_camera_status(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get camera status"""
    camera = db.query(Camera).filter(Camera.id == camera_id).first()

    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    sm = get_stream_manager()
    stream_status = sm.get_stream_status(camera_id)

    return {
        'camera_id': camera_id,
        'status': camera.status,
        'is_streaming': stream_status.get('status') == 'active',
        'frame_count': stream_status.get('frame_count', 0),
        'error_count': stream_status.get('error_count', 0),
        'last_frame_time': stream_status.get('last_frame_time'),
        'active_tracks': 0,  # TODO: Get from tracker
        'recent_events': 0  # TODO: Get from events
    }


@router.post("/{camera_id}/start", response_model=dict)
async def start_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Start camera stream"""
    camera = db.query(Camera).filter(Camera.id == camera_id).first()

    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    sm = get_stream_manager()
    success = await sm.add_stream(camera.id, camera.rtsp_url)

    if success:
        camera.is_active = True
        camera.status = "online"
        db.commit()
        return {"status": "started", "camera_id": camera_id}
    else:
        camera.status = "error"
        db.commit()
        raise HTTPException(status_code=500, detail="Failed to start stream")


@router.post("/{camera_id}/stop", response_model=dict)
async def stop_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Stop camera stream"""
    camera = db.query(Camera).filter(Camera.id == camera_id).first()

    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    sm = get_stream_manager()
    await sm.remove_stream(camera_id)

    camera.is_active = False
    camera.status = "offline"
    db.commit()

    return {"status": "stopped", "camera_id": camera_id}
