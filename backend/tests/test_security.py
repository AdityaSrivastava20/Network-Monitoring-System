from app.config import get_settings


def test_rejects_invalid_ip_address(client):
    res = client.post(
        "/api/devices",
        json={"name": "Bad Device", "ip_address": "999.999.1.1", "device_type": "router"},
    )
    assert res.status_code == 422


def test_rejects_unspecified_or_multicast_ip(client):
    for ip in ("0.0.0.0", "224.0.0.1"):
        res = client.post(
            "/api/devices",
            json={"name": "Blocked IP", "ip_address": ip, "device_type": "router"},
        )
        assert res.status_code == 400


def test_blocks_public_ip_when_policy_disabled(client):
    settings = get_settings()
    prev = settings.allow_public_ip_scanning
    settings.allow_public_ip_scanning = False
    try:
        res = client.post(
            "/api/devices",
            json={"name": "Public Target", "ip_address": "8.8.8.8", "device_type": "dns_resolver"},
        )
        assert res.status_code == 403
    finally:
        settings.allow_public_ip_scanning = prev


def test_admin_api_key_enforcement(client):
    settings = get_settings()
    settings.admin_api_key = "super-secret-admin-key"
    try:
        res_unauth = client.post(
            "/api/devices",
            json={"name": "Protected", "ip_address": "127.0.0.2", "device_type": "server"},
        )
        assert res_unauth.status_code == 401

        res_auth = client.post(
            "/api/devices",
            headers={"X-API-Key": "super-secret-admin-key"},
            json={"name": "Protected", "ip_address": "127.0.0.2", "device_type": "server"},
        )
        assert res_auth.status_code == 201
    finally:
        settings.admin_api_key = ""
