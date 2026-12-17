from datetime import datetime, timezone
import socket
import time
from typing import Optional

import psutil
from sqlalchemy.orm import Session

from app.models import InterfaceMetric

# In-memory previous snapshot per NIC so we can compute upload/download Kbps deltas
_PREV_COUNTERS: dict[str, tuple[float, int, int]] = {}


def _extract_ipv4(addrs: list) -> Optional[str]:
    for addr in addrs:
        if addr.family == socket.AF_INET:
            return addr.address
    return None


def sample_and_record_interfaces(db: Session) -> list[InterfaceMetric]:
    """Capture network interface counters via psutil, compute throughput Kbps, and persist snapshots."""
    now_monotonic = time.monotonic()
    now_utc = datetime.now(timezone.utc)

    counters = psutil.net_io_counters(pernic=True)
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()

    records: list[InterfaceMetric] = []
    for nic_name, io in counters.items():
        nic_stat = stats.get(nic_name)
        is_up = bool(nic_stat.isup) if nic_stat else True
        speed_mbps = int(nic_stat.speed) if nic_stat and nic_stat.speed > 0 else 0
        ip_addr = _extract_ipv4(addrs.get(nic_name, []))

        upload_kbps = 0.0
        download_kbps = 0.0
        prev = _PREV_COUNTERS.get(nic_name)
        if prev is not None:
            prev_t, prev_sent, prev_recv = prev
            dt = max(now_monotonic - prev_t, 0.1)
            delta_sent = max(0, io.bytes_sent - prev_sent)
            delta_recv = max(0, io.bytes_recv - prev_recv)
            upload_kbps = round((delta_sent * 8.0) / (dt * 1000.0), 2)
            download_kbps = round((delta_recv * 8.0) / (dt * 1000.0), 2)

        _PREV_COUNTERS[nic_name] = (now_monotonic, io.bytes_sent, io.bytes_recv)

        utilization_pct = 0.0
        if speed_mbps > 0:
            total_mbps = (upload_kbps + download_kbps) / 1000.0
            utilization_pct = round(min(100.0, (total_mbps / speed_mbps) * 100.0), 3)

        metric = InterfaceMetric(
            interface_name=nic_name,
            ip_address=ip_addr,
            is_up=is_up,
            speed_mbps=speed_mbps,
            bytes_sent=io.bytes_sent,
            bytes_recv=io.bytes_recv,
            packets_sent=io.packets_sent,
            packets_recv=io.packets_recv,
            errin=io.errin,
            errout=io.errout,
            upload_kbps=upload_kbps,
            download_kbps=download_kbps,
            utilization_pct=utilization_pct,
            recorded_at=now_utc,
        )
        db.add(metric)
        records.append(metric)

    db.commit()
    for rec in records:
        db.refresh(rec)
    return records


def get_latest_interface_snapshot(db: Session) -> list[InterfaceMetric]:
    """Return the most recent InterfaceMetric row per network interface."""
    rows = (
        db.query(InterfaceMetric)
        .order_by(InterfaceMetric.recorded_at.desc(), InterfaceMetric.id.desc())
        .limit(200)
        .all()
    )
    seen: set[str] = set()
    latest: list[InterfaceMetric] = []
    for row in rows:
        if row.interface_name not in seen:
            seen.add(row.interface_name)
            latest.append(row)
    return latest
