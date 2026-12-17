-- PostgreSQL Schema for Network Monitoring & Automated Troubleshooting System

CREATE TABLE IF NOT EXISTS devices (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    ip_address VARCHAR(64) NOT NULL UNIQUE,
    hostname VARCHAR(255),
    device_type VARCHAR(64) NOT NULL DEFAULT 'server',
    location VARCHAR(120),
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    status VARCHAR(32) NOT NULL DEFAULT 'unknown',
    last_seen_at TIMESTAMPTZ,
    last_latency_ms DOUBLE PRECISION,
    last_packet_loss DOUBLE PRECISION DEFAULT 0.0,
    uptime_checks_total INTEGER NOT NULL DEFAULT 0,
    uptime_checks_passed INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS monitoring_logs (
    id SERIAL PRIMARY KEY,
    device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    status VARCHAR(32) NOT NULL,
    latency_ms DOUBLE PRECISION,
    jitter_ms DOUBLE PRECISION,
    packet_loss_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    packets_sent INTEGER NOT NULL DEFAULT 4,
    packets_received INTEGER NOT NULL DEFAULT 0,
    check_method VARCHAR(32) NOT NULL DEFAULT 'icmp',
    error_message TEXT,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS diagnostics (
    id SERIAL PRIMARY KEY,
    device_id INTEGER REFERENCES devices(id) ON DELETE SET NULL,
    target_host VARCHAR(255) NOT NULL,
    dns_domain VARCHAR(255),
    dns_resolved_ips JSONB NOT NULL DEFAULT '[]'::jsonb,
    dns_latency_ms DOUBLE PRECISION,
    dns_status VARCHAR(32) NOT NULL DEFAULT 'not_run',
    tcp_ports_checked JSONB NOT NULL DEFAULT '[]'::jsonb,
    open_ports JSONB NOT NULL DEFAULT '[]'::jsonb,
    closed_ports JSONB NOT NULL DEFAULT '[]'::jsonb,
    ping_reachable BOOLEAN NOT NULL DEFAULT FALSE,
    latency_ms DOUBLE PRECISION,
    packet_loss_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    failure_category VARCHAR(64) NOT NULL DEFAULT 'healthy',
    severity VARCHAR(32) NOT NULL DEFAULT 'info',
    recommendations JSONB NOT NULL DEFAULT '[]'::jsonb,
    summary TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    device_id INTEGER REFERENCES devices(id) ON DELETE SET NULL,
    alert_type VARCHAR(64) NOT NULL,
    severity VARCHAR(32) NOT NULL DEFAULT 'warning',
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    metric_value DOUBLE PRECISION,
    threshold_value DOUBLE PRECISION,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    acknowledged_at TIMESTAMPTZ,
    resolved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS interfaces (
    id SERIAL PRIMARY KEY,
    interface_name VARCHAR(120) NOT NULL,
    ip_address VARCHAR(64),
    is_up BOOLEAN NOT NULL DEFAULT TRUE,
    speed_mbps INTEGER NOT NULL DEFAULT 0,
    bytes_sent BIGINT NOT NULL DEFAULT 0,
    bytes_recv BIGINT NOT NULL DEFAULT 0,
    packets_sent BIGINT NOT NULL DEFAULT 0,
    packets_recv BIGINT NOT NULL DEFAULT 0,
    errin BIGINT NOT NULL DEFAULT 0,
    errout BIGINT NOT NULL DEFAULT 0,
    upload_kbps DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    download_kbps DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    utilization_pct DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reports (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    report_type VARCHAR(16) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    device_count INTEGER NOT NULL DEFAULT 0,
    alert_count INTEGER NOT NULL DEFAULT 0,
    log_count INTEGER NOT NULL DEFAULT 0,
    time_range_hours INTEGER NOT NULL DEFAULT 24,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_monitoring_logs_device_checked ON monitoring_logs(device_id, checked_at DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_status_created ON alerts(status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_interfaces_name_recorded ON interfaces(interface_name, recorded_at DESC);
CREATE INDEX IF NOT EXISTS idx_diagnostics_created ON diagnostics(created_at DESC);
