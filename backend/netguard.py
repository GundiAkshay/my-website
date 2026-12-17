"""Target guardrails shared by the ownership verifier and the scanner.

A security scanner is an SSRF engine by design, so the guardrails are explicit:

* only http(s) is ever fetched;
* cloud metadata endpoints are always refused, even for local scans;
* loopback / private / link-local targets are only reachable when the operator
  opts in (``ALLOW_PRIVATE_NETWORK_SCANS``), which the Docker lab needs;
* hostnames are resolved before the request so a DNS record cannot quietly
  point ``example.com`` at an internal address while bypassing the check.

The ownership gate itself lives in ``verification.py``; this module only
decides whether an address is *technically* fetchable.
"""

from __future__ import annotations

import ipaddress
import socket

METADATA_HOSTS = {
    "metadata",
    "metadata.google.internal",
    "metadata.goog",
    "instance-data",
    "169.254.169.254",
}
METADATA_IPS = {
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("100.100.100.200"),  # Alibaba Cloud
    ipaddress.ip_address("fd00:ec2::254"),  # AWS IPv6 IMDS
}
LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".test", ".invalid", ".localdomain")


class TargetNotAllowedError(ValueError):
    """Raised when a target fails the network guardrails."""


def is_local_hostname(hostname: str) -> bool:
    host = (hostname or "").strip().strip("[]").lower().rstrip(".")
    if not host:
        return False
    if host in {"localhost", "127.0.0.1", "::1", "0.0.0.0"}:
        return True
    if host.endswith(LOCAL_SUFFIXES):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_loopback or address.is_private or address.is_link_local


def resolve_host(hostname: str) -> list[str]:
    try:
        infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        return []
    addresses: list[str] = []
    for info in infos:
        address = info[4][0]
        if address not in addresses:
            addresses.append(address)
    return addresses


def _classify_ip(raw: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    return ipaddress.ip_address(raw.split("%", 1)[0])


def assert_target_allowed(hostname: str, allow_private: bool = True) -> None:
    """Refuse targets that are never legitimate scanning surface."""

    host = (hostname or "").strip().strip("[]").lower().rstrip(".")
    if not host:
        raise TargetNotAllowedError("Target hostname is empty")
    if host in METADATA_HOSTS:
        raise TargetNotAllowedError("Cloud metadata endpoints cannot be scanned")

    addresses = resolve_host(host)
    if not addresses:
        # Resolution failure is reported by the scanner as an unreachable
        # target; it is not a guardrail violation.
        return

    for raw in addresses:
        try:
            address = _classify_ip(raw)
        except ValueError:
            continue
        if address in METADATA_IPS:
            raise TargetNotAllowedError(
                "Target resolves to a cloud metadata address, which is blocked"
            )
        if address.is_multicast or address.is_unspecified:
            raise TargetNotAllowedError(f"Target resolves to a non-routable address ({address})")
        if address.is_private or address.is_loopback or address.is_link_local:
            if not allow_private:
                raise TargetNotAllowedError(
                    "Private, loopback and link-local targets are disabled. "
                    "Set ALLOW_PRIVATE_NETWORK_SCANS=true to scan your lab."
                )
            continue
        if address.is_reserved:
            raise TargetNotAllowedError(f"Target resolves to a reserved address ({address})")
