#!/usr/bin/env python3
"""WebSentinel command line interface.

Designed for CI/CD pipelines:

    python cli.py scan https://example.com

Exit codes
    0   scan completed, score > 80 and no critical finding
    1   score <= 80, a critical finding exists, or the ownership gate refused
    2   authentication / connectivity / usage error

The CLI is a thin client over the HTTP API so the ownership gate cannot be
bypassed by running the scanner locally.
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import stat
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

DEFAULT_API = "http://localhost:8000"
CONFIG_DIR = Path(os.getenv("WEBSENTINEL_CONFIG_DIR", str(Path.home() / ".websentinel")))
CONFIG_FILE = CONFIG_DIR / "config.json"
REQUEST_TIMEOUT = 360

SEVERITY_RANK = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}


# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
def load_config() -> dict:
    try:
        if CONFIG_FILE.is_file():
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    return {}


def save_config(config: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")
    try:
        os.chmod(CONFIG_FILE, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass


def resolve_api(args: argparse.Namespace) -> str:
    return (
        args.api
        or os.getenv("WEBSENTINEL_API")
        or load_config().get("api")
        or DEFAULT_API
    ).rstrip("/")


def resolve_token(args: argparse.Namespace) -> str | None:
    return (
        getattr(args, "token", None)
        or os.getenv("WEBSENTINEL_TOKEN")
        or load_config().get("token")
    )


# --------------------------------------------------------------------------- #
# HTTP helpers
# --------------------------------------------------------------------------- #
def api_call(
    method: str,
    path: str,
    *,
    api: str,
    token: str | None = None,
    json_body: dict | None = None,
    timeout: int = REQUEST_TIMEOUT,
) -> requests.Response:
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        return requests.request(
            method,
            f"{api}/api{path}",
            headers=headers,
            json=json_body,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        fail(f"Cannot reach the WebSentinel API at {api}: {exc}", code=2)
        raise  # unreachable


def require_auth(args: argparse.Namespace) -> tuple[str, str]:
    api = resolve_api(args)
    token = resolve_token(args)
    if not token:
        fail(
            "Not signed in. Run `python cli.py login --email you@example.com` "
            "or pass --token / set WEBSENTINEL_TOKEN.",
            code=2,
        )
    return api, token


def fail(message: str, code: int = 2) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(code)


def handle_response(response: requests.Response, context: str) -> dict:
    if response.status_code == 401:
        fail("Authentication failed. Run `python cli.py login` again.", code=2)
    if response.status_code == 403:
        detail = response.json().get("detail", {})
        if isinstance(detail, dict) and detail.get("code") == "ownership_required":
            print_verification(detail.get("verification", {}), prefix="")
            fail("Ownership verification is required before scanning this domain.", code=1)
        fail(str(detail), code=1)
    if response.status_code >= 400:
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = response.text[:300]
        fail(f"{context} failed ({response.status_code}): {detail}", code=2)
    if response.status_code == 204:
        return {}
    return response.json()


# --------------------------------------------------------------------------- #
# Formatting
# --------------------------------------------------------------------------- #
def rule(char: str = "-", width: int = 68) -> str:
    return char * width


def print_verification(verification: dict, prefix: str = "  ") -> None:
    if not verification:
        return
    print()
    print(f"{prefix}Ownership verification for {verification.get('hostname', '')}")
    print(f"{prefix}{rule()}")
    dns = verification.get("dns", {})
    file_info = verification.get("file", {})
    print(f"{prefix}Option A - DNS TXT record")
    print(f"{prefix}  Name : {dns.get('name')}")
    print(f"{prefix}  Type : TXT")
    print(f"{prefix}  Value: {dns.get('value')}")
    print(f"{prefix}Option B - Hosted file")
    print(f"{prefix}  URL  : {file_info.get('url')}")
    print(f"{prefix}  Body : {file_info.get('content')}")
    print(f"{prefix}Then run: python cli.py verify {verification.get('site_id')}")
    print()


def print_sites(sites: list[dict]) -> None:
    if not sites:
        print("No sites registered yet. Add one with: python cli.py add https://example.com")
        return
    header = f"{'ID':>4}  {'STATUS':<9} {'SCORE':>5} {'GRADE':<5} {'URL'}"
    print(header)
    print(rule())
    for site in sites:
        status = "verified" if site.get("verified") else "pending"
        score = site.get("latest_score")
        score_text = str(score) if score is not None else "-"
        grade = site.get("latest_grade") or "-"
        print(f"{site['id']:>4}  {status:<9} {score_text:>5} {grade:<5} {site['url']}")
    verified = sum(1 for site in sites if site.get("verified"))
    print(rule())
    print(f"{len(sites)} site(s), {verified} verified, {len(sites) - verified} pending")


def print_scan(scan: dict) -> None:
    findings = sorted(
        scan.get("findings", []),
        key=lambda item: (-SEVERITY_RANK.get(item.get("severity", "info"), 0), -item.get("weight", 0)),
    )
    critical = [item for item in findings if item.get("severity") == "critical"]
    print()
    print(f"Target : site #{scan.get('site_id')}")
    print(f"Status : {scan.get('status')} in {scan.get('duration_ms', 0)} ms")
    print(f"Score  : {scan.get('score')} / 100   Grade {scan.get('grade')}")
    print(f"Failed : {len(findings)} check(s), {len(critical)} critical")
    print(rule())
    if scan.get("status") != "completed":
        print(f"Scan error: {scan.get('error')}")
        return
    if not findings:
        print("No findings. All implemented checks passed.")
    for finding in findings:
        severity = finding.get("severity", "info").upper()
        print(f"[{severity:<8}] {finding.get('title')}  (-{finding.get('weight')} pts)")
        if finding.get("evidence"):
            print(f"           evidence: {finding['evidence'][:160]}")
    print(rule())


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #
def cmd_status(args: argparse.Namespace) -> int:
    api = resolve_api(args)
    try:
        health = requests.get(f"{api}/api/health", timeout=10)
    except requests.RequestException as exc:
        fail(f"Cannot reach {api}: {exc}", code=2)
    if health.status_code != 200:
        fail(f"API unhealthy ({health.status_code})", code=2)
    print(f"API     : {api} ({health.json().get('status')})")
    token = resolve_token(args)
    if token:
        response = api_call("GET", "/auth/me", api=api, token=token, timeout=15)
        if response.status_code == 200:
            user = response.json()
            print(f"Signed in: {user.get('email')}")
        else:
            print("Signed in: no (token rejected)")
    else:
        print("Signed in: no")
    status = api_call("GET", "/system/status", api=api, token=token, timeout=15)
    if status.status_code == 200:
        payload = status.json()
        scheduler = payload.get("scheduler", {})
        print(f"Scheduler: {'running' if scheduler.get('running') else 'stopped'} "
              f"(every {scheduler.get('interval_hours')}h)")
        print(f"MailHog  : {payload.get('mailhog_url')}")
    return 0


def cmd_login(args: argparse.Namespace) -> int:
    api = resolve_api(args)
    email = args.email or input("Email: ").strip()
    password = args.password or getpass.getpass("Password: ")
    endpoint = "/auth/bootstrap" if args.bootstrap else "/auth/login"
    body = {"email": email, "password": password}
    if args.bootstrap:
        body["full_name"] = args.name or ""
    response = api_call("POST", endpoint, api=api, json_body=body, timeout=30)
    data = handle_response(response, "Login")
    config = load_config()
    config.update({"api": api, "token": data["access_token"], "email": data["user"]["email"]})
    save_config(config)
    print(f"Signed in as {data['user']['email']} via {api}")
    print(f"Credentials stored in {CONFIG_FILE}")
    return 0


def cmd_logout(args: argparse.Namespace) -> int:
    config = load_config()
    config.pop("token", None)
    save_config(config)
    print("Signed out (local token removed).")
    return 0


def cmd_sites(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    response = api_call("GET", "/sites", api=api, token=token)
    sites = handle_response(response, "List sites")
    if args.json:
        print(json.dumps(sites, indent=2))
    else:
        print_sites(sites)
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    response = api_call(
        "POST", "/sites", api=api, token=token, json_body={"url": args.url, "label": args.label or ""}
    )
    payload = handle_response(response, "Add site")
    site = payload["site"]
    print(f"Registered site #{site['id']}: {site['url']}")
    if site["verified"]:
        print("Status: verified (local lab target or previously proven).")
    else:
        print("Status: pending ownership verification.")
        print_verification(payload["verification"])
    return 0


def cmd_lab(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    response = api_call("POST", "/sites/lab", api=api, token=token)
    payload = handle_response(response, "Register lab targets")
    sites = payload.get("sites", [])
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    for site in sites:
        print(f"Lab target #{site['id']}: {site.get('display_url') or site['url']}")
    note = payload.get("note")
    if note:
        print(note)
    return 0


def _find_site(args: argparse.Namespace, api: str, token: str, target: str) -> dict | None:
    response = api_call("GET", "/sites", api=api, token=token)
    sites = handle_response(response, "List sites")
    if target.isdigit():
        for site in sites:
            if site["id"] == int(target):
                return site
        return None

    raw = target.strip().lower()
    if "://" not in raw:
        raw = "https://" + raw
    candidate = urlparse(raw if raw.endswith("/") else raw + "/")
    candidate_port = candidate.port or (443 if candidate.scheme == "https" else 80)

    for site in sites:
        if site["url"].lower().rstrip("/") == raw.rstrip("/"):
            return site
    for site in sites:
        if (
            site["hostname"] == (candidate.hostname or "")
            and int(site["port"]) == candidate_port
            and site["scheme"] == candidate.scheme
        ):
            return site
    # Fall back to a hostname-only match when the target carried no port.
    if candidate.port is None:
        for site in sites:
            if site["hostname"] == (candidate.hostname or ""):
                return site
    return None


def cmd_verify(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    site = _find_site(args, api, token, args.target)
    if site is None:
        fail(f"No registered site matches {args.target!r}. Add it first.", code=2)
    response = api_call(
        "POST",
        f"/sites/{site['id']}/verify",
        api=api,
        token=token,
        json_body={"method": args.method},
    )
    payload = handle_response(response, "Verify")
    if payload["verified"]:
        print(f"Verified {site['url']} via {payload['method']}.")
        return 0
    print(f"Verification failed for {site['url']}: {payload['message']}")
    for check in payload.get("checks", []):
        print(f"  - {check['method']}: {'ok' if check['ok'] else 'failed'} ({check['message']})")
    print_verification(payload.get("verification", {}))
    return 1


def cmd_scan(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    target = args.target
    site = _find_site(args, api, token, target)
    if site is None:
        if not target.startswith(("http://", "https://")):
            target = "https://" + target
        response = api_call(
            "POST", "/sites", api=api, token=token, json_body={"url": target, "label": "cli"}
        )
        payload = handle_response(response, "Add site")
        site = payload["site"]
        print(f"Registered new site #{site['id']} ({site['url']})")
        if not site["verified"] and not site["is_local"]:
            print_verification(payload["verification"])
            fail("Site is unverified; complete ownership verification and retry.", code=1)

    response = api_call(
        "POST",
        "/scans",
        api=api,
        token=token,
        json_body={"site_id": site["id"], "trigger": "cli"},
    )
    scan = handle_response(response, "Scan")

    if args.json:
        print(json.dumps(scan, indent=2))
    else:
        print_scan(scan)

    if scan.get("status") != "completed":
        return 2

    findings = scan.get("findings", [])
    has_critical = any(item.get("severity") == "critical" for item in findings)
    score = int(scan.get("score", 0))

    if has_critical:
        print("RESULT: FAIL (critical finding present)", file=sys.stderr)
        return 1
    if score <= 80:
        print(f"RESULT: FAIL (score {score} <= 80)", file=sys.stderr)
        return 1
    print(f"RESULT: PASS (score {score} > 80, no critical findings)", file=sys.stderr)
    return 0


def cmd_scan_all(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    response = api_call("POST", "/scans/run-all", api=api, token=token)
    payload = handle_response(response, "Scan all")
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Scanned {payload.get('scanned', 0)} site(s), skipped {payload.get('skipped', 0)} busy.")
        for scan in payload.get("scans", []):
            print(f"  site #{scan['site_id']}: {scan['score']}/100 ({scan['grade']})")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    site = _find_site(args, api, token, args.target)
    if site is None:
        fail(f"No registered site matches {args.target!r}.", code=2)

    if args.scan_id:
        path = f"/reports/scan/{args.scan_id}"
    else:
        latest = api_call("GET", f"/sites/{site['id']}/latest", api=api, token=token)
        scan_payload = handle_response(latest, "Fetch latest scan")
        path = f"/reports/scan/{scan_payload['scan']['id']}"

    response = api_call("GET", f"{path}?format=html", api=api, token=token)
    if response.status_code >= 400:
        handle_response(response, "Fetch report")
    output = response.text
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"Report written to {args.out}")
    else:
        print(output)
    return 0


def cmd_history(args: argparse.Namespace) -> int:
    api, token = require_auth(args)
    site = _find_site(args, api, token, args.target)
    if site is None:
        fail(f"No registered site matches {args.target!r}.", code=2)
    response = api_call("GET", f"/sites/{site['id']}/scans?limit={args.limit}", api=api, token=token)
    scans = handle_response(response, "Fetch history")
    if args.json:
        print(json.dumps(scans, indent=2))
        return 0
    print(f"{'SCAN':>6}  {'DATE':<21} {'SCORE':>5} {'GRADE':<5} TRIGGER")
    print(rule())
    for scan in scans:
        print(
            f"{scan['id']:>6}  {scan['created_at'][:19]:<21} "
            f"{scan['score']:>5} {scan['grade']:<5} {scan['trigger']}"
        )
    return 0


# --------------------------------------------------------------------------- #
# Parser
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="WebSentinel CLI - scan website security posture from the terminal.",
        epilog=(
            "Exit codes: 0 = pass (score > 80, no critical), "
            "1 = fail (score <= 80 or critical finding), 2 = error."
        ),
    )
    parser.add_argument("--api", help="API base URL (default: %(default)s)", default=None)
    parser.add_argument("--token", help="API token (or WEBSENTINEL_TOKEN)")
    parser.add_argument("--json", action="store_true", help="Machine-readable output where supported")
    subparsers = parser.add_subparsers(dest="command", required=True)

    status = subparsers.add_parser("status", help="Show API, session and scheduler status")
    status.set_defaults(func=cmd_status)

    login = subparsers.add_parser("login", help="Sign in and store the session token locally")
    login.add_argument("--email")
    login.add_argument("--password")
    login.add_argument("--bootstrap", action="store_true", help="Create the first account")
    login.add_argument("--name", help="Full name (bootstrap only)")
    login.set_defaults(func=cmd_login)

    logout = subparsers.add_parser("logout", help="Remove the stored session token")
    logout.set_defaults(func=cmd_logout)

    sites = subparsers.add_parser("sites", help="List registered sites")
    sites.set_defaults(func=cmd_sites)

    add = subparsers.add_parser("add", help="Register a site")
    add.add_argument("url")
    add.add_argument("--label", default="")
    add.set_defaults(func=cmd_add)

    lab = subparsers.add_parser("lab", help="Register the bundled Docker lab targets")
    lab.set_defaults(func=cmd_lab)

    verify = subparsers.add_parser("verify", help="Verify domain ownership")
    verify.add_argument("target", help="Site id or URL")
    verify.add_argument("--method", choices=["auto", "dns", "file"], default="auto")
    verify.set_defaults(func=cmd_verify)

    scan = subparsers.add_parser(
        "scan",
        help="Scan a site and exit non-zero when the posture is unacceptable",
    )
    scan.add_argument("target", help="URL or site id")
    scan.set_defaults(func=cmd_scan)

    scan_all = subparsers.add_parser("scan-all", help="Scan every verified site")
    scan_all.set_defaults(func=cmd_scan_all)

    report = subparsers.add_parser("report", help="Print or save the printable HTML report")
    report.add_argument("target", help="Site id or URL")
    report.add_argument("--out", help="Write the HTML report to this file")
    report.add_argument("--scan-id", type=int, help="Use a specific scan id")
    report.set_defaults(func=cmd_report)

    history = subparsers.add_parser("history", help="Show scan history for a site")
    history.add_argument("target", help="Site id or URL")
    history.add_argument("--limit", type=int, default=20)
    history.set_defaults(func=cmd_history)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
