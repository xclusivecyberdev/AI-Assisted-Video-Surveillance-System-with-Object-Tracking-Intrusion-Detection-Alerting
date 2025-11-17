"""
Analytics API routes
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.event import Event, EventType, EventSeverity
from app.models.camera import Camera
from app.models.user import User

router = APIRouter()


@router.get("/dashboard")
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get dashboard statistics"""
    # Total cameras
    total_cameras = db.query(Camera).count()
    active_cameras = db.query(Camera).filter(Camera.is_active == True).count()

    # Events today
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    events_today = db.query(Event).filter(Event.created_at >= today).count()

    # Events this week
    week_ago = datetime.utcnow() - timedelta(days=7)
    events_this_week = db.query(Event).filter(Event.created_at >= week_ago).count()

    # Unacknowledged events
    unacknowledged = db.query(Event).filter(Event.is_acknowledged == False).count()

    # High severity events today
    critical_today = db.query(Event).filter(
        Event.created_at >= today,
        Event.severity.in_([EventSeverity.HIGH, EventSeverity.CRITICAL])
    ).count()

    return {
        'cameras': {
            'total': total_cameras,
            'active': active_cameras,
            'offline': total_cameras - active_cameras
        },
        'events': {
            'today': events_today,
            'this_week': events_this_week,
            'unacknowledged': unacknowledged,
            'critical_today': critical_today
        }
    }


@router.get("/events/timeline")
async def get_events_timeline(
    days: int = Query(7, ge=1, le=90),
    camera_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get events timeline (count by day)"""
    start_date = datetime.utcnow() - timedelta(days=days)

    query = db.query(
        func.date(Event.created_at).label('date'),
        func.count(Event.id).label('count')
    ).filter(Event.created_at >= start_date)

    if camera_id:
        query = query.filter(Event.camera_id == camera_id)

    results = query.group_by(func.date(Event.created_at)).all()

    return [
        {'date': str(result.date), 'count': result.count}
        for result in results
    ]


@router.get("/events/heatmap")
async def get_events_heatmap(
    days: int = Query(7, ge=1, le=90),
    camera_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get events heatmap (count by hour of day)"""
    start_date = datetime.utcnow() - timedelta(days=days)

    query = db.query(
        func.extract('hour', Event.created_at).label('hour'),
        func.count(Event.id).label('count')
    ).filter(Event.created_at >= start_date)

    if camera_id:
        query = query.filter(Event.camera_id == camera_id)

    results = query.group_by(func.extract('hour', Event.created_at)).all()

    # Create full 24-hour array
    heatmap = [0] * 24
    for result in results:
        hour = int(result.hour)
        heatmap[hour] = result.count

    return {
        'hours': list(range(24)),
        'counts': heatmap
    }


@router.get("/events/by-type")
async def get_events_by_type(
    days: int = Query(7, ge=1, le=90),
    camera_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get event counts by type"""
    start_date = datetime.utcnow() - timedelta(days=days)

    query = db.query(
        Event.event_type,
        func.count(Event.id).label('count')
    ).filter(Event.created_at >= start_date)

    if camera_id:
        query = query.filter(Event.camera_id == camera_id)

    results = query.group_by(Event.event_type).all()

    return [
        {'type': result.event_type.value, 'count': result.count}
        for result in results
    ]


@router.get("/events/by-severity")
async def get_events_by_severity(
    days: int = Query(7, ge=1, le=90),
    camera_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get event counts by severity"""
    start_date = datetime.utcnow() - timedelta(days=days)

    query = db.query(
        Event.severity,
        func.count(Event.id).label('count')
    ).filter(Event.created_at >= start_date)

    if camera_id:
        query = query.filter(Event.camera_id == camera_id)

    results = query.group_by(Event.severity).all()

    return [
        {'severity': result.severity.value, 'count': result.count}
        for result in results
    ]


@router.get("/cameras/health")
async def get_camera_health(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get camera health status"""
    cameras = db.query(Camera).all()

    health_data = []
    for camera in cameras:
        # Calculate uptime
        uptime = 0
        if camera.last_frame_at:
            time_since_last = (datetime.utcnow() - camera.last_frame_at).seconds
            uptime = 100 if time_since_last < 60 else 0

        # Count recent events
        hour_ago = datetime.utcnow() - timedelta(hours=1)
        recent_events = db.query(Event).filter(
            Event.camera_id == camera.id,
            Event.created_at >= hour_ago
        ).count()

        health_data.append({
            'camera_id': camera.id,
            'name': camera.name,
            'status': camera.status,
            'is_active': camera.is_active,
            'uptime_percentage': uptime,
            'last_frame_at': camera.last_frame_at,
            'recent_events': recent_events,
            'error_message': camera.error_message
        })

    return health_data


@router.get("/objects/count")
async def get_object_counts(
    days: int = Query(7, ge=1, le=90),
    camera_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get object detection counts"""
    start_date = datetime.utcnow() - timedelta(days=days)

    query = db.query(
        Event.object_class,
        func.count(Event.id).label('count')
    ).filter(
        Event.created_at >= start_date,
        Event.object_class.isnot(None)
    )

    if camera_id:
        query = query.filter(Event.camera_id == camera_id)

    results = query.group_by(Event.object_class).all()

    return [
        {'object_class': result.object_class, 'count': result.count}
        for result in results
        if result.object_class
    ]
