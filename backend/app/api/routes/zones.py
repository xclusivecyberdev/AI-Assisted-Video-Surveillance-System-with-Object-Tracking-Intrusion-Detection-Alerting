"""
Zone API routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_active_user, require_admin
from app.models.zone import Zone
from app.models.camera import Camera
from app.models.user import User
from app.schemas.zone import ZoneCreate, ZoneUpdate, ZoneResponse

router = APIRouter()


@router.post("/", response_model=ZoneResponse, status_code=status.HTTP_201_CREATED)
async def create_zone(
    zone_data: ZoneCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Create a new zone"""
    # Verify camera exists
    camera = db.query(Camera).filter(Camera.id == zone_data.camera_id).first()
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")

    zone = Zone(**zone_data.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)

    return zone


@router.get("/", response_model=List[ZoneResponse])
async def list_zones(
    camera_id: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all zones"""
    query = db.query(Zone)

    if camera_id:
        query = query.filter(Zone.camera_id == camera_id)

    zones = query.offset(skip).limit(limit).all()
    return zones


@router.get("/{zone_id}", response_model=ZoneResponse)
async def get_zone(
    zone_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get zone by ID"""
    zone = db.query(Zone).filter(Zone.id == zone_id).first()

    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    return zone


@router.put("/{zone_id}", response_model=ZoneResponse)
async def update_zone(
    zone_id: str,
    zone_data: ZoneUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Update zone"""
    zone = db.query(Zone).filter(Zone.id == zone_id).first()

    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    update_dict = zone_data.model_dump(exclude_unset=True)

    for field, value in update_dict.items():
        setattr(zone, field, value)

    db.commit()
    db.refresh(zone)

    return zone


@router.delete("/{zone_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_zone(
    zone_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Delete zone"""
    zone = db.query(Zone).filter(Zone.id == zone_id).first()

    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    db.delete(zone)
    db.commit()

    return None
