def test_bandwidth_sampling_and_dashboard_summary(client):
    sample_res = client.post("/api/bandwidth/sample")
    assert sample_res.status_code == 200
    nics = sample_res.json()
    assert isinstance(nics, list)
    assert len(nics) >= 1

    summary_res = client.get("/api/dashboard/summary")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert "total_devices" in summary
    assert "total_upload_kbps" in summary


def test_csv_pdf_reports_and_matplotlib_chart(client):
    client.post(
        "/api/devices",
        json={"name": "Loopback", "ip_address": "127.0.0.1", "device_type": "server"},
    )
    client.post("/api/bandwidth/sample")

    chart_res = client.get("/api/reports/chart.png?hours=24")
    assert chart_res.status_code == 200
    assert chart_res.headers["content-type"] == "image/png"
    assert chart_res.content[:8] == b"\x89PNG\r\n\x1a\n"

    csv_res = client.post(
        "/api/reports/generate",
        json={"title": "Test CSV Export", "report_type": "csv", "time_range_hours": 24},
    )
    assert csv_res.status_code == 201
    csv_id = csv_res.json()["id"]
    dl_csv = client.get(f"/api/reports/{csv_id}/download")
    assert dl_csv.status_code == 200
    assert "DEVICE INVENTORY" in dl_csv.text

    pdf_res = client.post(
        "/api/reports/generate",
        json={"title": "Test PDF Export", "report_type": "pdf", "time_range_hours": 24},
    )
    assert pdf_res.status_code == 201
    pdf_id = pdf_res.json()["id"]
    dl_pdf = client.get(f"/api/reports/{pdf_id}/download")
    assert dl_pdf.status_code == 200
    assert dl_pdf.content[:4] == b"%PDF"
