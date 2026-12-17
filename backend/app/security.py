import ipaddress
import re
from fastapi import Header, HTTPException, status

from app.config import get_settings

HOSTNAME_RE = re.compile(
    r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)*"
    r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$"
)


def validate_ip_address(ip_str: str) -> str:
    """Validate an IPv4/IPv6 address and block invalid or disallowed targets."""
    cleaned = ip_str.strip()
    try:
        ip_obj = ipaddress.ip_address(cleaned)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid IP address: '{ip_str}'",
        ) from exc

    if ip_obj.is_multicast or ip_obj.is_unspecified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Multicast or unspecified IP addresses are not permitted: '{cleaned}'",
        )

    settings = get_settings()
    if not settings.allow_public_ip_scanning and ip_obj.is_global:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Scanning public IP addresses is disabled by policy.",
        )

    return str(ip_obj)


def validate_target_host(host: str) -> str:
    """Validate either an IP address or a valid RFC hostname."""
    cleaned = host.strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Target host cannot be empty.",
        )
    try:
        return validate_ip_address(cleaned)
    except HTTPException as ip_exc:
        # If it looked like a disallowed IP (400/403), re-raise immediately
        if ip_exc.status_code in (status.HTTP_400_BAD_REQUEST, status.HTTP_403_FORBIDDEN):
            raise
        if not HOSTNAME_RE.match(cleaned):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid IP address or hostname: '{host}'",
            ) from ip_exc
        return cleaned


def validate_ports(ports: list[int]) -> list[int]:
    """Ensure port numbers are valid TCP ports (1-65535) and bounded in count."""
    if len(ports) > 32:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 32 ports can be checked per diagnostic request.",
        )
    cleaned: list[int] = []
    for port in ports:
        if port < 1 or port > 65535:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid TCP port number: {port}",
            )
        if port not in cleaned:
            cleaned.append(port)
    return cleaned


def require_admin_access(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """Enforce API key authentication on administrative actions when ADMIN_API_KEY is configured."""
    settings = get_settings()
    if not settings.admin_api_key:
        return
    if x_api_key != settings.admin_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing administrative X-API-Key header.",
        )
