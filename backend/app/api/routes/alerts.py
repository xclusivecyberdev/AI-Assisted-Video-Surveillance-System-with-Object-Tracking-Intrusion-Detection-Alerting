"""
Alert API routes
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.event import AlertSubscription, Alert
from app.models.user import User
from app.schemas.alert import (
    AlertSubscriptionCreate,
    AlertSubscriptionUpdate,
    AlertSubscriptionResponse,
    AlertResponse,
    TestNotificationRequest
)
from app.services.notifications.notification_manager import NotificationManager

router = APIRouter()
notification_manager = NotificationManager()


@router.post("/subscriptions", response_model=AlertSubscriptionResponse, status_code=status.HTTP_201_CREATED)
async def create_subscription(
    subscription_data: AlertSubscriptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Create alert subscription"""
    subscription = AlertSubscription(
        user_id=current_user.id,
        **subscription_data.model_dump()
    )

    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    return subscription


@router.get("/subscriptions", response_model=List[AlertSubscriptionResponse])
async def list_subscriptions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List current user's alert subscriptions"""
    subscriptions = db.query(AlertSubscription).filter(
        AlertSubscription.user_id == current_user.id
    ).all()

    return subscriptions


@router.get("/subscriptions/{subscription_id}", response_model=AlertSubscriptionResponse)
async def get_subscription(
    subscription_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get alert subscription by ID"""
    subscription = db.query(AlertSubscription).filter(
        AlertSubscription.id == subscription_id,
        AlertSubscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    return subscription


@router.put("/subscriptions/{subscription_id}", response_model=AlertSubscriptionResponse)
async def update_subscription(
    subscription_id: str,
    subscription_data: AlertSubscriptionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update alert subscription"""
    subscription = db.query(AlertSubscription).filter(
        AlertSubscription.id == subscription_id,
        AlertSubscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    update_dict = subscription_data.model_dump(exclude_unset=True)

    for field, value in update_dict.items():
        setattr(subscription, field, value)

    db.commit()
    db.refresh(subscription)

    return subscription


@router.delete("/subscriptions/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_subscription(
    subscription_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Delete alert subscription"""
    subscription = db.query(AlertSubscription).filter(
        AlertSubscription.id == subscription_id,
        AlertSubscription.user_id == current_user.id
    ).first()

    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")

    db.delete(subscription)
    db.commit()

    return None


@router.get("/history", response_model=List[AlertResponse])
async def list_alerts(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List alert history"""
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).offset(skip).limit(limit).all()
    return alerts


@router.post("/test", response_model=dict)
async def test_notification(
    test_data: TestNotificationRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Send a test notification"""
    success = await notification_manager.send_test_notification(
        test_data.channel,
        test_data.recipient
    )

    if success:
        return {"status": "sent", "channel": test_data.channel}
    else:
        raise HTTPException(status_code=500, detail="Failed to send test notification")
