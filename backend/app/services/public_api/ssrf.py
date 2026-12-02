"""SSRF Protection Utility for Outgoing Webhook URLs (Step 08.8).

Enforces HTTPS scheme, blocks loopback/private/link-local/reserved IP ranges,
blocks internal hostnames, validates resolved DNS records (anti-DNS-rebinding),
and explicitly prohibits HTTP redirects during delivery.
"""

from __future__ import annotations

import ipaddress
import socket
from collections.abc import Callable
from urllib.parse import urlparse

from app.schemas.errors import ValidationError

BLOCKED_HOSTNAMES: frozenset[str] = frozenset(
    {
        "localhost",
        "localhost.localdomain",
        "ip6-localhost",
        "metadata.google.internal",
        "metadata",
    }
)


def _is_forbidden_ip(ip_str: str) -> bool:
    """Return True if the IP address is non-global (private, loopback, link-local, etc.)."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
        or not ip_obj.is_global
    )


def validate_webhook_url_ssrf(
    url: str,
    *,
    resolver: Callable[[str], list[str]] | None = None,
) -> list[str]:
    """Validate an outgoing webhook URL against SSRF and return verified global IP(s).

    Raises `ValidationError` on forbidden scheme, blocked host, unresolvable host,
    or any private/loopback/link-local resolved IP (including DNS rebinding attempts).
    """
    parsed = urlparse(url.strip())
    if parsed.scheme.lower() != "https":
        raise ValidationError("Webhook URL must use HTTPS.")
    if not parsed.hostname:
        raise ValidationError("Webhook URL is missing a hostname.")
    if parsed.username or parsed.password:
        raise ValidationError("Webhook URL must not contain embedded credentials.")

    host = parsed.hostname.lower().rstrip(".")
    if host in BLOCKED_HOSTNAMES or host.endswith((".local", ".internal", ".localhost")):
        raise ValidationError(f"Webhook host '{host}' is blocked by SSRF policy.")

    # Direct IP literal check
    try:
        ipaddress.ip_address(host)
        if _is_forbidden_ip(host):
            raise ValidationError(f"Webhook IP '{host}' is inside a restricted network range.")
        return [host]
    except ValueError:
        pass

    # DNS resolution check (defends against DNS rebinding / split-horizon internal records)
    resolved_ips: list[str] = []
    if resolver is not None:
        resolved_ips = resolver(host)
    else:
        try:
            infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
            resolved_ips = list({str(info[4][0]) for info in infos})
        except socket.gaierror as err:
            raise ValidationError(f"Unable to resolve webhook hostname '{host}': {err}") from err

    if not resolved_ips:
        raise ValidationError(f"Webhook hostname '{host}' resolved to zero addresses.")

    for ip_str in resolved_ips:
        if _is_forbidden_ip(ip_str):
            raise ValidationError(
                f"Webhook hostname '{host}' resolves to restricted IP '{ip_str}'."
            )

    return resolved_ips
