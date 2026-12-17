# NetPulse — Network Monitoring & Automated Troubleshooting System

A full-stack Python and React network observability platform designed to monitor network devices, measure latency and packet loss, inspect network interface bandwidth, detect connectivity faults, generate automated diagnostic recommendations, manage alerts, and export CSV/PDF performance reports.

---

## Table of Contents

- [1. Project Overview](#1-project-overview)
- [2. Live Screenshots](#2-live-screenshots)
- [3. Key Features](#3-key-features)
- [4. Technology Stack](#4-technology-stack)
- [5. System Architecture](#5-system-architecture)
- [6. Database Design (PostgreSQL & SQLite)](#6-database-design-postgresql--sqlite)
- [7. REST API Reference](#7-rest-api-reference)
- [8. Project Structure](#8-project-structure)
- [9. Quick Start & Deployment](#9-quick-start--deployment)
- [10. Sample Troubleshooting Scenarios](#10-sample-troubleshooting-scenarios)
- [11. Security Controls](#11-security-controls)
- [12. Running Tests](#12-running-tests)
- [13. Network Concepts & Future Enhancements](#13-network-concepts--future-enhancements)

---

## 1. Project Overview

The **Network Monitoring & Automated Troubleshooting System** helps network administrators and developers track network health in real time and diagnose connectivity failures without running manual CLI commands across multiple tools.

Instead of only reporting that a host is down, the platform combines **ICMP reachability (`Scapy` / OS Ping)**, **DNS resolution (`dnspython`)**, **TCP port connectivity (`socket`)**, and **interface throughput (`psutil`)** into a unified dashboard with rule-based troubleshooting guidance, historical logs, alerts, and exportable reports.

---

## 2. Live Screenshots (All Dashboard Tabs)

### 1. Overview Tab
Displays overall network health status, monitored device counts, active alerts, average response time, fleet uptime, live traffic throughput, interactive SVG latency/bandwidth charts, and the device health snapshot.

![Overview Tab](docs/screenshots/01-overview.png)

### 2. Devices Tab
Register devices by IP address (with 1-click quick presets and strict IP validation), search/filter inventory, run on-demand ICMP ping checks, inspect per-device check logs, or launch automated diagnostics for any host.

![Devices Tab](docs/screenshots/02-devices.png)

### 3. Troubleshoot (Automated Diagnostics) Tab
Runs ICMP ping, `dnspython` DNS resolution, and Python `socket` TCP port checks in one suite, classifies failure modes automatically, and displays numbered troubleshooting recommendations.

![Troubleshoot Tab](docs/screenshots/03-troubleshoot.png)

### 4. Bandwidth Tab
Live `psutil` network interface monitoring showing per-adapter upload/download throughput (`Kbps`/`Mbps`), link status (`UP`/`DOWN`), IPv4 address, utilization bar, total bytes sent/received, and packet error counters.

![Bandwidth Tab](docs/screenshots/04-bandwidth.png)

### 5. Alerts Tab
Tracks `device_offline`, `high_latency`, `packet_loss`, `dns_failure`, and `network_recovery` events with Active/Acknowledged/Resolved summary cards, severity filters, search, and acknowledge/resolve controls.

![Alerts Tab](docs/screenshots/05-alerts.png)

### 6. Reports Tab
Generates downloadable **CSV** and multi-page **PDF** reports (with embedded **Matplotlib** charts), previews live Matplotlib performance graphs, and maintains a history of generated exports.

![Reports Tab](docs/screenshots/06-reports.png)

### Matplotlib Performance Chart Output (Embedded in PDF Reports)
Server-rendered Matplotlib chart showing per-device ICMP latency history alongside aggregate upload/download interface throughput.

![Matplotlib Performance Chart](docs/screenshots/07-performance-chart.png)

---

## 3. Key Features

### Network Device Discovery & Inventory
- Add, update, search, and remove monitored devices using IPv4/IPv6 addresses.
- Automatic IP validation before probing (blocks malformed, multicast, and unspecified `0.0.0.0` addresses).
- Tracks `online`, `degraded`, `offline`, and `unknown` states along with cumulative uptime percentage.

### Continuous Network Monitoring Engine
- Automated background polling via **APScheduler** (`MONITOR_INTERVAL_SECONDS=30` by default).
- **Scapy** raw ICMP echo probes with automatic cross-platform OS `ping` fallback when raw socket privileges/Npcap are unavailable.
- Records latency (`ms`), jitter (`ms`), packet loss (`%`), packets sent/received, and check method in `monitoring_logs`.

### Automated Network Diagnostics & Troubleshooting
- Executes **ICMP Ping + DNS Resolution (`dnspython`) + TCP Port Checks (`socket`)** in one unified diagnostic run.
- Classifies root causes automatically into actionable categories:
  - `healthy`
  - `total_network_or_dns_outage`
  - `dns_resolution_failure`
  - `icmp_filtered` (TCP ports open while ICMP is blocked)
  - `host_unreachable`
  - `packet_loss`
  - `high_latency`
  - `service_ports_closed`
- Generates tailored troubleshooting steps for each detected issue.

### Bandwidth & Interface Monitoring
- Periodic interface polling via **psutil** (`BANDWIDTH_INTERVAL_SECONDS=15`).
- Tracks per-adapter IPv4 address, link state (`UP`/`DOWN`), link speed (`Mbps`), upload/download rate (`Kbps`/`Mbps`), utilization (`%`), total bytes sent/received, and packet errors (`errin`/`errout`).

### Alert & Notification System
- Threshold-driven alert generation (`HIGH_LATENCY_THRESHOLD_MS=150.0`, `PACKET_LOSS_THRESHOLD_PCT=20.0`):
  - `device_offline` (`critical`)
  - `high_latency` (`warning`)
  - `packet_loss` (`warning` / `critical`)
  - `dns_failure` (`critical`)
  - `network_recovery` (`info`, auto-generated when an offline device comes back online)
- Supports filtering by status/severity and acknowledging or resolving alerts from the UI.

### Dashboard & CSV/PDF Reporting
- Interactive React dashboard with live status indicator, toast notifications, search/filters, and 1-click sample scenarios.
- Generates **CSV** reports (device inventory, monitoring logs, alerts) and multi-page **PDF** reports (executive summary + embedded **Matplotlib** charts).

---

## 4. Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Core Language** | Python 3.12 | Backend services, network probes, automation |
| **Packet Analysis** | Scapy | Raw ICMP Echo packet probing (with OS ping fallback) |
| **Port Connectivity** | Python `socket` | TCP port reachability scanning |
| **Interface Telemetry** | `psutil` | NIC counters, upload/download rates, utilization |
| **DNS Monitoring** | `dnspython` | A-record DNS resolution & lookup latency |
| **Backend API** | FastAPI + Uvicorn + Pydantic | Async/REST API, validation, OpenAPI docs |
| **Scheduler** | APScheduler | Background device and bandwidth polling jobs |
| **Visualization & PDF** | Matplotlib (`Agg` / `PdfPages`) | PNG charts and multi-page PDF report generation |
| **Database** | PostgreSQL (SQLAlchemy ORM) | Persistent storage (with local SQLite fallback) |
| **Frontend Dashboard** | React 18 + Vite + Lucide Icons | Interactive NOC dashboard & custom SVG charts |
| **Container / Linux** | Docker + Docker Compose + Nginx | Production multi-container PostgreSQL deployment |

---

## 5. System Architecture

```text
                React 18 Dashboard (Vite :5175 / Nginx :3005)
                                      |
                                  /api/* HTTP
                                      v
                        FastAPI Backend (:8005)
                                      |
            +-------------------------+-------------------------+
            |                         |                         |
            v                         v                         v
   Network Monitor            Diagnostic Engine            Alert Engine
  (Scapy / System Ping)    (DNSPython + Socket TCP)    (Thresholds & Recovery)
            |                         |                         |
            +-------------------------+-------------------------+
                                      |
                                      v
                        APScheduler + Psutil + Matplotlib
                                      |
                                      v
                     PostgreSQL / SQLAlchemy ORM (6 Tables)
```

---

## 6. Database Design (PostgreSQL & SQLite)

Schema defined in [`postgres/init.sql`](postgres/init.sql) and [`backend/app/models/models.py`](backend/app/models/models.py):

| Table | Purpose | Key Columns |
| :--- | :--- | :--- |
| `devices` | Monitored device inventory & uptime state | `id`, `name`, `ip_address`, `hostname`, `device_type`, `status`, `last_latency_ms`, `last_packet_loss`, `uptime_checks_total`, `uptime_checks_passed` |
| `monitoring_logs` | Historical ICMP check results | `id`, `device_id`, `status`, `latency_ms`, `jitter_ms`, `packet_loss_pct`, `packets_sent`, `packets_received`, `check_method`, `checked_at` |
| `diagnostics` | Automated troubleshooting runs & advice | `id`, `device_id`, `target_host`, `dns_domain`, `dns_resolved_ips`, `dns_status`, `open_ports`, `closed_ports`, `failure_category`, `severity`, `recommendations` |
| `alerts` | Active, acknowledged, and resolved alerts | `id`, `device_id`, `alert_type`, `severity`, `title`, `message`, `metric_value`, `threshold_value`, `status`, `acknowledged_at`, `resolved_at` |
| `interfaces` | Network interface bandwidth snapshots | `id`, `interface_name`, `ip_address`, `is_up`, `speed_mbps`, `bytes_sent`, `bytes_recv`, `upload_kbps`, `download_kbps`, `utilization_pct`, `recorded_at` |
| `reports` | Generated CSV & PDF report metadata | `id`, `title`, `report_type`, `file_name`, `file_path`, `device_count`, `alert_count`, `log_count`, `time_range_hours`, `created_at` |

---

## 7. REST API Reference

Interactive Swagger documentation is available at `http://localhost:8005/docs` when the backend is running.

| Category | Method & Endpoint | Description |
| :--- | :--- | :--- |
| **Health** | `GET /api/health` | Service health check |
| **Dashboard** | `GET /api/dashboard/summary` | Fleet KPIs, active alerts, avg latency/uptime, live throughput |
| **Dashboard** | `GET /api/dashboard/trends?hours=6` | Time-series latency logs and bandwidth buckets |
| **Devices** | `GET /api/devices` | List all monitored devices |
| **Devices** | `POST /api/devices` | Register a new device (validates IP) |
| **Devices** | `PATCH /api/devices/{id}` | Update device details |
| **Devices** | `DELETE /api/devices/{id}` | Delete device and cascade logs |
| **Devices** | `POST /api/devices/{id}/probe` | Run immediate ICMP probe on a single device |
| **Devices** | `POST /api/devices/probe-all` | Probe all active devices |
| **Devices** | `GET /api/devices/{id}/logs` | Fetch monitoring history for a device |
| **Diagnostics** | `GET /api/diagnostics` | List recent diagnostic runs |
| **Diagnostics** | `POST /api/diagnostics/run` | Run Ping + DNS + TCP port troubleshooting suite |
| **Bandwidth** | `GET /api/bandwidth/interfaces` | Get latest telemetry per network interface |
| **Bandwidth** | `POST /api/bandwidth/sample` | Capture a fresh `psutil` interface sample |
| **Bandwidth** | `GET /api/bandwidth/history` | Historical interface throughput records |
| **Alerts** | `GET /api/alerts` | List alerts (supports `status` and `severity` filters) |
| **Alerts** | `POST /api/alerts/{id}/acknowledge` | Acknowledge an active alert |
| **Alerts** | `POST /api/alerts/{id}/resolve` | Resolve an alert |
| **Reports** | `GET /api/reports` | List generated report records |
| **Reports** | `POST /api/reports/generate` | Generate a `csv` or `pdf` report |
| **Reports** | `GET /api/reports/chart.png` | Render Matplotlib latency & bandwidth PNG |
| **Reports** | `GET /api/reports/{id}/download` | Download generated CSV or PDF file |

---

## 8. Project Structure

```text
Network-Monitoring-System/
├── .env.example
├── docker-compose.yml
├── start-netpulse.bat               # Windows 1-click launcher (Backend + Frontend + Browser)
├── README.md
├── docs/
│   └── screenshots/                 # Dashboard & Matplotlib screenshots
├── postgres/
│   └── init.sql                     # PostgreSQL DDL & indexes
├── backend/
│   ├── Dockerfile
│   ├── pytest.ini
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                  # FastAPI entrypoint, CORS, startup seed, scheduler
│   │   ├── config.py                # Pydantic environment settings
│   │   ├── database.py              # SQLAlchemy engine & SessionLocal
│   │   ├── security.py              # IP/hostname/port validation & X-API-Key auth
│   │   ├── schemas.py               # Pydantic request/response models
│   │   ├── models/models.py         # 6 ORM tables
│   │   ├── routers/                 # dashboard, devices, diagnostics, bandwidth, alerts, reports
│   │   └── services/                # network_monitor, diagnostics, bandwidth, alert_engine, reporting, scheduler
│   └── tests/                       # Pytest suite (security, monitoring, diagnostics, reports)
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.js               # Port 5175 + /api proxy to :8005
    └── src/
        ├── App.jsx
        ├── index.css
        ├── api/client.js
        └── components/              # OverviewTab, DevicesTab, DiagnosticsTab, BandwidthTab, AlertsTab, ReportsTab, SvgCharts
```

---

## 9. Quick Start & Deployment

### Option A: Windows 1-Click Launcher (Recommended for Local Use)
Double-click **`start-netpulse.bat`** in `E:\Network-Monitoring-System` (or create a Desktop shortcut to it). It automatically starts the FastAPI backend (`:8005`), starts the Vite React frontend (`:5175`), and opens `http://localhost:5175` in your browser.

### Option B: Manual Local Development (Windows / Linux)

**1. Backend (`http://localhost:8005`):**
```powershell
cd backend
# Windows:
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8005

# Linux/macOS:
# python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
# uvicorn app.main:app --reload --host 0.0.0.0 --port 8005
```

**2. Frontend (`http://localhost:5175`):**
```powershell
cd frontend
npm install
npm run dev
```

### Option C: Full Stack with PostgreSQL (Docker Compose / Linux)
```bash
docker compose up --build
```
- **Frontend**: `http://localhost:3005`
- **Backend API**: `http://localhost:8005`
- **PostgreSQL**: `localhost:5432` (`netmon` / `netmon_password` / `network_monitoring`)

---

## 10. Sample Troubleshooting Scenarios

1. **Test Offline Detection & Alerting**: Add `192.0.2.1` (RFC 5737 test IP) in **Devices** and click **Ping** -> triggers `offline` status and creates a `device_offline` critical alert.
2. **Test DNS Failure Diagnosis**: In **Troubleshoot**, click **Simulate DNS Failure** (`broken-domain.invalid`) -> flags `dns_resolution_failure`, creates a `dns_failure` alert, and recommends checking resolver configuration.
3. **Test Closed Service Ports**: In **Troubleshoot**, click **Simulate Closed Service Ports** (`127.0.0.1` on ports `21, 23, 9999`) -> detects ICMP reachable while ports are closed (`service_ports_closed`).
4. **Test Live Bandwidth**: Start a file download or video stream and click **Sample Now** twice in **Bandwidth** to observe live `Kbps`/`Mbps` spikes.

---

## 11. Security Controls

- **Target Validation**: Rejects invalid IP syntax, multicast ranges (`224.0.0.0/4`), and unspecified addresses (`0.0.0.0`) via Python's `ipaddress` module and RFC hostname validation.
- **Scan Scope Policy**: Public IP scanning can be restricted to private/authorized local networks by setting `ALLOW_PUBLIC_IP_SCANNING=false` in `.env`.
- **Port Bound Limits**: Diagnostic TCP port checks are bounded to valid ports (`1–65535`) and capped at 32 ports per request.
- **Administrative Access Control**: Setting `ADMIN_API_KEY` in `.env` requires the `X-API-Key` header on all mutating and administrative endpoints (configurable directly via the **Admin Key** button in the dashboard topbar).
- **Credential Hygiene**: Secrets and database connection strings are loaded from environment variables (`.env` is gitignored).

---

## 12. Running Tests

**Backend Automated Tests (`pytest`):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Covers IP/policy/API-key security, device CRUD & monitoring logs, offline/recovery alerts, diagnostic rule classification, `psutil` bandwidth sampling, Matplotlib PNG generation, and CSV/PDF report downloads.

**Frontend Production Build Verification:**
```powershell
cd frontend
npm run build
```

---

## 13. Network Concepts & Future Enhancements

- **Concepts Demonstrated**: TCP/IP Protocol Suite, IPv4 Addressing, ICMP Echo/Latency/Jitter/Packet Loss, DNS Resolution, TCP Port Connectivity, Bandwidth & Throughput Utilization, Client-Server REST Architecture.
- **Planned Enhancements**: Interactive network topology map, ML-based anomaly detection on latency trends, SMTP/Slack webhook notifications, multi-site agent collectors, and AWS CloudWatch metric export.
