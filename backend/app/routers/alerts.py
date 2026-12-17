from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Alert, Device
from app.schemas import AlertOut
from app.security import require_admin_access

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])


def _serialize_alerts(db: Session, alerts: list[Alert]) -> list[AlertOut]:
    devices = {d.id: d for d in db.query(Device).all()}
    result: list[AlertOut] = []
    for a in alerts:
        dev = devices.get(a.device_id) if a.device_id else None
        result.append(
            AlertOut(
                id=a.id,
                device_id=a.device_id,
                device_name=dev.name if dev else None,
                device_ip=dev.ip_address if dev else None,
                alert_type=a.alert_type,
                severity=a.severity,
                title=a.title,
                message=a.message,
                metric_value=a.metric_value,
                threshold_value=a.threshold_value,
                status=a.status,
                acknowledged_at=a.acknowledged_at,
                resolved_at=a.resolved_at,
                created_at=a.created_at,
            )
        )
    return result


@router.get("", response_model=list[AlertOut])
def list_alerts(
    status_filter: str | None = Query(default=None, alias="status"),
    severity: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[AlertOut]:
    query = db.query(Alert)
    if status_filter:
        query = query.filter(Alert.status == status_filter)
    if severity:
        query = query.filter(Alert.severity == severity)
    rows = query.order_by(Alert.created_at.desc(), Alert.id.desc()).limit(limit).all()
    return _serialize_alerts(db, rows)


@router.post("/{alert_id}/acknowledge", response_model=AlertOut, dependencies=[Depends(require_admin_access)])
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)) -> AlertOut:
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    if alert.status == "active":
        alert.status = "acknowledged"
        alert.acknowledged_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(alert)
    return _serialize_alerts(db, [alert])[0]


@router.post("/{alert_id}/resolve", response_model=AlertOut, dependencies=[Depends(require_admin_access)])
def resolve_alert(alert_id: int, db: Session = Depends(get_db)) -> AlertOut:
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")
    if alert.status != "resolved":
        alert.status = "resolved"
        alert.resolved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(alert)
    return _serialize_alerts(db, [alert])[0]
