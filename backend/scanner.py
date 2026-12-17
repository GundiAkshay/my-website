"""The scanning engine.

Six observation families are implemented:

1. Security headers, including value-level parsing of CSP/HSTS.
2. Cookie flags (Secure, HttpOnly, SameSite, __Host-/__Secure- prefixes).
3. TLS: protocol versions, weak cipher suites, certificate validity, via SSLyze
   with a standard-library fallback so a broken SSLyze build never blinds the
   scanner.
4. HTTP -> HTTPS redirect behaviour.
5. Exposed sensitive files (.env, .git/config, backup archives).
6. Mixed content on HTTPS pages.

The engine only observes. It never modifies the target, submits forms, or
authenticates. All requests are GETs with a clearly labelled user agent.
"""

from __future__ import annotations

import ipaddress
import logging
import re
import socket
import ssl
import time
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
import urllib3
from bs4 import BeautifulSoup

from backend import scorer
from backend.netguard import (
    TargetNotAllowedError,
    assert_target_allowed,
    is_local_hostname,
)
from backend.utils import normalize_url, origin_of, truncate

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning, module="ssl")

logger = logging.getLogger("websentinel.scanner")

USER_AGENT = "WebSentinel/1.0 (security posture scanner; contact: security@websentinel.local)"
MAX_HTML_BYTES = 2_000_000
EXPOSED_FILE_PATHS = ("/.env", "/.git/config", "/backup.zip")

WEAK_CIPHER_PATTERN = re.compile(
    r"(rc4|3des|des(?!-)|null|export|md5|anon|idea|seed)", re.IGNORECASE
)
VERSION_PATTERN = re.compile(r"\d+\.\d+(?:\.\d+)?")

# Sanity floor: removing these makes a policy meaningfully weaker.
CSP_UNSAFE_SOURCES = {"'unsafe-inline'", "unsafe-inline", "*"}
META_NAMESPACES = {"http://www.w3.org/", "http://www.w3.org", "https://www.w3.org/"}


class ScanError(RuntimeError):
    """Raised when the target cannot be scanned at all."""


@dataclass
class Issue:
    check_id: str
    title: str
    category: str
    severity: str
    description: str
    evidence: str = ""


@dataclass
class ScanReport:
    url: str
    final_url: str
    status_code: int
    issues: list[Issue]
    raw_data: dict[str, Any]
    duration_ms: int
    score: int
    grade: str
    findings: list[dict[str, Any]] = field(default_factory=list)

    @property
    def critical_count(self) -> int:
        return sum(1 for issue in self.issues if issue.severity == "critical")


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def _header(headers: Any, name: str) -> str | None:
    try:
        value = headers.get(name)
    except AttributeError:
        return None
    return value.strip() if isinstance(value, str) and value.strip() else None


def _parse_csp(value: str) -> dict[str, list[str]]:
    directives: dict[str, list[str]] = {}
    for part in value.split(";"):
        tokens = part.strip().split()
        if not tokens:
            continue
        directives[tokens[0].lower()] = [token.lower() for token in tokens[1:]]
    return directives


def _parse_cookie(raw: str) -> tuple[str, dict[str, str]]:
    parts = raw.split(";")
    pair = parts[0].strip()
    name = pair.split("=", 1)[0].strip()
    attributes: dict[str, str] = {}
    for part in parts[1:]:
        key, _, value = part.partition("=")
        attributes[key.strip().lower()] = value.strip()
    return name, attributes


def _mask_env(body: str) -> str:
    lines: list[str] = []
    for line in body.splitlines()[:4]:
        stripped = line.strip()
        if not stripped:
            continue
        if "=" in stripped and not stripped.startswith("#"):
            key = stripped.split("=", 1)[0]
            lines.append(f"{key}=***")
        else:
            lines.append(truncate(stripped, 60))
    return " | ".join(lines)


def _is_html(content_type: str) -> bool:
    return "html" in (content_type or "").lower()


def _cert_datetime(cert: Any, attribute: str) -> datetime | None:
    utc_attribute = f"{attribute}_utc"
    value = getattr(cert, utc_attribute, None)
    if value is None:
        value = getattr(cert, attribute, None)
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _name_to_str(name: Any) -> str:
    try:
        return name.rfc4514_string()
    except Exception:
        return str(name)


# --------------------------------------------------------------------------- #
# Scanner
# --------------------------------------------------------------------------- #
class WebsiteScanner:
    def __init__(
        self,
        url: str,
        timeout: int = 15,
        allow_private: bool = True,
        trust_env_proxies: bool = False,
    ):
        self.url = normalize_url(url)
        parsed = urlparse(self.url)
        self.scheme = parsed.scheme
        self.hostname = (parsed.hostname or "").lower()
        self.port = parsed.port or (443 if self.scheme == "https" else 80)
        self.timeout = timeout
        self.allow_private = allow_private
        self.is_local = is_local_hostname(self.hostname)
        self.session = requests.Session()
        self.session.trust_env = trust_env_proxies
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.5",
                "Connection": "close",
            }
        )

    # -- public ------------------------------------------------------------ #
    def run(self) -> ScanReport:
        start = time.perf_counter()
        try:
            assert_target_allowed(self.hostname, allow_private=self.allow_private)
        except TargetNotAllowedError as exc:
            raise ScanError(str(exc)) from exc

        issues: list[Issue] = []
        raw: dict[str, Any] = {
            "target": {
                "url": self.url,
                "hostname": self.hostname,
                "port": self.port,
                "scheme": self.scheme,
                "is_local": self.is_local,
            }
        }

        request_start = time.perf_counter()
        try:
            response = self.session.get(
                self.url,
                timeout=(min(10, self.timeout), self.timeout),
                verify=False,
                allow_redirects=True,
                stream=True,
            )
        except requests.exceptions.SSLError as exc:
            raise ScanError(f"TLS handshake failed: {truncate(str(exc), 240)}") from exc
        except requests.exceptions.ConnectionError as exc:
            raise ScanError(f"Connection failed: {truncate(str(exc), 240)}") from exc
        except requests.exceptions.Timeout as exc:
            raise ScanError(f"Timed out after {self.timeout}s") from exc
        except requests.exceptions.RequestException as exc:
            raise ScanError(f"Request failed: {truncate(str(exc), 240)}") from exc

        response_time_ms = int((time.perf_counter() - request_start) * 1000)

        try:
            content_type = response.headers.get("Content-Type", "")
            body_bytes = b""
            if _is_html(content_type):
                for chunk in response.iter_content(chunk_size=65536):
                    body_bytes += chunk
                    if len(body_bytes) >= MAX_HTML_BYTES:
                        break
            html = body_bytes.decode(response.encoding or "utf-8", "replace") if body_bytes else ""
        finally:
            response.close()

        final_url = response.url
        final_headers = response.headers
        redirect_chain = [
            {"status": item.status_code, "url": item.url, "location": item.headers.get("Location", "")}
            for item in response.history
        ]

        # 1. Headers -------------------------------------------------------- #
        issues.extend(self._check_headers(final_headers, final_url))

        # 2. Cookies -------------------------------------------------------- #
        cookie_headers: list[str] = []
        for item in [*response.history, response]:
            try:
                cookie_headers.extend(item.raw.headers.getlist("Set-Cookie"))
            except AttributeError:
                value = item.headers.get("Set-Cookie")
                if value:
                    cookie_headers.append(value)
        cookie_report = self._check_cookies(cookie_headers, final_url)
        issues.extend(cookie_report["issues"])

        # 3. Redirects ------------------------------------------------------ #
        redirect_result = self._check_redirects()
        issues.extend(redirect_result["issues"])

        # 4. TLS ------------------------------------------------------------ #
        tls_report: dict[str, Any] = {"evaluated": False}
        if urlparse(final_url).scheme == "https":
            tls_report = self._inspect_tls(urlparse(final_url).hostname or self.hostname,
                                           urlparse(final_url).port or 443)
            issues.extend(self._check_tls(tls_report))

        # 5. Exposed files -------------------------------------------------- #
        files_report = self._check_exposed_files(final_url)
        issues.extend(files_report["issues"])

        # 6. Mixed content -------------------------------------------------- #
        mixed_report: dict[str, Any] = {"evaluated": False, "urls": []}
        if urlparse(final_url).scheme == "https" and html:
            mixed_report = self._check_mixed_content(html, final_url)
            if mixed_report["urls"]:
                issues.append(
                    Issue(
                        check_id="mixed.content",
                        title="Mixed content on an HTTPS page",
                        category="Mixed Content",
                        severity="medium",
                        description=(
                            "The page loads subresources over plaintext HTTP. Browsers block "
                            "active mixed content and attackers on the network can tamper with "
                            "the rest, defeating the guarantees of HTTPS."
                        ),
                        evidence=", ".join(mixed_report["urls"][:5]),
                    )
                )

        issues = self._dedupe(issues)
        score, grade, sections = scorer.score_issues(issues)

        raw.update(
            {
                "http": {
                    "status_code": response.status_code,
                    "final_url": final_url,
                    "content_type": content_type,
                    "response_time_ms": response_time_ms,
                    "redirect_chain": redirect_chain,
                    "server": _header(final_headers, "Server"),
                },
                "headers": {key.lower(): value for key, value in final_headers.items()},
                "cookies": cookie_report["cookies"],
                "redirect": redirect_result["detail"],
                "tls": tls_report,
                "exposed_files": files_report["files"],
                "mixed_content": mixed_report,
                "sections": sections,
                "checks": {
                    "failed": len(issues),
                    "by_severity": scorer.severity_counts(
                        [{"severity": issue.severity} for issue in issues]
                    ),
                },
            }
        )

        duration_ms = int((time.perf_counter() - start) * 1000)
        return ScanReport(
            url=self.url,
            final_url=final_url,
            status_code=response.status_code,
            issues=issues,
            raw_data=raw,
            duration_ms=duration_ms,
            score=score,
            grade=grade,
            findings=scorer.build_findings(issues),
        )

    # -- headers ----------------------------------------------------------- #
    def _check_headers(self, headers: Any, final_url: str) -> list[Issue]:
        issues: list[Issue] = []
        https = urlparse(final_url).scheme == "https"

        csp = _header(headers, "Content-Security-Policy")
        if not csp:
            issues.append(
                Issue(
                    "header.csp.missing",
                    "Content-Security-Policy is missing",
                    "Headers",
                    "high",
                    "Without a CSP the browser will execute any injected script. A CSP is the "
                    "primary defence-in-depth control against XSS and data exfiltration.",
                )
            )
        else:
            directives = _parse_csp(csp)
            script_sources = directives.get("script-src", directives.get("default-src", []))
            style_sources = directives.get("style-src", directives.get("default-src", []))
            if "default-src" not in directives:
                issues.append(
                    Issue(
                        "header.csp.no-default-src",
                        "CSP has no default-src fallback",
                        "Headers",
                        "low",
                        "Directives without a default-src fallback silently allow more than "
                        "intended. Start policies with default-src 'self'.",
                        truncate(csp, 300),
                    )
                )
            if CSP_UNSAFE_SOURCES & set(script_sources) or CSP_UNSAFE_SOURCES & set(style_sources):
                issues.append(
                    Issue(
                        "header.csp.unsafe-inline",
                        "CSP allows inline scripts or styles",
                        "Headers",
                        "medium",
                        "'unsafe-inline' neuters the XSS protection CSP is meant to provide. "
                        "Use per-request nonces or hashes instead.",
                        truncate(csp, 300),
                    )
                )
            if "'unsafe-eval'" in script_sources:
                issues.append(
                    Issue(
                        "header.csp.unsafe-eval",
                        "CSP allows eval()",
                        "Headers",
                        "low",
                        "'unsafe-eval' permits string-to-code execution, which turns many DOM "
                        "injection bugs into script execution.",
                        truncate(csp, 300),
                    )
                )
            if "*" in script_sources or "*" in directives.get("default-src", []):
                issues.append(
                    Issue(
                        "header.csp.wildcard",
                        "CSP uses a wildcard source",
                        "Headers",
                        "medium",
                        "A wildcard script source lets an attacker host the payload on any "
                        "origin. Enumerate the exact hosts you depend on.",
                        truncate(csp, 300),
                    )
                )

        hsts = _header(headers, "Strict-Transport-Security")
        if https:
            if not hsts:
                issues.append(
                    Issue(
                        "header.hsts.missing",
                        "Strict-Transport-Security is missing",
                        "Headers",
                        "high",
                        "Without HSTS the first request can be downgraded to plaintext and "
                        "session cookies can be stolen by a network attacker.",
                    )
                )
            else:
                match = re.search(r"max-age\s*=\s*(\d+)", hsts, re.IGNORECASE)
                if not match:
                    issues.append(
                        Issue(
                            "header.hsts.invalid",
                            "HSTS header has no valid max-age",
                            "Headers",
                            "medium",
                            "Browsers ignore an HSTS policy without a max-age directive.",
                            truncate(hsts, 200),
                        )
                    )
                else:
                    max_age = int(match.group(1))
                    if max_age < 15_552_000:
                        issues.append(
                            Issue(
                                "header.hsts.short",
                                "HSTS max-age is shorter than 180 days",
                                "Headers",
                                "low",
                                f"max-age is {max_age} seconds. Use at least 31536000 (one year) "
                                "so the policy survives between visits.",
                                truncate(hsts, 200),
                            )
                        )
                    if "includesubdomains" not in hsts.lower():
                        issues.append(
                            Issue(
                                "header.hsts.no-subdomains",
                                "HSTS does not cover subdomains",
                                "Headers",
                                "low",
                                "A plaintext subdomain can be used to attack the parent domain's "
                                "cookies. Add includeSubDomains once every subdomain supports HTTPS.",
                                truncate(hsts, 200),
                            )
                        )

        xfo = _header(headers, "X-Frame-Options")
        csp_frame_ancestors = csp and "frame-ancestors" in _parse_csp(csp)
        if not xfo and not csp_frame_ancestors:
            issues.append(
                Issue(
                    "header.xfo.missing",
                    "Clickjacking protection is missing",
                    "Headers",
                    "medium",
                    "Neither X-Frame-Options nor CSP frame-ancestors is set, so the site can be "
                    "framed and overlaid to trick users into unintended actions.",
                )
            )
        elif xfo:
            normalised = xfo.strip().lower()
            if normalised not in {"deny", "sameorigin"}:
                issues.append(
                    Issue(
                        "header.xfo.invalid",
                        "X-Frame-Options has an invalid value",
                        "Headers",
                        "medium",
                        "Only DENY and SAMEORIGIN are honoured by modern browsers; ALLOW-FROM "
                        "was removed.",
                        truncate(xfo, 160),
                    )
                )

        xcto = _header(headers, "X-Content-Type-Options")
        if not xcto:
            issues.append(
                Issue(
                    "header.xcto.missing",
                    "X-Content-Type-Options is missing",
                    "Headers",
                    "medium",
                    "Without nosniff, browsers may sniff a response into a different content "
                    "type, enabling script execution from user-uploaded files.",
                )
            )
        elif xcto.strip().lower() != "nosniff":
            issues.append(
                Issue(
                    "header.xcto.invalid",
                    "X-Content-Type-Options is not nosniff",
                    "Headers",
                    "low",
                    "The only meaningful value is nosniff.",
                    truncate(xcto, 120),
                )
            )

        referrer = _header(headers, "Referrer-Policy")
        if not referrer:
            issues.append(
                Issue(
                    "header.referrer.missing",
                    "Referrer-Policy is missing",
                    "Headers",
                    "low",
                    "URLs (which may contain tokens) leak to third parties through the Referer "
                    "header without an explicit policy.",
                )
            )
        elif referrer.strip().lower() in {"unsafe-url", "no-referrer-when-downgrade"}:
            issues.append(
                Issue(
                    "header.referrer.unsafe",
                    "Referrer-Policy leaks full URLs",
                    "Headers",
                    "low",
                    "The configured policy sends full paths to cross-origin destinations.",
                    truncate(referrer, 120),
                )
            )

        if not _header(headers, "Permissions-Policy"):
            issues.append(
                Issue(
                    "header.permissions.missing",
                    "Permissions-Policy is missing",
                    "Headers",
                    "low",
                    "Powerful browser features (camera, microphone, geolocation) stay enabled for "
                    "the page and any embedded frame.",
                )
            )

        server = _header(headers, "Server")
        if server and VERSION_PATTERN.search(server):
            issues.append(
                Issue(
                    "header.server.disclosure",
                    "Server version is disclosed",
                    "Headers",
                    "info",
                    "Version banners let attackers match your deployment to known CVEs.",
                    truncate(server, 120),
                )
            )

        powered_by = _header(headers, "X-Powered-By")
        if powered_by:
            issues.append(
                Issue(
                    "header.powered-by",
                    "X-Powered-By discloses the application stack",
                    "Headers",
                    "info",
                    "Framework banners reduce the effort required to fingerprint the stack.",
                    truncate(powered_by, 120),
                )
            )

        return issues

    # -- cookies ----------------------------------------------------------- #
    def _check_cookies(self, raw_cookies: list[str], final_url: str) -> dict[str, Any]:
        https = urlparse(final_url).scheme == "https"
        parsed: list[dict[str, Any]] = []
        seen: set[str] = set()

        missing_secure: list[str] = []
        missing_httponly: list[str] = []
        missing_samesite: list[str] = []
        bad_samesite_none: list[str] = []

        for raw in raw_cookies:
            name, attrs = _parse_cookie(raw)
            if not name or name.lower() in seen:
                continue
            seen.add(name.lower())
            same_site = attrs.get("samesite", "")
            secure = "secure" in attrs
            parsed.append(
                {
                    "name": name,
                    "secure": secure,
                    "httponly": "httponly" in attrs,
                    "samesite": same_site or None,
                    "path": attrs.get("path"),
                    "domain": attrs.get("domain"),
                    "prefix": name.startswith("__Host-")
                    or name.startswith("__Secure-"),
                }
            )
            if https and not secure:
                missing_secure.append(name)
            if "httponly" not in attrs:
                missing_httponly.append(name)
            if not same_site:
                missing_samesite.append(name)
            elif same_site.lower() == "none" and not secure:
                bad_samesite_none.append(name)

        issues: list[Issue] = []
        if missing_secure:
            issues.append(
                Issue(
                    "cookie.secure",
                    "Cookies are missing the Secure flag",
                    "Cookies",
                    "high",
                    "Cookies sent without Secure travel over plaintext HTTP, where a network "
                    "attacker can capture the session.",
                    ", ".join(sorted(missing_secure)),
                )
            )
        if missing_httponly:
            issues.append(
                Issue(
                    "cookie.httponly",
                    "Cookies are missing the HttpOnly flag",
                    "Cookies",
                    "medium",
                    "HttpOnly blocks JavaScript from reading the cookie, removing the easiest "
                    "XSS-to-session-theft path.",
                    ", ".join(sorted(missing_httponly)),
                )
            )
        if missing_samesite:
            issues.append(
                Issue(
                    "cookie.samesite",
                    "Cookies do not declare SameSite",
                    "Cookies",
                    "low",
                    "Without a SameSite attribute, browsers apply permissive defaults that allow "
                    "cross-site requests to carry the cookie (CSRF exposure).",
                    ", ".join(sorted(missing_samesite)),
                )
            )
        if bad_samesite_none:
            issues.append(
                Issue(
                    "cookie.samesite-none-insecure",
                    "SameSite=None cookie without Secure",
                    "Cookies",
                    "medium",
                    "Browsers reject SameSite=None cookies that are not also Secure, so the "
                    "cookie silently fails while remaining interception-prone.",
                    ", ".join(sorted(bad_samesite_none)),
                )
            )

        return {"issues": issues, "cookies": parsed}

    # -- redirects --------------------------------------------------------- #
    def _check_redirects(self) -> dict[str, Any]:
        detail: dict[str, Any] = {"tested": [], "ok": True}
        issues: list[Issue] = []
        timeout = (min(8, self.timeout), self.timeout)

        def fetch(url: str) -> requests.Response | None:
            try:
                return self.session.get(
                    url, timeout=timeout, verify=False, allow_redirects=False, stream=True
                )
            except requests.RequestException:
                return None

        if self.scheme == "http":
            response = fetch(self.url)
            if response is None:
                return {"issues": issues, "detail": {**detail, "ok": False, "error": "unreachable"}}
            location = response.headers.get("Location", "")
            detail["tested"].append({"url": self.url, "status": response.status_code, "location": location})
            response.close()
            if 300 <= response.status_code < 400 and location.lower().startswith("https://"):
                detail["ok"] = True
            else:
                issues.append(
                    Issue(
                        "redirect.no-https",
                        "Plaintext HTTP is served without redirecting to HTTPS",
                        "Redirects",
                        "high",
                        "The target is reachable over HTTP and does not issue a permanent "
                        "redirect to HTTPS, so credentials and sessions can be intercepted.",
                        f"HTTP {response.status_code} {truncate(location, 120)}".strip(),
                    )
                )
            return {"issues": issues, "detail": detail}

        candidates = [f"http://{self.hostname}"]
        if self.port not in (80, 443):
            candidates.insert(0, f"http://{self.hostname}:{self.port}")

        reached_plaintext = False
        for candidate in candidates:
            response = fetch(candidate)
            if response is None:
                continue
            location = response.headers.get("Location", "")
            detail["tested"].append(
                {"url": candidate, "status": response.status_code, "location": location}
            )
            status = response.status_code
            response.close()
            if 300 <= status < 400 and location.lower().startswith("https://"):
                detail["ok"] = True
                return {"issues": issues, "detail": detail}
            if 200 <= status < 300:
                reached_plaintext = True
                issues.append(
                    Issue(
                        "redirect.plaintext-served",
                        "Plaintext HTTP serves content instead of redirecting",
                        "Redirects",
                        "medium",
                        "A plaintext listener returns a successful response. Even if the canonical "
                        "site is HTTPS, this endpoint can be used for downgrade attacks.",
                        f"{candidate} returned HTTP {status}",
                    )
                )
                break

        if not detail["tested"]:
            detail["note"] = "No plaintext HTTP listener was reachable on the standard ports."
        elif not issues and not detail["ok"]:
            detail["note"] = "Plaintext listener responded but did not redirect to HTTPS."
        else:
            detail["ok"] = detail["ok"] and not reached_plaintext
        return {"issues": issues, "detail": detail}

    # -- TLS --------------------------------------------------------------- #
    def _inspect_tls(self, hostname: str, port: int) -> dict[str, Any]:
        info: dict[str, Any] = {
            "evaluated": True,
            "engine": None,
            "protocols": {},
            "weak_ciphers": [],
            "certificate": None,
            "error": None,
        }

        sslyze_info = self._tls_via_sslyze(hostname, port)
        if sslyze_info:
            info.update(sslyze_info)
            info["engine"] = "sslyze"
        else:
            info["engine"] = "stdlib"
            info["protocols"] = self._probe_protocols(hostname, port)

        certificate = self._certificate_via_stdlib(hostname, port)
        if certificate:
            info["certificate"] = certificate
            # Trust can only be asserted by SSLyze's path validation; fall back to
            # the issuer==subject heuristic when SSLyze could not run.
            if info.get("trusted") is None:
                info["trusted"] = not certificate.get("self_signed", False)
        elif not info.get("certificate"):
            info["error"] = "Certificate could not be retrieved"

        return info

    def _tls_via_sslyze(self, hostname: str, port: int) -> dict[str, Any] | None:
        try:
            from sslyze import (
                Scanner,
                ServerNetworkLocation,
                ServerScanRequest,
                ServerScanStatusEnum,
            )
            from sslyze.plugins.scan_commands import ScanCommand
        except Exception as exc:  # pragma: no cover - optional dependency
            logger.warning("SSLyze import failed, falling back to stdlib TLS: %s", exc)
            return None

        try:
            location = ServerNetworkLocation(hostname=hostname, port=port)
            request = ServerScanRequest(
                server_location=location,
                scan_commands={
                    ScanCommand.CERTIFICATE_INFO,
                    ScanCommand.TLS_1_0_CIPHER_SUITES,
                    ScanCommand.TLS_1_1_CIPHER_SUITES,
                    ScanCommand.TLS_1_2_CIPHER_SUITES,
                    ScanCommand.TLS_1_3_CIPHER_SUITES,
                },
            )
            scanner = Scanner(per_server_concurrent_connections_limit=2)
            scanner.queue_scans([request])
            result = None
            for candidate in scanner.get_results():
                result = candidate
        except Exception as exc:
            logger.warning("SSLyze scan failed for %s:%s (%s)", hostname, port, exc)
            return None

        if result is None or result.scan_status != ServerScanStatusEnum.COMPLETED or not result.scan_result:
            return None

        info: dict[str, Any] = {"protocols": {}, "weak_ciphers": [], "certificate": None}
        mapping = {
            "TLSv1.0": getattr(result.scan_result, "tls_1_0_cipher_suites", None),
            "TLSv1.1": getattr(result.scan_result, "tls_1_1_cipher_suites", None),
            "TLSv1.2": getattr(result.scan_result, "tls_1_2_cipher_suites", None),
            "TLSv1.3": getattr(result.scan_result, "tls_1_3_cipher_suites", None),
        }
        any_attempt = False
        for protocol, attempt in mapping.items():
            if attempt is None or attempt.result is None:
                info["protocols"][protocol] = False
                continue
            any_attempt = True
            accepted = list(getattr(attempt.result, "accepted_cipher_suites", []) or [])
            info["protocols"][protocol] = bool(accepted)
            for entry in accepted:
                suite = getattr(entry, "cipher_suite", None)
                if suite is None:
                    continue
                name = getattr(suite, "openssl_name", None) or getattr(suite, "name", "")
                key_size = int(getattr(suite, "key_size", 0) or 0)
                if WEAK_CIPHER_PATTERN.search(name) or (key_size and key_size < 128):
                    if name not in info["weak_ciphers"]:
                        info["weak_ciphers"].append(name)

        if not any_attempt:
            return None

        cert_attempt = getattr(result.scan_result, "certificate_info", None)
        if cert_attempt and cert_attempt.result:
            deployments = getattr(cert_attempt.result, "certificate_deployments", []) or []
            if deployments:
                deployment = deployments[0]
                chain = getattr(deployment, "received_certificate_chain", []) or []
                if chain:
                    info["certificate"] = self._describe_certificate(chain[0])
                    validations = getattr(deployment, "path_validation_results", []) or []
                    trusted = any(
                        getattr(validation, "verified_certificate_chain", None)
                        for validation in validations
                    )
                    info["trusted"] = bool(trusted)

        return info

    def _describe_certificate(self, cert: Any) -> dict[str, Any]:
        not_before = _cert_datetime(cert, "not_valid_before")
        not_after = _cert_datetime(cert, "not_valid_after")
        now = datetime.now(timezone.utc)
        days_remaining = int((not_after - now).total_seconds() // 86400) if not_after else None
        sans: list[str] = []
        try:
            from cryptography import x509
            from cryptography.x509.oid import ExtensionOID

            extension = cert.extensions.get_extension_for_oid(
                ExtensionOID.SUBJECT_ALTERNATIVE_NAME
            )
            sans = list(extension.value.get_values_for_type(x509.DNSName))
        except Exception:
            pass

        subject = _name_to_str(cert.subject)
        issuer = _name_to_str(cert.issuer)
        return {
            "subject": subject,
            "issuer": issuer,
            "not_before": not_before.isoformat() if not_before else None,
            "not_after": not_after.isoformat() if not_after else None,
            "days_remaining": days_remaining,
            "self_signed": subject == issuer,
            "san": sans,
            "serial": format(cert.serial_number, "x"),
        }

    def _tls_context(self, version: ssl.TLSVersion | None = None) -> ssl.SSLContext:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        try:
            context.set_ciphers("ALL:@SECLEVEL=0")
        except ssl.SSLError:
            pass
        if version is not None:
            try:
                context.minimum_version = version
                context.maximum_version = version
            except (ValueError, ssl.SSLError):
                pass
        return context

    def _probe_protocols(self, hostname: str, port: int) -> dict[str, bool]:
        results: dict[str, bool] = {}
        versions = {
            "TLSv1.0": ssl.TLSVersion.TLSv1,
            "TLSv1.1": ssl.TLSVersion.TLSv1_1,
            "TLSv1.2": ssl.TLSVersion.TLSv1_2,
            "TLSv1.3": ssl.TLSVersion.TLSv1_3,
        }
        server_name = hostname
        try:
            ipaddress.ip_address(hostname)
            server_name = None  # type: ignore[assignment]
        except ValueError:
            pass

        for label, version in versions.items():
            context = self._tls_context(version)
            try:
                with socket.create_connection((hostname, port), timeout=min(6, self.timeout)) as sock:
                    with context.wrap_socket(sock, server_hostname=server_name):
                        results[label] = True
            except (ssl.SSLError, OSError, ValueError):
                results[label] = False
        return results

    def _certificate_via_stdlib(self, hostname: str, port: int) -> dict[str, Any] | None:
        context = self._tls_context()
        server_name = hostname
        try:
            ipaddress.ip_address(hostname)
            server_name = None  # type: ignore[assignment]
        except ValueError:
            pass
        try:
            with socket.create_connection((hostname, port), timeout=min(8, self.timeout)) as sock:
                with context.wrap_socket(sock, server_hostname=server_name) as tls:
                    der = tls.getpeercert(binary_form=True)
                    cipher = tls.cipher()
        except (ssl.SSLError, OSError, ValueError) as exc:
            logger.debug("stdlib TLS certificate fetch failed for %s:%s (%s)", hostname, port, exc)
            return None

        if not der:
            return None
        try:
            from cryptography import x509

            cert = x509.load_der_x509_certificate(der)
        except Exception as exc:
            logger.debug("Certificate parse failed: %s", exc)
            return None

        described = self._describe_certificate(cert)
        if cipher:
            described["negotiated_cipher"] = cipher[0]
        return described

    def _check_tls(self, tls: dict[str, Any]) -> list[Issue]:
        issues: list[Issue] = []

        if tls.get("error") and not tls.get("protocols"):
            issues.append(
                Issue(
                    "tls.unavailable",
                    "TLS endpoint could not be inspected",
                    "TLS",
                    "high",
                    "The HTTPS listener did not complete the TLS checks. This usually means it "
                    "is misconfigured or only serves an obsolete protocol.",
                    truncate(str(tls.get("error")), 200),
                )
            )
            return issues

        protocols = tls.get("protocols") or {}
        legacy = [name for name in ("TLSv1.0", "TLSv1.1") if protocols.get(name)]
        if legacy:
            issues.append(
                Issue(
                    "tls.protocol.legacy",
                    "Legacy TLS protocols are enabled",
                    "TLS",
                    "high",
                    f"{', '.join(legacy)} negotiated successfully. These versions have known "
                    "protocol-level weaknesses and are prohibited by PCI DSS.",
                    f"Accepted: {', '.join(legacy)}",
                )
            )

        modern = [name for name in ("TLSv1.2", "TLSv1.3") if protocols.get(name)]
        if protocols and not modern:
            issues.append(
                Issue(
                    "tls.protocol.legacy",
                    "Only legacy TLS protocols are offered",
                    "TLS",
                    "critical",
                    "Neither TLS 1.2 nor TLS 1.3 completed a handshake, so every client is "
                    "forced onto a deprecated protocol.",
                    f"Protocols probed: {protocols}",
                )
            )

        weak = tls.get("weak_ciphers") or []
        if weak:
            issues.append(
                Issue(
                    "tls.cipher.weak",
                    "Weak cipher suites are accepted",
                    "TLS",
                    "high",
                    "The server negotiates cipher suites with known cryptographic weaknesses.",
                    ", ".join(weak[:8]),
                )
            )

        certificate = tls.get("certificate")
        if certificate:
            days = certificate.get("days_remaining")
            if days is not None and days < 0:
                issues.append(
                    Issue(
                        "tls.cert.expired",
                        "TLS certificate has expired",
                        "TLS",
                        "critical",
                        "Every browser shows an interstitial for an expired certificate, training "
                        "users to click through warnings and breaking API clients.",
                        f"Expired {abs(days)} days ago ({certificate.get('not_after')})",
                    )
                )
            elif days is not None and days < 30:
                issues.append(
                    Issue(
                        "tls.cert.expiring",
                        "TLS certificate expires soon",
                        "TLS",
                        "medium",
                        "The certificate expires in under 30 days. Automated renewal is either "
                        "missing or failing.",
                        f"{days} days remaining ({certificate.get('not_after')})",
                    )
                )
            if certificate.get("self_signed") and not self.is_local:
                issues.append(
                    Issue(
                        "tls.cert.self-signed",
                        "TLS certificate is self-signed",
                        "TLS",
                        "medium",
                        "A self-signed certificate cannot be validated by clients, so users see "
                        "warnings or clients disable certificate verification entirely.",
                        truncate(certificate.get("issuer", ""), 200),
                    )
                )
        return issues

    # -- exposed files ----------------------------------------------------- #
    def _check_exposed_files(self, final_url: str) -> dict[str, Any]:
        origin = origin_of(final_url)
        timeout = (min(8, self.timeout), self.timeout)
        results: list[dict[str, Any]] = []
        issues: list[Issue] = []

        for path in EXPOSED_FILE_PATHS:
            url = origin + path
            record: dict[str, Any] = {"path": path, "url": url, "status": None, "exposed": False}
            try:
                response = self.session.get(
                    url,
                    timeout=timeout,
                    verify=False,
                    allow_redirects=False,
                    stream=True,
                    headers={"Accept": "*/*"},
                )
            except requests.RequestException as exc:
                record["error"] = truncate(str(exc), 160)
                results.append(record)
                continue

            try:
                record["status"] = response.status_code
                content_type = response.headers.get("Content-Type", "")
                record["content_type"] = content_type
                chunk = next(response.iter_content(chunk_size=4096), b"") or b""
            finally:
                response.close()

            if response.status_code != 200 or not chunk:
                results.append(record)
                continue

            exposed = False
            evidence = ""
            if path == "/.env":
                text = chunk.decode("utf-8", "replace")
                assignments = re.findall(r"(?m)^[A-Za-z_][A-Za-z0-9_]*\s*=", text)
                if assignments and "<html" not in text[:400].lower():
                    exposed = True
                    evidence = _mask_env(text)
            elif path == "/.git/config":
                text = chunk.decode("utf-8", "replace")
                if "[core]" in text and "repositoryformatversion" in text:
                    exposed = True
                    evidence = truncate(text.replace("\n", " "), 160)
            elif path == "/backup.zip":
                if chunk[:4] == b"PK\x03\x04":
                    exposed = True
                    size = response.headers.get("Content-Length")
                    evidence = f"ZIP signature present, Content-Length={size or 'unknown'}"

            if exposed:
                record["exposed"] = True
                record["evidence"] = evidence
                if path == "/.env":
                    issues.append(
                        Issue(
                            "files.env",
                            "Environment file is publicly readable",
                            "Exposed Files",
                            "critical",
                            "A .env file is served from the web root. It typically contains "
                            "database credentials, API keys and signing secrets, which means full "
                            "compromise rather than a theoretical information leak.",
                            evidence,
                        )
                    )
                elif path == "/.git/config":
                    issues.append(
                        Issue(
                            "files.git",
                            "Git repository metadata is exposed",
                            "Exposed Files",
                            "critical",
                            "The .git directory is served, allowing the repository to be "
                            "reconstructed and source, secrets and history to be recovered.",
                            evidence,
                        )
                    )
                else:
                    issues.append(
                        Issue(
                            "files.backup",
                            "Backup archive is publicly downloadable",
                            "Exposed Files",
                            "high",
                            "A backup archive is reachable from the internet. Archives routinely "
                            "contain source, database dumps and credentials.",
                            evidence,
                        )
                    )
            results.append(record)

        return {"files": results, "issues": issues}

    # -- mixed content ----------------------------------------------------- #
    def _check_mixed_content(self, html: str, final_url: str) -> dict[str, Any]:
        urls: list[str] = []
        try:
            soup = BeautifulSoup(html, "html.parser")
        except Exception:
            soup = None

        if soup is not None:
            for tag in soup.find_all(True):
                for attribute in ("src", "href", "action", "data", "poster", "srcset"):
                    value = tag.get(attribute)
                    if not value or not isinstance(value, str):
                        continue
                    for candidate in re.split(r",\s*", value) if attribute == "srcset" else [value]:
                        candidate = candidate.strip()
                        if candidate.startswith("http://") and not candidate.startswith(
                            tuple(META_NAMESPACES)
                        ):
                            absolute = urljoin(final_url, candidate)
                            if absolute not in urls:
                                urls.append(absolute)
            for style in soup.find_all(style=True):
                for match in re.findall(r"url\(\s*['\"]?(http://[^'\")]+)", style["style"]):
                    if match not in urls:
                        urls.append(match)
            for style_block in soup.find_all("style"):
                if style_block.string:
                    for match in re.findall(r"url\(\s*['\"]?(http://[^'\")]+)", style_block.string):
                        if match not in urls:
                            urls.append(match)

        return {"evaluated": True, "urls": urls[:50], "count": len(urls)}

    # -- utilities --------------------------------------------------------- #
    @staticmethod
    def _dedupe(issues: list[Issue]) -> list[Issue]:
        seen: dict[str, Issue] = {}
        for issue in issues:
            existing = seen.get(issue.check_id)
            if existing is None:
                seen[issue.check_id] = issue
            elif not existing.evidence and issue.evidence:
                seen[issue.check_id] = issue
            elif issue.severity != existing.severity:
                # Keep the most severe instance of a duplicated check.
                if scorer.severity_rank(issue.severity) > scorer.severity_rank(existing.severity):
                    seen[issue.check_id] = issue
        return list(seen.values())


def scan(url: str, timeout: int = 15, allow_private: bool = True) -> ScanReport:
    """Convenience wrapper used by tests and ad-hoc tooling."""

    return WebsiteScanner(url, timeout=timeout, allow_private=allow_private).run()
