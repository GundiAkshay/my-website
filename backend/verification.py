"""Domain ownership verification.

Two methods are supported, both tied to a per-site random token:

1. DNS TXT record on ``_websentinel-verification.<host>`` containing
   ``websentinel-verify=<token>``.
2. A file at ``/.well-known/websentinel-verification.txt`` containing the token.

Loopback / private lab targets are exempt and auto-verified, because there is
no third party who could prove ownership of ``localhost`` and the scanner is
meant to be usable against the bundled Docker lab out of the box.
"""

from __future__ import annotations

import logging
import secrets

import dns.exception
import dns.resolver
import requests

from backend.netguard import is_local_hostname
from backend.utils import origin_of, truncate

logger = logging.getLogger("websentinel.verification")

FILE_PATH = "/.well-known/websentinel-verification.txt"
DNS_PREFIX = "_websentinel-verification"
DNS_VALUE_PREFIX = "websentinel-verify="
REQUEST_TIMEOUT = 8
USER_AGENT = "WebSentinel-Verifier/1.0"


def new_token() -> str:
    return f"ws-verify-{secrets.token_hex(16)}"


def _host_from_site(site) -> str:
    return (site.hostname or "").strip().lower()


def dns_record_name(hostname: str) -> str:
    return f"{DNS_PREFIX}.{hostname.rstrip('.')}"


def expected_dns_value(token: str) -> str:
    return f"{DNS_VALUE_PREFIX}{token}"


def verification_instructions(site) -> dict:
    """Everything the UI/CLI needs to walk a user through verification."""

    host = _host_from_site(site)
    scheme = "http" if site.scheme == "http" else "https"
    origin = origin_of(f"{scheme}://{host}:{site.port}")
    record = dns_record_name(host)
    value = expected_dns_value(site.ownership_token)

    return {
        "site_id": site.id,
        "hostname": host,
        "is_local": bool(site.is_local),
        "verified": bool(site.verified),
        "token": site.ownership_token,
        "dns": {
            "type": "TXT",
            "name": record,
            "value": value,
            "note": (
                "Publish the record at your DNS provider, then wait for the TTL "
                "to elapse before verifying."
            ),
        },
        "file": {
            "url": f"{origin}{FILE_PATH}",
            "path": FILE_PATH,
            "content": site.ownership_token,
            "note": (
                "Serve the file as text/plain with the token as the entire body. "
                "Redirects are followed, and HTTPS is attempted first."
            ),
        },
        "local_bypass": bool(site.is_local),
    }


def _fetch_file_token(site) -> tuple[bool, str]:
    host = _host_from_site(site)
    urls = [
        f"https://{host}{':' + str(site.port) if site.port and site.port != 443 else ''}{FILE_PATH}",
        f"http://{host}{':' + str(site.port) if site.port and site.port != 80 else ''}{FILE_PATH}",
    ]
    for url in urls:
        try:
            response = requests.get(
                url,
                timeout=REQUEST_TIMEOUT,
                verify=False,
                allow_redirects=True,
                headers={"User-Agent": USER_AGENT, "Cache-Control": "no-cache"},
            )
        except requests.RequestException as exc:
            logger.debug("File verification request failed for %s: %s", url, exc)
            continue
        if response.status_code != 200:
            continue
        body = (response.text or "").strip()[:2048]
        if body == site.ownership_token:
            return True, f"Token found at {url}"
        if body:
            return False, f"{url} responded but the token did not match"
    return False, f"No matching token found at {FILE_PATH}"


def _check_dns(site) -> tuple[bool, str]:
    host = _host_from_site(site)
    names = [dns_record_name(host), f"_websentinel.{host}"]
    resolver = dns.resolver.Resolver()
    resolver.timeout = 5
    resolver.lifetime = 8
    expected = expected_dns_value(site.ownership_token)
    for name in names:
        try:
            answers = resolver.resolve(name, "TXT")
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
            continue
        except dns.exception.Timeout:
            logger.info("DNS verification timed out for %s", name)
            continue
        except dns.exception.DNSException as exc:
            logger.debug("DNS verification error for %s: %s", name, exc)
            continue
        for record in answers:
            try:
                candidate = b"".join(record.strings).decode("utf-8", "replace").strip()
            except AttributeError:
                candidate = str(record).strip('"')
            if candidate == expected or site.ownership_token in candidate:
                return True, f"TXT record found on {name}"
    return False, f"No TXT record with the token on {dns_record_name(host)}"


def verify_site(site, method: str = "auto") -> dict:
    """Run ownership verification and return a structured result.

    The caller is responsible for persisting the ``verified`` flag.
    """

    if site.is_local:
        return {
            "verified": True,
            "method": "local",
            "message": "Local lab target: ownership verification is not required.",
            "checks": [],
        }

    if method not in {"auto", "dns", "file"}:
        method = "auto"

    checks: list[dict] = []
    methods = ["file", "dns"] if method == "auto" else [method]

    for candidate in methods:
        try:
            ok, message = _fetch_file_token(site) if candidate == "file" else _check_dns(site)
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Unexpected verification failure for %s", site.hostname)
            ok, message = False, f"Verification error: {exc}"
        checks.append({"method": candidate, "ok": ok, "message": truncate(message, 300)})
        if ok:
            return {
                "verified": True,
                "method": candidate,
                "message": message,
                "checks": checks,
            }

    return {
        "verified": False,
        "method": None,
        "message": (
            "Ownership could not be proven. Publish the DNS TXT record or upload "
            "the verification file, then try again."
        ),
        "checks": checks,
    }
