import csv
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Alert, Device, InterfaceMetric, MonitoringLog, Report


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def render_performance_chart_png(db: Session, hours: int = 24) -> bytes:
    """Render a 2-panel Matplotlib PNG chart of device latency/loss and interface bandwidth."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    logs = (
        db.query(MonitoringLog)
        .filter(MonitoringLog.checked_at >= cutoff)
        .order_by(MonitoringLog.checked_at.asc())
        .all()
    )
    devices = {d.id: d.name for d in db.query(Device).all()}
    interfaces = (
        db.query(InterfaceMetric)
        .filter(InterfaceMetric.recorded_at >= cutoff)
        .order_by(InterfaceMetric.recorded_at.asc())
        .all()
    )

    plt.style.use("dark_background")
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.2), dpi=130)
    fig.patch.set_facecolor("#0f172a")
    for ax in (ax1, ax2):
        ax.set_facecolor("#1e293b")
        ax.grid(True, linestyle="--", alpha=0.25, color="#94a3b8")

    # Panel 1: Latency per device
    by_device: dict[int, tuple[list[datetime], list[float]]] = {}
    for log in logs:
        if log.latency_ms is not None:
            ts, vals = by_device.setdefault(log.device_id, ([], []))
            ts.append(_ensure_aware(log.checked_at))
            vals.append(log.latency_ms)

    if by_device:
        for dev_id, (ts, vals) in list(by_device.items())[:6]:
            ax1.plot(ts, vals, marker="o", markersize=3, linewidth=1.8, label=devices.get(dev_id, f"Device {dev_id}"))
        ax1.legend(loc="upper left", fontsize=8, framealpha=0.5)
    else:
        ax1.text(0.5, 0.5, "No latency samples recorded in selected window", ha="center", va="center", color="#94a3b8")

    ax1.set_title("Device ICMP Latency (ms)", color="#f8fafc", fontsize=11, pad=8)
    ax1.set_ylabel("Latency (ms)", color="#cbd5e1", fontsize=9)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

    # Panel 2: Aggregate Upload / Download Kbps
    by_ts: dict[datetime, tuple[float, float]] = {}
    for item in interfaces:
        t_bucket = _ensure_aware(item.recorded_at).replace(microsecond=0)
        up, down = by_ts.get(t_bucket, (0.0, 0.0))
        by_ts[t_bucket] = (up + item.upload_kbps, down + item.download_kbps)

    if by_ts:
        sorted_ts = sorted(by_ts.keys())
        ups = [by_ts[t][0] for t in sorted_ts]
        downs = [by_ts[t][1] for t in sorted_ts]
        ax2.plot(sorted_ts, downs, color="#38bdf8", linewidth=1.8, label="Download (Kbps)")
        ax2.plot(sorted_ts, ups, color="#34d399", linewidth=1.8, label="Upload (Kbps)")
        ax2.fill_between(sorted_ts, downs, color="#38bdf8", alpha=0.12)
        ax2.fill_between(sorted_ts, ups, color="#34d399", alpha=0.12)
        ax2.legend(loc="upper left", fontsize=8, framealpha=0.5)
    else:
        ax2.text(0.5, 0.5, "No bandwidth samples recorded in selected window", ha="center", va="center", color="#94a3b8")

    ax2.set_title("Network Interface Throughput (Kbps)", color="#f8fafc", fontsize=11, pad=8)
    ax2.set_ylabel("Throughput (Kbps)", color="#cbd5e1", fontsize=9)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

    fig.tight_layout(pad=1.6)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def generate_report(
    db: Session,
    report_type: str,
    title: str | None = None,
    time_range_hours: int = 24,
) -> Report:
    """Generate a CSV or PDF report, persist it on disk, and record metadata in reports table."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=time_range_hours)

    devices = db.query(Device).order_by(Device.id.asc()).all()
    logs = (
        db.query(MonitoringLog)
        .filter(MonitoringLog.checked_at >= cutoff)
        .order_by(MonitoringLog.checked_at.desc())
        .all()
    )
    alerts = (
        db.query(Alert)
        .filter(Alert.created_at >= cutoff)
        .order_by(Alert.created_at.desc())
        .all()
    )
    interfaces = (
        db.query(InterfaceMetric)
        .filter(InterfaceMetric.recorded_at >= cutoff)
        .order_by(InterfaceMetric.recorded_at.desc())
        .all()
    )

    stamp = now.strftime("%Y%m%d_%H%M%S")
    report_title = title or f"Network Health Report ({time_range_hours}h)"
    file_name = f"network_report_{stamp}.{report_type}"
    file_path: Path = settings.reports_dir / file_name

    if report_type == "csv":
        _write_csv_report(file_path, devices, logs, alerts)
    else:
        _write_pdf_report(file_path, report_title, time_range_hours, devices, logs, alerts, interfaces)

    report = Report(
        title=report_title,
        report_type=report_type,
        file_name=file_name,
        file_path=str(file_path),
        device_count=len(devices),
        alert_count=len(alerts),
        log_count=len(logs),
        time_range_hours=time_range_hours,
        created_at=now,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def _write_csv_report(
    file_path: Path,
    devices: list[Device],
    logs: list[MonitoringLog],
    alerts: list[Alert],
) -> None:
    device_map = {d.id: d for d in devices}
    with file_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["SECTION", "DEVICE INVENTORY"])
        writer.writerow(["ID", "Name", "IP Address", "Type", "Status", "Latency (ms)", "Packet Loss (%)", "Uptime (%)"])
        for d in devices:
            writer.writerow([
                d.id,
                d.name,
                d.ip_address,
                d.device_type,
                d.status,
                d.last_latency_ms if d.last_latency_ms is not None else "",
                d.last_packet_loss if d.last_packet_loss is not None else 0.0,
                d.uptime_pct,
            ])

        writer.writerow([])
        writer.writerow(["SECTION", "MONITORING LOGS"])
        writer.writerow(["Log ID", "Device", "IP", "Status", "Latency (ms)", "Jitter (ms)", "Packet Loss (%)", "Method", "Checked At"])
        for log in logs[:500]:
            dev = device_map.get(log.device_id)
            writer.writerow([
                log.id,
                dev.name if dev else log.device_id,
                dev.ip_address if dev else "",
                log.status,
                log.latency_ms if log.latency_ms is not None else "",
                log.jitter_ms if log.jitter_ms is not None else "",
                log.packet_loss_pct,
                log.check_method,
                log.checked_at.isoformat() if log.checked_at else "",
            ])

        writer.writerow([])
        writer.writerow(["SECTION", "ALERTS"])
        writer.writerow(["Alert ID", "Type", "Severity", "Status", "Title", "Message", "Created At"])
        for a in alerts[:200]:
            writer.writerow([
                a.id,
                a.alert_type,
                a.severity,
                a.status,
                a.title,
                a.message,
                a.created_at.isoformat() if a.created_at else "",
            ])


def _write_pdf_report(
    file_path: Path,
    title: str,
    hours: int,
    devices: list[Device],
    logs: list[MonitoringLog],
    alerts: list[Alert],
    interfaces: list[InterfaceMetric],
) -> None:
    plt.style.use("default")
    with PdfPages(str(file_path)) as pdf:
        # Page 1: Executive Summary & Device Table
        fig = plt.figure(figsize=(8.5, 11))
        fig.patch.set_facecolor("white")
        ax = fig.add_axes([0.06, 0.06, 0.88, 0.88])
        ax.axis("off")

        online = sum(1 for d in devices if d.status == "online")
        offline = sum(1 for d in devices if d.status == "offline")
        degraded = sum(1 for d in devices if d.status == "degraded")
        active_alerts = sum(1 for a in alerts if a.status == "active")

        lines = [
            f"{title}",
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}  |  Window: Last {hours} hours",
            "-" * 92,
            f"Total Devices: {len(devices)}    Online: {online}    Degraded: {degraded}    Offline: {offline}",
            f"Monitoring Logs: {len(logs)}    Alerts in Window: {len(alerts)}    Active Alerts: {active_alerts}",
            "",
            "DEVICE INVENTORY SUMMARY",
            f"{'Name':<22} {'IP Address':<16} {'Status':<10} {'Latency(ms)':<12} {'Loss(%)':<9} {'Uptime(%)':<9}",
            "-" * 92,
        ]
        for d in devices[:20]:
            lat = f"{d.last_latency_ms:.1f}" if d.last_latency_ms is not None else "N/A"
            loss = f"{(d.last_packet_loss or 0.0):.1f}"
            lines.append(f"{d.name[:21]:<22} {d.ip_address[:15]:<16} {d.status:<10} {lat:<12} {loss:<9} {d.uptime_pct:<9.1f}")

        lines.extend(["", "RECENT ALERTS", "-" * 92])
        if alerts:
            for a in alerts[:12]:
                lines.append(f"[{a.severity.upper():<8}] ({a.status}) {a.title[:65]}")
        else:
            lines.append("No alerts recorded in the selected window.")

        ax.text(
            0.0,
            0.98,
            "\n".join(lines),
            va="top",
            ha="left",
            family="monospace",
            fontsize=8.5,
            color="#0f172a",
        )
        pdf.savefig(fig)
        plt.close(fig)

        # Page 2: Performance Charts
        fig2, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.5, 10.5))
        device_map = {d.id: d.name for d in devices}
        by_device: dict[int, tuple[list[datetime], list[float]]] = {}
        for log in sorted(logs, key=lambda l: l.checked_at):
            if log.latency_ms is not None:
                ts, vals = by_device.setdefault(log.device_id, ([], []))
                ts.append(_ensure_aware(log.checked_at))
                vals.append(log.latency_ms)

        if by_device:
            for dev_id, (ts, vals) in list(by_device.items())[:6]:
                ax1.plot(ts, vals, marker="o", markersize=2.5, label=device_map.get(dev_id, f"Device {dev_id}"))
            ax1.legend(loc="upper left", fontsize=8)
        else:
            ax1.text(0.5, 0.5, "No latency samples available", ha="center", va="center")
        ax1.set_title("ICMP Latency History (ms)")
        ax1.set_ylabel("Latency (ms)")
        ax1.grid(True, linestyle="--", alpha=0.4)

        by_ts: dict[datetime, tuple[float, float]] = {}
        for item in sorted(interfaces, key=lambda x: x.recorded_at):
            t_bucket = _ensure_aware(item.recorded_at).replace(microsecond=0)
            up, down = by_ts.get(t_bucket, (0.0, 0.0))
            by_ts[t_bucket] = (up + item.upload_kbps, down + item.download_kbps)

        if by_ts:
            sorted_ts = sorted(by_ts.keys())
            ax2.plot(sorted_ts, [by_ts[t][1] for t in sorted_ts], label="Download (Kbps)", color="#0284c7")
            ax2.plot(sorted_ts, [by_ts[t][0] for t in sorted_ts], label="Upload (Kbps)", color="#059669")
            ax2.legend(loc="upper left", fontsize=8)
        else:
            ax2.text(0.5, 0.5, "No interface bandwidth samples available", ha="center", va="center")
        ax2.set_title("Network Interface Bandwidth (Kbps)")
        ax2.set_ylabel("Throughput (Kbps)")
        ax2.grid(True, linestyle="--", alpha=0.4)

        fig2.tight_layout(pad=2.0)
        pdf.savefig(fig2)
        plt.close(fig2)
