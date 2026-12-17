import socket
import time
from typing import Optional

import dns.exception
import dns.resolver
from sqlalchemy.orm import Session

from app.models import Device, Diagnostic
from app.services.alert_engine import create_dns_failure_alert
from app.services.network_monitor import probe_host


def check_dns_resolution(domain: str, timeout: float = 2.0) -> dict:
    """Resolve A records for a domain using dnspython and measure resolution latency."""
    resolver = dns.resolver.Resolver()
    resolver.timeout = timeout
    resolver.lifetime = timeout

    start = time.perf_counter()
    try:
        answers = resolver.resolve(domain, "A")
        latency_ms = round((time.perf_counter() - start) * 1000.0, 2)
        ips = sorted({str(rdata) for rdata in answers})
        return {
            "status": "ok",
            "ips": ips,
            "latency_ms": latency_ms,
            "error": None,
        }
    except dns.resolver.NXDOMAIN:
        return {
            "status": "nxdomain",
            "ips": [],
            "latency_ms": round((time.perf_counter() - start) * 1000.0, 2),
            "error": f"Domain '{domain}' does not exist (NXDOMAIN).",
        }
    except dns.resolver.Timeout:
        return {
            "status": "timeout",
            "ips": [],
            "latency_ms": round((time.perf_counter() - start) * 1000.0, 2),
            "error": f"DNS resolution timed out for '{domain}'.",
        }
    except dns.exception.DNSException as exc:
        return {
            "status": "error",
            "ips": [],
            "latency_ms": round((time.perf_counter() - start) * 1000.0, 2),
            "error": str(exc),
        }


def check_tcp_ports(host: str, ports: list[int], timeout: float = 1.5) -> tuple[list[int], list[int]]:
    """Test TCP connectivity across requested ports using Python sockets."""
    open_ports: list[int] = []
    closed_ports: list[int] = []

    for port in ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        try:
            code = sock.connect_ex((host, port))
            if code == 0:
                open_ports.append(port)
            else:
                closed_ports.append(port)
        except OSError:
            closed_ports.append(port)
        finally:
            sock.close()

    return open_ports, closed_ports


def analyze_and_recommend(
    target_host: str,
    ping_reachable: bool,
    latency_ms: Optional[float],
    packet_loss_pct: float,
    dns_status: str,
    dns_domain: Optional[str],
    open_ports: list[int],
    closed_ports: list[int],
) -> tuple[str, str, list[str], str]:
    """Classify failure modes and generate automated troubleshooting recommendations."""
    recommendations: list[str] = []

    if not ping_reachable and not open_ports and dns_status not in ("ok", "not_run"):
        category = "total_network_or_dns_outage"
        severity = "critical"
        recommendations.extend([
            f"Verify local uplink / gateway connectivity (`ip route` or `ipconfig`) — both ICMP to {target_host} and DNS resolution for {dns_domain} failed.",
            "Check physical Ethernet link, Wi-Fi association, or VPN tunnel status.",
            "Inspect upstream router/modem and firewall egress rules for outbound traffic.",
        ])
        summary = f"Critical connectivity failure: {target_host} is unreachable and DNS ({dns_domain}) failed."
        return category, severity, recommendations, summary

    if dns_status not in ("ok", "not_run"):
        category = "dns_resolution_failure"
        severity = "critical" if dns_status == "timeout" else "warning"
        recommendations.extend([
            f"DNS check for '{dns_domain}' returned '{dns_status}'. Verify configured resolvers in /etc/resolv.conf or network adapter DNS settings.",
            "Test alternate public resolver (e.g., 1.1.1.1 or 8.8.8.8) using `dig` or `nslookup`.",
            "If ICMP to raw IPs succeeds while domain names fail, the fault is isolated to DNS service reachability or incorrect DNS records.",
        ])
        summary = f"DNS resolution issue detected for '{dns_domain}' ({dns_status})."
        return category, severity, recommendations, summary

    if not ping_reachable and open_ports:
        category = "icmp_filtered"
        severity = "info"
        recommendations.extend([
            f"Host {target_host} has open TCP ports ({open_ports}) even though ICMP ping did not reply.",
            "This usually indicates an intermediate firewall or host security policy drops ICMP Echo Requests.",
            "Monitor service health via TCP port probes on the active application ports instead of ICMP.",
        ])
        summary = f"Host {target_host} is reachable over TCP ports {open_ports}, but ICMP appears filtered."
        return category, severity, recommendations, summary

    if not ping_reachable:
        category = "host_unreachable"
        severity = "critical"
        recommendations.extend([
            f"Confirm {target_host} is powered on and connected to the expected subnet/VLAN.",
            "Run traceroute (`tracert` / `traceroute`) to locate the hop where packets are dropped.",
            "Check host firewall rules (ufw/iptables/Windows Defender Firewall) and ARP table entry.",
        ])
        summary = f"Target host {target_host} is unreachable (100% packet loss, no open TCP ports detected)."
        return category, severity, recommendations, summary

    if packet_loss_pct >= 20.0:
        category = "packet_loss"
        severity = "critical" if packet_loss_pct >= 50.0 else "warning"
        recommendations.extend([
            f"Elevated packet loss ({packet_loss_pct}%) detected toward {target_host}.",
            "Check interface error counters (`errin`/`errout`), duplex mismatches, or faulty patch cables.",
            "Inspect link congestion or QoS rate-limiting along the path.",
        ])
        summary = f"Packet loss ({packet_loss_pct}%) degraded connectivity to {target_host}."
        return category, severity, recommendations, summary

    if latency_ms is not None and latency_ms >= 150.0:
        category = "high_latency"
        severity = "warning"
        recommendations.extend([
            f"High round-trip latency ({latency_ms} ms) measured to {target_host}.",
            "Review bandwidth utilization for saturation or bufferbloat on the uplink interface.",
            "Verify routing path symmetry and check for overloaded target CPU or network queues.",
        ])
        summary = f"High latency ({latency_ms} ms) observed to {target_host}."
        return category, severity, recommendations, summary

    if closed_ports and not open_ports and len(closed_ports) > 0:
        category = "service_ports_closed"
        severity = "warning"
        recommendations.extend([
            f"Host {target_host} responds to ICMP ({latency_ms} ms), but all checked TCP ports ({closed_ports}) are closed or filtered.",
            "Verify target daemon/service status (`systemctl status <service>`) and listening sockets (`ss -tulpn`).",
            "Confirm firewall/security-group rules allow inbound connections on the required service ports.",
        ])
        summary = f"Host {target_host} is online via ICMP, but checked TCP ports {closed_ports} are closed."
        return category, severity, recommendations, summary

    category = "healthy"
    severity = "info"
    recommendations.append(
        f"Connectivity to {target_host} is healthy (latency {latency_ms} ms, packet loss {packet_loss_pct}%, open TCP ports: {open_ports or 'none tested'})."
    )
    summary = f"All diagnostic checks passed for {target_host}."
    return category, severity, recommendations, summary


def run_diagnostic_suite(
    db: Session,
    target_host: str,
    ports: list[int],
    dns_domain: Optional[str] = "google.com",
    device_id: Optional[int] = None,
    timeout_seconds: float = 1.5,
) -> Diagnostic:
    """Execute ICMP ping, DNS lookup, TCP port scan, and automated troubleshooting rules."""
    ping_res = probe_host(target_host, count=3, timeout=timeout_seconds)

    if dns_domain:
        dns_res = check_dns_resolution(dns_domain, timeout=timeout_seconds)
    else:
        dns_res = {"status": "not_run", "ips": [], "latency_ms": None, "error": None}

    open_ports, closed_ports = check_tcp_ports(target_host, ports, timeout=timeout_seconds)

    category, severity, recommendations, summary = analyze_and_recommend(
        target_host=target_host,
        ping_reachable=ping_res.reachable,
        latency_ms=ping_res.latency_ms,
        packet_loss_pct=ping_res.packet_loss_pct,
        dns_status=dns_res["status"],
        dns_domain=dns_domain,
        open_ports=open_ports,
        closed_ports=closed_ports,
    )

    device: Optional[Device] = None
    if device_id is not None:
        device = db.query(Device).filter(Device.id == device_id).first()

    diag = Diagnostic(
        device_id=device.id if device else None,
        target_host=target_host,
        dns_domain=dns_domain,
        dns_resolved_ips=dns_res["ips"],
        dns_latency_ms=dns_res["latency_ms"],
        dns_status=dns_res["status"],
        tcp_ports_checked=ports,
        open_ports=open_ports,
        closed_ports=closed_ports,
        ping_reachable=ping_res.reachable,
        latency_ms=ping_res.latency_ms,
        packet_loss_pct=ping_res.packet_loss_pct,
        failure_category=category,
        severity=severity,
        recommendations=recommendations,
        summary=summary,
    )
    db.add(diag)
    db.flush()

    if dns_res["status"] not in ("ok", "not_run") and dns_domain:
        create_dns_failure_alert(
            db=db,
            device=device,
            dns_domain=dns_domain,
            reason=dns_res["error"] or dns_res["status"],
        )

    db.commit()
    db.refresh(diag)
    return diag
