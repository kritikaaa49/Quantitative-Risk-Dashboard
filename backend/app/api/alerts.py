from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import Alert, Portfolio
from app.schemas.schemas import AlertResponse, AlertCreate

router = APIRouter()

@router.get("/{portfolio_id}", response_model=List[AlertResponse])
async def list_portfolio_alerts(
    portfolio_id: str,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify portfolio ownership
    port_result = await db.execute(
        select(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == current_user.id)
    )
    if not port_result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Portfolio not found or permission denied."
        )

    result = await db.execute(
        select(Alert)
        .filter(Alert.portfolio_id == portfolio_id)
        .order_by(Alert.created_at.desc())
    )
    return result.scalars().all()

@router.post("/", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
async def trigger_new_alert(
    alert_in: AlertCreate,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Verify portfolio ownership
    port_result = await db.execute(
        select(Portfolio).filter(Portfolio.id == alert_in.portfolio_id, Portfolio.user_id == current_user.id)
    )
    if not port_result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="You are not authorized to create alerts for this portfolio."
        )

    new_alert = Alert(
        portfolio_id=alert_in.portfolio_id,
        metric_name=alert_in.metric_name,
        severity=alert_in.severity,
        threshold_value=alert_in.threshold_value,
        actual_value=alert_in.actual_value,
        message=alert_in.message,
        resolved=False
    )
    db.add(new_alert)
    await db.commit()
    await db.refresh(new_alert)
    return new_alert

@router.put("/{alert_id}/resolve", response_model=AlertResponse)
async def resolve_alert(
    alert_id: str,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Alert).filter(Alert.id == alert_id))
    alert = result.scalars().first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
        
    # Verify portfolio owner
    port_result = await db.execute(
        select(Portfolio).filter(Portfolio.id == alert.portfolio_id, Portfolio.user_id == current_user.id)
    )
    if not port_result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access Denied. You do not own the parent portfolio."
        )
        
    alert.resolved = True
    await db.commit()
    await db.refresh(alert)
    return alert
