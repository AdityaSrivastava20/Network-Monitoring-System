from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Alert, Device, MonitoringLog


def _get_open_alert(db: Session, device_id: Optional[int], alert_type: str) -> Optional[Alert]:
    query = db.query(Alert).filter(
        Alert.alert_type == alert_type,
        Alert.status.in_(["active", "acknowledged"]),
    )
    if device_id is not None:
        query = query.filter(Alert.device_id == device_id)
    return query.order_by(Alert.created_at.desc()).first()


def _resolve_open_alerts(db: Session, device_id: int, alert_types: list[str], now: datetime) -> int:
    open_alerts = (
        db.query(Alert)
        .filter(
            Alert.device_id == device_id,
            Alert.alert_type.in_(alert_types),
            Alert.status.in_(["active", "acknowledged"]),
        )
        .all()
    )
    for alert in open_alerts:
        alert.status = "resolved"
        alert.resolved_at = now
    return len(open_alerts)


def evaluate_monitoring_alerts(
    db: Session,
    device: Device,
    log: MonitoringLog,
    previous_status: str,
) -> list[Alert]:
    """Evaluate offline, high latency, packet loss, and recovery alerts after a probe."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    created: list[Alert] = []

    if log.status == "offline":
        if not _get_open_alert(db, device.id, "device_offline"):
            alert = Alert(
                device_id=device.id,
                alert_type="device_offline",
                severity="critical",
                title=f"Device Offline: {device.name}",
                message=(
                    f"{device.name} ({device.ip_address}) failed ICMP reachability checks "
                    f"with 100% packet loss."
                ),
                metric_value=100.0,
                threshold_value=0.0,
                status="active",
                created_at=now,
            )
            db.add(alert)
            created.append(alert)
        return created

    # Device responded: resolve any offline alert and emit recovery notification if previously offline
    resolved_offline = _resolve_open_alerts(db, device.id, ["device_offline"], now)
    if previous_status == "offline" or resolved_offline > 0:
        recovery = Alert(
            device_id=device.id,
            alert_type="network_recovery",
            severity="info",
            title=f"Network Recovery: {device.name}",
            message=(
                f"{device.name} ({device.ip_address}) is back online "
                f"(latency {log.latency_ms or 0:.1f} ms, packet loss {log.packet_loss_pct:.1f}%)."
            ),
            metric_value=log.latency_ms,
            threshold_value=None,
            status="resolved",
            resolved_at=now,
            created_at=now,
        )
        db.add(recovery)
        created.append(recovery)

    # High latency evaluation
    if log.latency_ms is not None and log.latency_ms >= settings.high_latency_threshold_ms:
        if not _get_open_alert(db, device.id, "high_latency"):
            alert = Alert(
                device_id=device.id,
                alert_type="high_latency",
                severity="warning",
                title=f"High Latency: {device.name}",
                message=(
                    f"{device.name} ({device.ip_address}) latency reached {log.latency_ms:.1f} ms "
                    f"(threshold {settings.high_latency_threshold_ms:.1f} ms)."
                ),
                metric_value=log.latency_ms,
                threshold_value=settings.high_latency_threshold_ms,
                status="active",
                created_at=now,
            )
            db.add(alert)
            created.append(alert)
    else:
        _resolve_open_alerts(db, device.id, ["high_latency"], now)

    # Packet loss evaluation
    if log.packet_loss_pct >= settings.packet_loss_threshold_pct:
        if not _get_open_alert(db, device.id, "packet_loss"):
            alert = Alert(
                device_id=device.id,
                alert_type="packet_loss",
                severity="critical" if log.packet_loss_pct >= 50.0 else "warning",
                title=f"Packet Loss Detected: {device.name}",
                message=(
                    f"{device.name} ({device.ip_address}) experienced {log.packet_loss_pct:.1f}% packet loss "
                    f"(threshold {settings.packet_loss_threshold_pct:.1f}%)."
                ),
                metric_value=log.packet_loss_pct,
                threshold_value=settings.packet_loss_threshold_pct,
                status="active",
                created_at=now,
            )
            db.add(alert)
            created.append(alert)
    else:
        _resolve_open_alerts(db, device.id, ["packet_loss"], now)

    return created


def create_dns_failure_alert(
    db: Session,
    device: Optional[Device],
    dns_domain: str,
    reason: str,
) -> Alert:
    """Create a DNS failure alert when DNS resolution fails during diagnostics."""
    now = datetime.now(timezone.utc)
    device_label = f"{device.name} ({device.ip_address})" if device else "Local DNS Resolver"
    alert = Alert(
        device_id=device.id if device else None,
        alert_type="dns_failure",
        severity="critical",
        title=f"DNS Failure: {dns_domain}",
        message=f"DNS lookup for '{dns_domain}' via {device_label} failed: {reason}",
        metric_value=None,
        threshold_value=None,
        status="active",
        created_at=now,
    )
    db.add(alert)
    return alert
