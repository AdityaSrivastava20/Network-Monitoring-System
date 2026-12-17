from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Diagnostic
from app.schemas import DiagnosticOut, DiagnosticRequest
from app.security import require_admin_access, validate_ports, validate_target_host
from app.services.diagnostics import run_diagnostic_suite

router = APIRouter(prefix="/api/diagnostics", tags=["Diagnostics"])


@router.get("", response_model=list[DiagnosticOut])
def list_diagnostics(
    limit: int = Query(default=30, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[Diagnostic]:
    return (
        db.query(Diagnostic)
        .order_by(Diagnostic.created_at.desc(), Diagnostic.id.desc())
        .limit(limit)
        .all()
    )


@router.post("/run", response_model=DiagnosticOut, dependencies=[Depends(require_admin_access)])
def execute_diagnostics(payload: DiagnosticRequest, db: Session = Depends(get_db)) -> Diagnostic:
    target = validate_target_host(payload.target_host)
    ports = validate_ports(payload.ports)
    dns_domain = validate_target_host(payload.dns_domain) if payload.dns_domain else None

    return run_diagnostic_suite(
        db=db,
        target_host=target,
        ports=ports,
        dns_domain=dns_domain,
        device_id=payload.device_id,
        timeout_seconds=payload.timeout_seconds,
    )
