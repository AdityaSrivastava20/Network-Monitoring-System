from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class DeviceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    ip_address: str = Field(..., min_length=1, max_length=64)
    hostname: Optional[str] = Field(default=None, max_length=255)
    device_type: str = Field(default="server", max_length=64)
    location: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    is_active: bool = True


class DeviceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    hostname: Optional[str] = Field(default=None, max_length=255)
    device_type: Optional[str] = Field(default=None, max_length=64)
    location: Optional[str] = Field(default=None, max_length=120)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class DeviceOut(BaseModel):
    id: int
    name: str
    ip_address: str
    hostname: Optional[str]
    device_type: str
    location: Optional[str]
    description: Optional[str]
    is_active: bool
    status: str
    last_seen_at: Optional[datetime]
    last_latency_ms: Optional[float]
    last_packet_loss: Optional[float]
    uptime_checks_total: int
    uptime_checks_passed: int
    uptime_pct: float
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MonitoringLogOut(BaseModel):
    id: int
    device_id: int
    status: str
    latency_ms: Optional[float]
    jitter_ms: Optional[float]
    packet_loss_pct: float
    packets_sent: int
    packets_received: int
    check_method: str
    error_message: Optional[str]
    checked_at: datetime

    model_config = {"from_attributes": True}


class DiagnosticRequest(BaseModel):
    device_id: Optional[int] = None
    target_host: str = Field(..., min_length=1, max_length=255)
    dns_domain: Optional[str] = Field(default="google.com", max_length=255)
    ports: list[int] = Field(default_factory=lambda: [22, 53, 80, 443, 5432, 8005])
    timeout_seconds: float = Field(default=1.5, ge=0.2, le=10.0)


class DiagnosticOut(BaseModel):
    id: int
    device_id: Optional[int]
    target_host: str
    dns_domain: Optional[str]
    dns_resolved_ips: list[str]
    dns_latency_ms: Optional[float]
    dns_status: str
    tcp_ports_checked: list[int]
    open_ports: list[int]
    closed_ports: list[int]
    ping_reachable: bool
    latency_ms: Optional[float]
    packet_loss_pct: float
    failure_category: str
    severity: str
    recommendations: list[str]
    summary: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertOut(BaseModel):
    id: int
    device_id: Optional[int]
    device_name: Optional[str] = None
    device_ip: Optional[str] = None
    alert_type: str
    severity: str
    title: str
    message: str
    metric_value: Optional[float]
    threshold_value: Optional[float]
    status: str
    acknowledged_at: Optional[datetime]
    resolved_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class InterfaceMetricOut(BaseModel):
    id: int
    interface_name: str
    ip_address: Optional[str]
    is_up: bool
    speed_mbps: int
    bytes_sent: int
    bytes_recv: int
    packets_sent: int
    packets_recv: int
    errin: int
    errout: int
    upload_kbps: float
    download_kbps: float
    utilization_pct: float
    recorded_at: datetime

    model_config = {"from_attributes": True}


class ReportGenerateRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    report_type: str = Field(default="pdf", pattern="^(csv|pdf)$")
    time_range_hours: int = Field(default=24, ge=1, le=720)


class ReportOut(BaseModel):
    id: int
    title: str
    report_type: str
    file_name: str
    file_path: str
    device_count: int
    alert_count: int
    log_count: int
    time_range_hours: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DashboardSummary(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    degraded_devices: int
    active_alerts: int
    critical_alerts: int
    avg_latency_ms: Optional[float]
    avg_packet_loss_pct: float
    avg_uptime_pct: float
    total_upload_kbps: float
    total_download_kbps: float
    scheduler_running: bool
    database_dialect: str
