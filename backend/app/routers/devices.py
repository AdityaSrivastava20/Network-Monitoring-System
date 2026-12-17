from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, MonitoringLog
from app.schemas import DeviceCreate, DeviceOut, DeviceUpdate, MonitoringLogOut
from app.security import require_admin_access, validate_ip_address
from app.services.network_monitor import check_and_record_device, monitor_all_active_devices

router = APIRouter(prefix="/api/devices", tags=["Devices"])


@router.get("", response_model=list[DeviceOut])
def list_devices(db: Session = Depends(get_db)) -> list[Device]:
    return db.query(Device).order_by(Device.id.asc()).all()


@router.post("", response_model=DeviceOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin_access)])
def create_device(payload: DeviceCreate, db: Session = Depends(get_db)) -> Device:
    validated_ip = validate_ip_address(payload.ip_address)
    existing = db.query(Device).filter(Device.ip_address == validated_ip).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Device with IP address '{validated_ip}' already exists.",
        )

    device = Device(
        name=payload.name.strip(),
        ip_address=validated_ip,
        hostname=payload.hostname.strip() if payload.hostname else None,
        device_type=payload.device_type.strip(),
        location=payload.location.strip() if payload.location else None,
        description=payload.description,
        is_active=payload.is_active,
        status="unknown",
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


@router.get("/{device_id}", response_model=DeviceOut)
def get_device(device_id: int, db: Session = Depends(get_db)) -> Device:
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    return device


@router.patch("/{device_id}", response_model=DeviceOut, dependencies=[Depends(require_admin_access)])
def update_device(device_id: int, payload: DeviceUpdate, db: Session = Depends(get_db)) -> Device:
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(device, field, value)

    db.commit()
    db.refresh(device)
    return device


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin_access)])
def delete_device(device_id: int, db: Session = Depends(get_db)) -> None:
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    db.delete(device)
    db.commit()


@router.post("/probe-all", response_model=list[MonitoringLogOut], dependencies=[Depends(require_admin_access)])
def probe_all_devices(db: Session = Depends(get_db)) -> list[MonitoringLog]:
    return monitor_all_active_devices(db)


@router.post("/{device_id}/probe", response_model=MonitoringLogOut, dependencies=[Depends(require_admin_access)])
def probe_single_device(device_id: int, db: Session = Depends(get_db)) -> MonitoringLog:
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    return check_and_record_device(db, device)


@router.get("/{device_id}/logs", response_model=list[MonitoringLogOut])
def get_device_logs(
    device_id: int,
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[MonitoringLog]:
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found.")
    return (
        db.query(MonitoringLog)
        .filter(MonitoringLog.device_id == device_id)
        .order_by(MonitoringLog.checked_at.desc())
        .limit(limit)
        .all()
    )
