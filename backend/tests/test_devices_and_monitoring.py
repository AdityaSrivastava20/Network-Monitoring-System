from app.services.network_monitor import PingResult


def test_device_crud_and_probe(client, monkeypatch):
    # Create device
    create_res = client.post(
        "/api/devices",
        json={
            "name": "Gateway Router",
            "ip_address": "192.168.10.1",
            "hostname": "gw.local",
            "device_type": "router",
            "location": "Branch Office",
        },
    )
    assert create_res.status_code == 201
    device = create_res.json()
    device_id = device["id"]
    assert device["status"] == "unknown"

    # Duplicate IP rejected
    dup_res = client.post(
        "/api/devices",
        json={"name": "Dup", "ip_address": "192.168.10.1", "device_type": "router"},
    )
    assert dup_res.status_code == 409

    # Mock ICMP probe for deterministic test
    monkeypatch.setattr(
        "app.services.network_monitor.probe_host",
        lambda target, count=None, timeout=None: PingResult(
            reachable=True,
            status="online",
            latency_ms=12.5,
            jitter_ms=1.1,
            packet_loss_pct=0.0,
            packets_sent=4,
            packets_received=4,
            check_method="scapy_icmp",
        ),
    )

    probe_res = client.post(f"/api/devices/{device_id}/probe")
    assert probe_res.status_code == 200
    log = probe_res.json()
    assert log["status"] == "online"
    assert log["latency_ms"] == 12.5

    # Verify device stats updated
    fetched = client.get(f"/api/devices/{device_id}").json()
    assert fetched["status"] == "online"
    assert fetched["uptime_checks_total"] == 1
    assert fetched["uptime_checks_passed"] == 1
    assert fetched["uptime_pct"] == 100.0

    # Verify logs endpoint
    logs = client.get(f"/api/devices/{device_id}/logs").json()
    assert len(logs) == 1

    # Delete device
    del_res = client.delete(f"/api/devices/{device_id}")
    assert del_res.status_code == 204
    assert client.get(f"/api/devices/{device_id}").status_code == 404
