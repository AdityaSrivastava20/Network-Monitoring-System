from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import InterfaceMetric
from app.schemas import InterfaceMetricOut
from app.security import require_admin_access
from app.services.bandwidth import get_latest_interface_snapshot, sample_and_record_interfaces

router = APIRouter(prefix="/api/bandwidth", tags=["Bandwidth"])


@router.get("/interfaces", response_model=list[InterfaceMetricOut])
def get_interfaces(db: Session = Depends(get_db)) -> list[InterfaceMetric]:
    latest = get_latest_interface_snapshot(db)
    if not latest:
        latest = sample_and_record_interfaces(db)
    return latest


@router.post("/sample", response_model=list[InterfaceMetricOut], dependencies=[Depends(require_admin_access)])
def trigger_bandwidth_sample(db: Session = Depends(get_db)) -> list[InterfaceMetric]:
    return sample_and_record_interfaces(db)


@router.get("/history", response_model=list[InterfaceMetricOut])
def get_bandwidth_history(
    interface_name: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[InterfaceMetric]:
    query = db.query(InterfaceMetric)
    if interface_name:
        query = query.filter(InterfaceMetric.interface_name == interface_name)
    return (
        query.order_by(InterfaceMetric.recorded_at.desc(), InterfaceMetric.id.desc())
        .limit(limit)
        .all()
    )
