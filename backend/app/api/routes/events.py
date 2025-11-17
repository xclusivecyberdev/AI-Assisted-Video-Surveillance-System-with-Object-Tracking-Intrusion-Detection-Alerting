"""
Event API routes
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.event import Event, EventType, EventSeverity
from app.models.user import User
from app.schemas.event import EventResponse, EventUpdate, EventFilter

router = APIRouter()


@router.get("/", response_model=List[EventResponse])
async def list_events(
    camera_id: Optional[str] = Query(None),
    event_type: Optional[EventType] = Query(None),
    severity: Optional[EventSeverity] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    is_acknowledged: Optional[bool] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List events with filters"""
    query = db.query(Event)

    # Apply filters
    if camera_id:
        query = query.filter(Event.camera_id == camera_id)

    if event_type:
        query = query.filter(Event.event_type == event_type)

    if severity:
        query = query.filter(Event.severity == severity)

    if start_date:
        query = query.filter(Event.created_at >= start_date)

    if end_date:
        query = query.filter(Event.created_at <= end_date)

    if is_acknowledged is not None:
        query = query.filter(Event.is_acknowledged == is_acknowledged)

    # Order by most recent
    query = query.order_by(Event.created_at.desc())

    events = query.offset(skip).limit(limit).all()
    return events


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get event by ID"""
    event = db.query(Event).filter(Event.id == event_id).first()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: str,
    event_data: EventUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update event (acknowledge, etc.)"""
    event = db.query(Event).filter(Event.id == event_id).first()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    update_dict = event_data.model_dump(exclude_unset=True)

    for field, value in update_dict.items():
        setattr(event, field, value)

    # Set acknowledged metadata
    if event_data.is_acknowledged:
        event.acknowledged_at = datetime.utcnow()
        event.acknowledged_by = current_user.id

    db.commit()
    db.refresh(event)

    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete event"""
    event = db.query(Event).filter(Event.id == event_id).first()

    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    db.delete(event)
    db.commit()

    return None


@router.get("/stats/summary", response_model=dict)
async def get_event_stats(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get event statistics summary"""
    query = db.query(Event)

    if start_date:
        query = query.filter(Event.created_at >= start_date)

    if end_date:
        query = query.filter(Event.created_at <= end_date)

    total_events = query.count()

    # Count by severity
    severity_counts = {}
    for sev in EventSeverity:
        count = query.filter(Event.severity == sev).count()
        severity_counts[sev.value] = count

    # Count by type
    type_counts = {}
    for evt_type in EventType:
        count = query.filter(Event.event_type == evt_type).count()
        type_counts[evt_type.value] = count

    # Acknowledged vs unacknowledged
    acknowledged = query.filter(Event.is_acknowledged == True).count()
    unacknowledged = query.filter(Event.is_acknowledged == False).count()

    return {
        'total_events': total_events,
        'by_severity': severity_counts,
        'by_type': type_counts,
        'acknowledged': acknowledged,
        'unacknowledged': unacknowledged
    }
