from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import engine, get_db
from app.models import Alert, Device, InterfaceMetric, MonitoringLog
from app.schemas import DashboardSummary
from app.services.bandwidth import get_latest_interface_snapshot
from app.services.scheduler import is_scheduler_running

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(db: Session = Depends(get_db)) -> DashboardSummary:
    devices = db.query(Device).all()
    total = len(devices)
    online = sum(1 for d in devices if d.status == "online")
    offline = sum(1 for d in devices if d.status == "offline")
    degraded = sum(1 for d in devices if d.status == "degraded")

    latencies = [d.last_latency_ms for d in devices if d.last_latency_ms is not None]
    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else None
    losses = [d.last_packet_loss for d in devices if d.last_packet_loss is not None]
    avg_loss = round(sum(losses) / len(losses), 2) if losses else 0.0
    uptimes = [d.uptime_pct for d in devices]
    avg_uptime = round(sum(uptimes) / len(uptimes), 2) if uptimes else 100.0

    active_alerts = db.query(Alert).filter(Alert.status == "active").count()
    critical_alerts = db.query(Alert).filter(Alert.status == "active", Alert.severity == "critical").count()

    latest_nics = get_latest_interface_snapshot(db)
    total_up = round(sum(n.upload_kbps for n in latest_nics), 2)
    total_down = round(sum(n.download_kbps for n in latest_nics), 2)

    return DashboardSummary(
        total_devices=total,
        online_devices=online,
        offline_devices=offline,
        degraded_devices=degraded,
        active_alerts=active_alerts,
        critical_alerts=critical_alerts,
        avg_latency_ms=avg_latency,
        avg_packet_loss_pct=avg_loss,
        avg_uptime_pct=avg_uptime,
        total_upload_kbps=total_up,
        total_download_kbps=total_down,
        scheduler_running=is_scheduler_running(),
        database_dialect=engine.dialect.name,
    )


@router.get("/trends")
def get_performance_trends(
    hours: int = Query(default=6, ge=1, le=168),
    db: Session = Depends(get_db),
) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    logs = (
        db.query(MonitoringLog)
        .filter(MonitoringLog.checked_at >= cutoff)
        .order_by(MonitoringLog.checked_at.asc())
        .limit(400)
        .all()
    )
    device_names = {d.id: d.name for d in db.query(Device).all()}

    latency_series = [
        {
            "id": log.id,
            "device_id": log.device_id,
            "device_name": device_names.get(log.device_id, f"Device {log.device_id}"),
            "status": log.status,
            "latency_ms": log.latency_ms,
            "packet_loss_pct": log.packet_loss_pct,
            "checked_at": log.checked_at.isoformat(),
        }
        for log in logs
    ]

    nic_rows = (
        db.query(InterfaceMetric)
        .filter(InterfaceMetric.recorded_at >= cutoff)
        .order_by(InterfaceMetric.recorded_at.asc())
        .limit(600)
        .all()
    )
    buckets: dict[str, dict] = {}
    for row in nic_rows:
        ts_key = row.recorded_at.replace(microsecond=0).isoformat()
        bucket = buckets.setdefault(
            ts_key,
            {"recorded_at": ts_key, "upload_kbps": 0.0, "download_kbps": 0.0},
        )
        bucket["upload_kbps"] = round(bucket["upload_kbps"] + row.upload_kbps, 2)
        bucket["download_kbps"] = round(bucket["download_kbps"] + row.download_kbps, 2)

    return {
        "latency_logs": latency_series,
        "bandwidth_series": list(buckets.values())[-60:],
    }
