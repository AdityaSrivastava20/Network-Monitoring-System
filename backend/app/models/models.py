from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    BigInteger,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    ip_address = Column(String(64), nullable=False, unique=True, index=True)
    hostname = Column(String(255), nullable=True)
    device_type = Column(String(64), nullable=False, default="server")
    location = Column(String(120), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    status = Column(String(32), nullable=False, default="unknown")
    last_seen_at = Column(DateTime(timezone=True), nullable=True)
    last_latency_ms = Column(Float, nullable=True)
    last_packet_loss = Column(Float, nullable=True, default=0.0)
    uptime_checks_total = Column(Integer, nullable=False, default=0)
    uptime_checks_passed = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    monitoring_logs = relationship("MonitoringLog", back_populates="device", cascade="all, delete-orphan")
    diagnostics = relationship("Diagnostic", back_populates="device")
    alerts = relationship("Alert", back_populates="device")

    @property
    def uptime_pct(self) -> float:
        if not self.uptime_checks_total:
            return 100.0 if self.status == "online" else 0.0
        return round((self.uptime_checks_passed / self.uptime_checks_total) * 100.0, 2)


class MonitoringLog(Base):
    __tablename__ = "monitoring_logs"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(32), nullable=False)
    latency_ms = Column(Float, nullable=True)
    jitter_ms = Column(Float, nullable=True)
    packet_loss_pct = Column(Float, nullable=False, default=0.0)
    packets_sent = Column(Integer, nullable=False, default=4)
    packets_received = Column(Integer, nullable=False, default=0)
    check_method = Column(String(32), nullable=False, default="icmp")
    error_message = Column(Text, nullable=True)
    checked_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    device = relationship("Device", back_populates="monitoring_logs")


class Diagnostic(Base):
    __tablename__ = "diagnostics"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True)
    target_host = Column(String(255), nullable=False)
    dns_domain = Column(String(255), nullable=True)
    dns_resolved_ips = Column(JSON, nullable=False, default=list)
    dns_latency_ms = Column(Float, nullable=True)
    dns_status = Column(String(32), nullable=False, default="not_run")
    tcp_ports_checked = Column(JSON, nullable=False, default=list)
    open_ports = Column(JSON, nullable=False, default=list)
    closed_ports = Column(JSON, nullable=False, default=list)
    ping_reachable = Column(Boolean, nullable=False, default=False)
    latency_ms = Column(Float, nullable=True)
    packet_loss_pct = Column(Float, nullable=False, default=0.0)
    failure_category = Column(String(64), nullable=False, default="healthy")
    severity = Column(String(32), nullable=False, default="info")
    recommendations = Column(JSON, nullable=False, default=list)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    device = relationship("Device", back_populates="diagnostics")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True)
    alert_type = Column(String(64), nullable=False, index=True)
    severity = Column(String(32), nullable=False, default="warning")
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    metric_value = Column(Float, nullable=True)
    threshold_value = Column(Float, nullable=True)
    status = Column(String(32), nullable=False, default="active", index=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    device = relationship("Device", back_populates="alerts")


class InterfaceMetric(Base):
    __tablename__ = "interfaces"

    id = Column(Integer, primary_key=True, index=True)
    interface_name = Column(String(120), nullable=False, index=True)
    ip_address = Column(String(64), nullable=True)
    is_up = Column(Boolean, nullable=False, default=True)
    speed_mbps = Column(Integer, nullable=False, default=0)
    bytes_sent = Column(BigInteger, nullable=False, default=0)
    bytes_recv = Column(BigInteger, nullable=False, default=0)
    packets_sent = Column(BigInteger, nullable=False, default=0)
    packets_recv = Column(BigInteger, nullable=False, default=0)
    errin = Column(BigInteger, nullable=False, default=0)
    errout = Column(BigInteger, nullable=False, default=0)
    upload_kbps = Column(Float, nullable=False, default=0.0)
    download_kbps = Column(Float, nullable=False, default=0.0)
    utilization_pct = Column(Float, nullable=False, default=0.0)
    recorded_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    report_type = Column(String(16), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    device_count = Column(Integer, nullable=False, default=0)
    alert_count = Column(Integer, nullable=False, default=0)
    log_count = Column(Integer, nullable=False, default=0)
    time_range_hours = Column(Integer, nullable=False, default=24)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
