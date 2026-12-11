from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.security import require_roles
from app.services.alert_service import alert_service

router = APIRouter(tags=["alerts"])


class AlertCreate(BaseModel):
    patient_id: str
    severity: str
    reason: str
    source: Optional[str] = "manual"
    recommendation: Optional[str] = None
    patient_name: Optional[str] = None


@router.get("/alerts/active", dependencies=[Depends(require_roles("doctor", "admin"))])
def get_active_alerts():
    """Return active alerts enriched with patient reports."""
    return {"alerts": alert_service.list_active_alerts()}


@router.post("/alerts/{alert_id}/ack", dependencies=[Depends(require_roles("doctor", "admin"))])
def acknowledge_alert(alert_id: str):
    """Mark an alert as acknowledged."""
    updated = alert_service.acknowledge_alert(alert_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"alert": updated}


@router.get("/alerts", dependencies=[Depends(require_roles("doctor", "admin"))])
def get_alerts():
    """List active alerts."""
    return alert_service.list_active_alerts()


@router.post("/alerts", dependencies=[Depends(require_roles("doctor", "admin"))])
def create_alert(alert: AlertCreate):
    """Create a new alert in Redis/AlertService."""
    payload = {
        "source": alert.source or "manual",
        "recommendation": alert.recommendation or alert.reason,
    }
    if alert.patient_name:
        payload["patient_name"] = alert.patient_name

    return alert_service.create_alert(
        user_id=alert.patient_id,
        severity=alert.severity,
        reason=alert.reason,
        payload=payload,
    )
