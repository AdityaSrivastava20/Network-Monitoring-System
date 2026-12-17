from app.services.network_monitor import PingResult


def test_offline_and_recovery_alerts(client, monkeypatch):
    dev = client.post(
        "/api/devices",
        json={"name": "DB Node", "ip_address": "10.0.0.55", "device_type": "server"},
    ).json()

    # Probe offline -> creates critical device_offline alert
    monkeypatch.setattr(
        "app.services.network_monitor.probe_host",
        lambda target, count=None, timeout=None: PingResult(
            reachable=False,
            status="offline",
            latency_ms=None,
            jitter_ms=None,
            packet_loss_pct=100.0,
            packets_sent=4,
            packets_received=0,
            check_method="system_icmp",
            error_message="Timed out",
        ),
    )
    client.post(f"/api/devices/{dev['id']}/probe")

    active_alerts = client.get("/api/alerts?status=active").json()
    assert any(a["alert_type"] == "device_offline" and a["device_id"] == dev["id"] for a in active_alerts)

    # Probe online -> resolves device_offline and records network_recovery
    monkeypatch.setattr(
        "app.services.network_monitor.probe_host",
        lambda target, count=None, timeout=None: PingResult(
            reachable=True,
            status="online",
            latency_ms=8.4,
            jitter_ms=0.4,
            packet_loss_pct=0.0,
            packets_sent=4,
            packets_received=4,
            check_method="scapy_icmp",
        ),
    )
    client.post(f"/api/devices/{dev['id']}/probe")

    all_alerts = client.get("/api/alerts").json()
    assert any(a["alert_type"] == "network_recovery" and a["device_id"] == dev["id"] for a in all_alerts)
    offline_alerts = [a for a in all_alerts if a["alert_type"] == "device_offline" and a["device_id"] == dev["id"]]
    assert offline_alerts[0]["status"] == "resolved"


def test_diagnostics_suite_and_recommendations(client, monkeypatch):
    monkeypatch.setattr(
        "app.services.diagnostics.probe_host",
        lambda target, count=3, timeout=1.5: PingResult(
            reachable=True,
            status="online",
            latency_ms=14.2,
            jitter_ms=0.9,
            packet_loss_pct=0.0,
            packets_sent=3,
            packets_received=3,
            check_method="system_icmp",
        ),
    )
    monkeypatch.setattr(
        "app.services.diagnostics.check_dns_resolution",
        lambda domain, timeout=1.5: {
            "status": "timeout",
            "ips": [],
            "latency_ms": 1500.0,
            "error": "DNS lookup timed out",
        },
    )
    monkeypatch.setattr(
        "app.services.diagnostics.check_tcp_ports",
        lambda host, ports, timeout=1.5: ([80, 443], [22]),
    )

    res = client.post(
        "/api/diagnostics/run",
        json={
            "target_host": "192.168.1.50",
            "dns_domain": "internal.example",
            "ports": [22, 80, 443],
        },
    )
    assert res.status_code == 200
    diag = res.json()
    assert diag["failure_category"] == "dns_resolution_failure"
    assert diag["open_ports"] == [80, 443]
    assert len(diag["recommendations"]) >= 1

    # Also triggers a dns_failure alert
    alerts = client.get("/api/alerts").json()
    assert any(a["alert_type"] == "dns_failure" for a in alerts)
