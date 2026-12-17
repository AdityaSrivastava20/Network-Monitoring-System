from dataclasses import dataclass
from datetime import datetime, timezone
import platform
import re
import statistics
import subprocess
import time
from typing import Optional

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Device, MonitoringLog


@dataclass
class PingResult:
    reachable: bool
    status: str
    latency_ms: Optional[float]
    jitter_ms: Optional[float]
    packet_loss_pct: float
    packets_sent: int
    packets_received: int
    check_method: str
    error_message: Optional[str] = None


def _ping_with_scapy(target: str, count: int, timeout: float) -> Optional[PingResult]:
    """Attempt ICMP echo requests via Scapy. Returns None if raw sockets are unavailable."""
    try:
        from scapy.all import ICMP, IP, sr1  # type: ignore
    except Exception:
        return None

    rtts: list[float] = []
    try:
        for _ in range(count):
            pkt = IP(dst=target) / ICMP()
            start = time.perf_counter()
            reply = sr1(pkt, timeout=timeout, verbose=0)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            if reply is not None:
                rtts.append(round(elapsed_ms, 2))
    except PermissionError:
        return None
    except OSError:
        return None
    except Exception:
        return None

    received = len(rtts)
    loss_pct = round(((count - received) / count) * 100.0, 2) if count else 100.0
    avg_latency = round(sum(rtts) / received, 2) if received else None
    jitter = round(statistics.pstdev(rtts), 2) if received > 1 else (0.0 if received == 1 else None)

    settings = get_settings()
    if received == 0:
        status = "offline"
    elif (
        (avg_latency is not None and avg_latency >= settings.high_latency_threshold_ms)
        or loss_pct >= settings.packet_loss_threshold_pct
    ):
        status = "degraded"
    else:
        status = "online"

    return PingResult(
        reachable=received > 0,
        status=status,
        latency_ms=avg_latency,
        jitter_ms=jitter,
        packet_loss_pct=loss_pct,
        packets_sent=count,
        packets_received=received,
        check_method="scapy_icmp",
        error_message=None if received > 0 else "No ICMP echo reply received",
    )


def _ping_with_system(target: str, count: int, timeout: float) -> PingResult:
    """Cross-platform OS ping fallback when raw Scapy sockets lack permissions."""
    is_windows = platform.system().lower().startswith("win")
    timeout_ms = max(250, int(timeout * 1000))
    timeout_sec = max(1, int(round(timeout)))

    if is_windows:
        cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), target]
    else:
        cmd = ["ping", "-c", str(count), "-W", str(timeout_sec), target]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=max(5, int(count * timeout + 4)),
            check=False,
        )
        output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    except Exception as exc:
        return PingResult(
            reachable=False,
            status="offline",
            latency_ms=None,
            jitter_ms=None,
            packet_loss_pct=100.0,
            packets_sent=count,
            packets_received=0,
            check_method="system_icmp",
            error_message=str(exc),
        )

    # Extract per-packet RTTs (handles "time=12ms", "time<1ms", "time=12.4 ms")
    rtts: list[float] = []
    for match in re.finditer(r"time\s*([<=])\s*([\d.]+)\s*ms", output, flags=re.IGNORECASE):
        op, val = match.group(1), float(match.group(2))
        rtts.append(0.5 if op == "<" and val <= 1.0 else val)

    # Fallback packet loss parsing
    loss_match = re.search(r"(\d+(?:\.\d+)?)%\s*(?:packet\s*)?loss", output, flags=re.IGNORECASE)
    if rtts:
        received = min(len(rtts), count)
        loss_pct = round(((count - received) / count) * 100.0, 2)
    elif loss_match:
        loss_pct = float(loss_match.group(1))
        received = max(0, round(count * (100.0 - loss_pct) / 100.0))
    else:
        received = count if proc.returncode == 0 else 0
        loss_pct = 0.0 if proc.returncode == 0 else 100.0

    # Average RTT fallback from summary line
    avg_latency: Optional[float] = None
    if rtts:
        avg_latency = round(sum(rtts) / len(rtts), 2)
    else:
        avg_match = re.search(r"Average\s*=\s*([\d.]+)\s*ms", output, flags=re.IGNORECASE)
        if avg_match:
            avg_latency = round(float(avg_match.group(1)), 2)

    jitter = round(statistics.pstdev(rtts), 2) if len(rtts) > 1 else (0.0 if len(rtts) == 1 else None)

    settings = get_settings()
    if received == 0:
        status = "offline"
    elif (
        (avg_latency is not None and avg_latency >= settings.high_latency_threshold_ms)
        or loss_pct >= settings.packet_loss_threshold_pct
    ):
        status = "degraded"
    else:
        status = "online"

    return PingResult(
        reachable=received > 0,
        status=status,
        latency_ms=avg_latency,
        jitter_ms=jitter,
        packet_loss_pct=loss_pct,
        packets_sent=count,
        packets_received=received,
        check_method="system_icmp",
        error_message=None if received > 0 else "Host unreachable or timed out",
    )


def probe_host(target: str, count: Optional[int] = None, timeout: Optional[float] = None) -> PingResult:
    """Measure ICMP reachability, latency, jitter, and packet loss for a target host."""
    settings = get_settings()
    pkt_count = count or settings.ping_packet_count
    pkt_timeout = timeout or settings.ping_timeout_seconds

    scapy_res = _ping_with_scapy(target, pkt_count, pkt_timeout)
    if scapy_res is not None:
        return scapy_res
    return _ping_with_system(target, pkt_count, pkt_timeout)


def check_and_record_device(db: Session, device: Device) -> MonitoringLog:
    """Probe a registered device, persist a MonitoringLog, update device health, and trigger alerts."""
    from app.services.alert_engine import evaluate_monitoring_alerts

    previous_status = device.status
    result = probe_host(device.ip_address)
    now = datetime.now(timezone.utc)

    log = MonitoringLog(
        device_id=device.id,
        status=result.status,
        latency_ms=result.latency_ms,
        jitter_ms=result.jitter_ms,
        packet_loss_pct=result.packet_loss_pct,
        packets_sent=result.packets_sent,
        packets_received=result.packets_received,
        check_method=result.check_method,
        error_message=result.error_message,
        checked_at=now,
    )
    db.add(log)

    device.status = result.status
    device.last_latency_ms = result.latency_ms
    device.last_packet_loss = result.packet_loss_pct
    device.uptime_checks_total += 1
    if result.reachable:
        device.uptime_checks_passed += 1
        device.last_seen_at = now
    device.updated_at = now

    db.flush()
    evaluate_monitoring_alerts(db, device, log, previous_status)
    db.commit()
    db.refresh(log)
    db.refresh(device)
    return log


def monitor_all_active_devices(db: Session) -> list[MonitoringLog]:
    """Run connectivity checks against all active devices in inventory."""
    devices = db.query(Device).filter(Device.is_active.is_(True)).all()
    logs: list[MonitoringLog] = []
    for device in devices:
        logs.append(check_and_record_device(db, device))
    return logs
