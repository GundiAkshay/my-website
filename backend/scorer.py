"""Scoring, grading and remediation mapping.

Every issue the scanner emits carries a stable ``check_id``. This module owns
the single source of truth for:

* how much a failed check costs (weight),
* how urgent it is (severity),
* the exact Nginx and Apache configuration needed to fix it.

Keeping remediation next to the score means the UI, the CLI and the PDF report
can never disagree about what "fixed" looks like.
"""

from __future__ import annotations

from typing import Any

SEVERITY_ORDER = {"critical": 5, "high": 4, "medium": 3, "low": 2, "info": 1}
SEVERITY_LABELS = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
    "info": "Informational",
}

#: Penalty applied to the 100-point posture score, per failed check.
WEIGHTS: dict[str, int] = {
    # Headers ---------------------------------------------------------------
    "header.csp.missing": 10,
    "header.csp.unsafe-inline": 4,
    "header.csp.unsafe-eval": 3,
    "header.csp.wildcard": 4,
    "header.csp.no-default-src": 2,
    "header.hsts.missing": 8,
    "header.hsts.short": 3,
    "header.hsts.invalid": 3,
    "header.hsts.no-subdomains": 1,
    "header.xfo.missing": 5,
    "header.xfo.invalid": 3,
    "header.xcto.missing": 4,
    "header.xcto.invalid": 2,
    "header.referrer.missing": 3,
    "header.referrer.unsafe": 2,
    "header.permissions.missing": 2,
    "header.server.disclosure": 1,
    "header.powered-by": 1,
    # Cookies ---------------------------------------------------------------
    "cookie.secure": 4,
    "cookie.httponly": 3,
    "cookie.samesite": 2,
    "cookie.samesite-none-insecure": 3,
    # TLS -------------------------------------------------------------------
    "tls.protocol.legacy": 8,
    "tls.cipher.weak": 5,
    "tls.cert.expiring": 6,
    "tls.cert.expired": 10,
    "tls.cert.self-signed": 3,
    "tls.unavailable": 6,
    # Redirects -------------------------------------------------------------
    "redirect.no-https": 6,
    "redirect.plaintext-served": 5,
    # Exposed files ---------------------------------------------------------
    "files.env": 12,
    "files.git": 10,
    "files.backup": 8,
    # Mixed content ---------------------------------------------------------
    "mixed.content": 5,
}

DEFAULT_WEIGHT = 2

#: Category ceiling used for the per-section breakdown in reports.
CATEGORY_MAXIMUMS: dict[str, int] = {
    "Headers": 35,
    "Cookies": 12,
    "TLS": 32,
    "Redirects": 11,
    "Exposed Files": 30,
    "Mixed Content": 5,
}

TLS_PROTOCOLS_FIX_NGINX = """\
# /etc/nginx/conf.d/site.conf  ->  inside the server { } block
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers 'ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305';
ssl_prefer_server_ciphers off;
ssl_session_tickets off;
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 1d;"""

TLS_PROTOCOLS_FIX_APACHE = """\
# /etc/apache2/conf-enabled/ssl-params.conf  (or httpd-ssl.conf)
SSLProtocol -all +TLSv1.2 +TLSv1.3
SSLCipherSuite ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305
SSLHonorCipherOrder off
SSLSessionTickets off"""

CERT_RENEW_FIX_NGINX = """\
# Issue/renew with Let's Encrypt (Certbot's Nginx plugin rewrites ssl_certificate for you)
sudo certbot --nginx -d example.com -d www.example.com
# Automated renewal is installed as a systemd timer; verify it non-interactively
sudo certbot renew --dry-run
# Reload Nginx after a successful renewal (deploy hook)
# /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
#!/bin/sh
systemctl reload nginx"""

CERT_RENEW_FIX_APACHE = """\
# Issue/renew with Let's Encrypt (Certbot's Apache plugin manages the vhost)
sudo certbot --apache -d example.com -d www.example.com
# Automated renewal is installed as a systemd timer; verify it non-interactively
sudo certbot renew --dry-run
# Reload Apache after a successful renewal (deploy hook)
# /etc/letsencrypt/renewal-hooks/deploy/reload-apache.sh
#!/bin/sh
systemctl reload apache2"""

SELF_SIGNED_FIX_NGINX = """\
# Replace the self-signed certificate with a publicly trusted one
# /etc/nginx/conf.d/site.conf
ssl_certificate     /etc/letsencrypt/live/example.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
ssl_trusted_certificate /etc/letsencrypt/live/example.com/chain.pem;
# Then: sudo certbot renew --dry-run && sudo nginx -t && sudo systemctl reload nginx"""

SELF_SIGNED_FIX_APACHE = """\
# Replace the self-signed certificate with a publicly trusted one
SSLCertificateFile      /etc/letsencrypt/live/example.com/fullchain.pem
SSLCertificateKeyFile   /etc/letsencrypt/live/example.com/privkey.pem
SSLCertificateChainFile /etc/letsencrypt/live/example.com/chain.pem
# Then: sudo certbot renew --dry-run && sudo apachectl configtest && sudo systemctl reload apache2"""

TLS_UNAVAILABLE_FIX_NGINX = """\
# Terminate TLS in Nginx and make sure the 443 listener exists
server {
    listen 443 ssl;
    http2 on;
    server_name example.com;
    ssl_certificate     /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
}"""

TLS_UNAVAILABLE_FIX_APACHE = """\
# Enable the SSL module and the TLS virtual host
sudo a2enmod ssl
<VirtualHost *:443>
    ServerName example.com
    SSLEngine on
    SSLCertificateFile    /etc/letsencrypt/live/example.com/fullchain.pem
    SSLCertificateKeyFile /etc/letsencrypt/live/example.com/privkey.pem
    SSLProtocol -all +TLSv1.2 +TLSv1.3
</VirtualHost>"""

REDIRECT_FIX_NGINX = """\
# /etc/nginx/conf.d/site.conf  ->  one dedicated plaintext server block
server {
    listen 80;
    listen [::]:80;
    server_name example.com www.example.com;
    return 301 https://$host$request_uri;
}"""

REDIRECT_FIX_APACHE = """\
# /etc/apache2/sites-available/000-default.conf
<VirtualHost *:80>
    ServerName example.com
    ServerAlias www.example.com
    RewriteEngine On
    RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [R=301,L]
</VirtualHost>"""

FILES_ENV_FIX_NGINX = """\
# /etc/nginx/conf.d/site.conf  ->  inside the server { } block
location = /.env            { deny all; access_log off; log_not_found off; }
location ~ /\\.env          { deny all; access_log off; log_not_found off; }
location ~ /\\.(git|svn|hg)  { deny all; access_log off; log_not_found off; }
# Belt and braces: never serve dotfiles except ACME challenges
location ~ /\\.(?!well-known/) { deny all; }"""

FILES_ENV_FIX_APACHE = """\
# /etc/apache2/sites-available/000-default.conf  ->  inside <Directory /var/www/html>
<FilesMatch "^\\.env(\\..*)?$">
    Require all denied
</FilesMatch>
RedirectMatch 404 /\\.[Gg][Ii][Tt](/|$)
# Never publish environment files from the document root at all:
#   mv .env /etc/myapp/.env && chmod 600 /etc/myapp/.env"""

FILES_GIT_FIX_NGINX = """\
# /etc/nginx/conf.d/site.conf  ->  inside the server { } block
location ~ /\\.git(/|$)      { deny all; access_log off; log_not_found off; }
location ~ /\\.(svn|hg)(/|$) { deny all; access_log off; log_not_found off; }
# Also confirm the repository was never deployed:
#   find /usr/share/nginx/html -name '.git' -maxdepth 3"""

FILES_GIT_FIX_APACHE = """\
# /etc/apache2/sites-available/000-default.conf  ->  inside <Directory /var/www/html>
RedirectMatch 404 /\\.git(/|$)
RedirectMatch 404 /\\.svn(/|$)
<FilesMatch "^(HEAD|config|index|packed-refs)$">
    Require all denied
</FilesMatch>"""

FILES_BACKUP_FIX_NGINX = """\
# /etc/nginx/conf.d/site.conf  ->  inside the server { } block
location ~* /(backup|backups|db|database|dump|www|site)\\.(zip|tar|tar\\.gz|tgz|gz|sql|7z|rar)$ {
    deny all;
    access_log off;
    log_not_found off;
}
# Better: remove archives from the web root entirely
#   mkdir -p /var/backups/private && mv /usr/share/nginx/html/*.zip /var/backups/private/"""

FILES_BACKUP_FIX_APACHE = """\
# /etc/apache2/sites-available/000-default.conf  ->  inside <Directory /var/www/html>
<FilesMatch "\\.(zip|tar|tar\\.gz|tgz|gz|sql|7z|rar|bak|old)$">
    Require all denied
</FilesMatch>
# Better: move archives outside the document root
#   mkdir -p /var/backups/private && mv /var/www/html/*.zip /var/backups/private/"""

COOKIE_FIX_NGINX = """\
# Nginx >= 1.19.3: rewrite flags on proxied Set-Cookie headers
proxy_cookie_flags ~ secure httponly samesite=lax;
# If you are on an older Nginx, append flags manually instead:
# proxy_cookie_path / "/; Secure; HttpOnly; SameSite=Lax";
# If Nginx does not proxy the app (static TLS terminator only), set the flags
# in the application itself, e.g. Flask:
#   SESSION_COOKIE_SECURE = True
#   SESSION_COOKIE_HTTPONLY = True
#   SESSION_COOKIE_SAMESITE = "Lax\""""

COOKIE_FIX_APACHE = """\
# mod_headers must be enabled: sudo a2enmod headers
Header always edit Set-Cookie "^(.+)$" "$1; Secure; HttpOnly; SameSite=Lax"
# Ensure you do not duplicate flags that the application already sets.
# If Apache is not proxying the app, set the flags in the application, e.g.
# Django:
#   SESSION_COOKIE_SECURE = True
#   SESSION_COOKIE_HTTPONLY = True
#   SESSION_COOKIE_SAMESITE = "Lax\""""

SAMESITE_NONE_FIX_NGINX = """\
# SameSite=None is only valid together with Secure. Prefer Lax unless the
# cookie is genuinely required in a third-party context.
proxy_cookie_flags ~ secure httponly samesite=lax;
# If a cross-site cookie is truly required:
# proxy_cookie_flags ~ secure httponly samesite=none;"""

SAMESITE_NONE_FIX_APACHE = """\
# SameSite=None requires Secure. Prefer Lax unless a third-party context needs it.
Header always edit Set-Cookie "^(.+)$" "$1; Secure; HttpOnly; SameSite=Lax"
# For a genuinely cross-site cookie:
# Header always edit Set-Cookie "^(.+)$" "$1; Secure; HttpOnly; SameSite=None\""""

MIXED_CONTENT_FIX_NGINX = """\
# 1. Force browsers to upgrade insecure subresources on this page
add_header Content-Security-Policy "default-src 'self'; upgrade-insecure-requests" always;
# 2. Change every http:// reference in templates to https:// (or relative URLs)
# 3. Keep HSTS on so the upgrade sticks after the first visit
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;"""

MIXED_CONTENT_FIX_APACHE = """\
# 1. Force browsers to upgrade insecure subresources on this page
Header always set Content-Security-Policy "default-src 'self'; upgrade-insecure-requests"
# 2. Change every http:// reference in templates to https:// (or relative URLs)
# 3. Keep HSTS on so the upgrade sticks after the first visit
Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains\""""

SERVER_DISCLOSURE_FIX_NGINX = """\
# /etc/nginx/nginx.conf  ->  inside the http { } block
server_tokens off;
# Optional: strip upstream version banners
proxy_hide_header X-Powered-By;
proxy_hide_header Server;"""

SERVER_DISCLOSURE_FIX_APACHE = """\
# /etc/apache2/conf-enabled/security.conf
ServerTokens Prod
ServerSignature Off
# Also hide application banners
Header always unset X-Powered-By
Header always unset X-AspNet-Version"""

FIXES: dict[str, dict[str, str]] = {
    "header.csp.missing": {
        "nginx": """\
# /etc/nginx/conf.d/site.conf  ->  inside the server { } block
add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; upgrade-insecure-requests" always;""",
        "apache": """\
# /etc/apache2/sites-available/000-default.conf  ->  inside <VirtualHost>
# Requires mod_headers: sudo a2enmod headers
Header always set Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; upgrade-insecure-requests\"""",
    },
    "header.csp.unsafe-inline": {
        "nginx": """\
# Replace 'unsafe-inline' with a per-request nonce.
# /etc/nginx/conf.d/site.conf  ->  inside the server { } block
set $csp_nonce $request_id;
add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'nonce-$csp_nonce'; style-src 'self' 'nonce-$csp_nonce'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'" always;
# Emit the same nonce into templates:  <script nonce="{{ csp_nonce }}">""",
        "apache": """\
# Replace 'unsafe-inline' with a per-request nonce (mod_unique_id provides UNIQUE_ID).
# Requires mod_headers + mod_unique_id.
Header always set Content-Security-Policy "default-src 'self'; script-src 'self' 'nonce-%{UNIQUE_ID}e'; style-src 'self' 'nonce-%{UNIQUE_ID}e'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
# Emit the same nonce into templates: <script nonce="<?php echo $_SERVER['UNIQUE_ID']; ?>">""",
    },
    "header.csp.unsafe-eval": {
        "nginx": """\
# Remove 'unsafe-eval' and refactor the code paths that rely on eval()/new Function().
# If a third-party bundle needs it, isolate that bundle behind its own origin.
add_header Content-Security-Policy "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'" always;""",
        "apache": """\
# Remove 'unsafe-eval' and refactor the code paths that rely on eval()/new Function().
Header always set Content-Security-Policy "default-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none\"""",
    },
    "header.csp.wildcard": {
        "nginx": """\
# Replace the wildcard source with an explicit allowlist of origins.
add_header Content-Security-Policy "default-src 'self'; script-src 'self' https://cdn.example.com; img-src 'self' https://images.example.com data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'" always;""",
        "apache": """\
# Replace the wildcard source with an explicit allowlist of origins.
Header always set Content-Security-Policy "default-src 'self'; script-src 'self' https://cdn.example.com; img-src 'self' https://images.example.com data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none\"""",
    },
    "header.csp.no-default-src": {
        "nginx": """\
# Start the policy with default-src as the fallback for every directive.
add_header Content-Security-Policy "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'" always;""",
        "apache": """\
# Start the policy with default-src as the fallback for every directive.
Header always set Content-Security-Policy "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none\"""",
    },
    "header.hsts.missing": {
        "nginx": """\
# /etc/nginx/conf.d/site.conf  ->  inside the HTTPS server { } block ONLY
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;""",
        "apache": """\
# /etc/apache2/sites-available/000-default-ssl.conf  ->  inside <VirtualHost *:443>
# Requires mod_headers.
Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains\"""",
    },
    "header.hsts.short": {
        "nginx": """\
# Increase max-age to at least one year (31536000 seconds).
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;""",
        "apache": """\
# Increase max-age to at least one year (31536000 seconds).
Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains\"""",
    },
    "header.hsts.invalid": {
        "nginx": """\
# HSTS must be a max-age= directive in seconds.
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;""",
        "apache": """\
# HSTS must be a max-age= directive in seconds.
Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains\"""",
    },
    "header.hsts.no-subdomains": {
        "nginx": """\
# Cover every subdomain so a plaintext vhost cannot downgrade the session.
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;""",
        "apache": """\
# Cover every subdomain so a plaintext vhost cannot downgrade the session.
Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains\"""",
    },
    "header.xfo.missing": {
        "nginx": """\
# Prefer CSP frame-ancestors (already included above); X-Frame-Options is the
# compatibility fallback for older browsers.
add_header X-Frame-Options "DENY" always;""",
        "apache": """\
# Prefer CSP frame-ancestors; X-Frame-Options is the compatibility fallback.
Header always set X-Frame-Options "DENY\"""",
    },
    "header.xfo.invalid": {
        "nginx": """\
# ALLOW-FROM is obsolete and ignored by modern browsers; use DENY or SAMEORIGIN.
add_header X-Frame-Options "DENY" always;""",
        "apache": """\
# ALLOW-FROM is obsolete and ignored by modern browsers; use DENY or SAMEORIGIN.
Header always set X-Frame-Options "DENY\"""",
    },
    "header.xcto.missing": {
        "nginx": """\
add_header X-Content-Type-Options "nosniff" always;""",
        "apache": """\
Header always set X-Content-Type-Options "nosniff\"""",
    },
    "header.xcto.invalid": {
        "nginx": """\
# The only valid value is nosniff.
add_header X-Content-Type-Options "nosniff" always;""",
        "apache": """\
# The only valid value is nosniff.
Header always set X-Content-Type-Options "nosniff\"""",
    },
    "header.referrer.missing": {
        "nginx": """\
add_header Referrer-Policy "strict-origin-when-cross-origin" always;""",
        "apache": """\
Header always set Referrer-Policy "strict-origin-when-cross-origin\"""",
    },
    "header.referrer.unsafe": {
        "nginx": """\
# 'unsafe-url' and 'no-referrer-when-downgrade' leak full URLs to third parties.
add_header Referrer-Policy "strict-origin-when-cross-origin" always;""",
        "apache": """\
# 'unsafe-url' and 'no-referrer-when-downgrade' leak full URLs to third parties.
Header always set Referrer-Policy "strict-origin-when-cross-origin\"""",
    },
    "header.permissions.missing": {
        "nginx": """\
add_header Permissions-Policy "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()" always;""",
        "apache": """\
Header always set Permissions-Policy "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()\"""",
    },
    "header.server.disclosure": {
        "nginx": SERVER_DISCLOSURE_FIX_NGINX,
        "apache": SERVER_DISCLOSURE_FIX_APACHE,
    },
    "header.powered-by": {
        "nginx": SERVER_DISCLOSURE_FIX_NGINX,
        "apache": SERVER_DISCLOSURE_FIX_APACHE,
    },
    "cookie.secure": {"nginx": COOKIE_FIX_NGINX, "apache": COOKIE_FIX_APACHE},
    "cookie.httponly": {"nginx": COOKIE_FIX_NGINX, "apache": COOKIE_FIX_APACHE},
    "cookie.samesite": {"nginx": COOKIE_FIX_NGINX, "apache": COOKIE_FIX_APACHE},
    "cookie.samesite-none-insecure": {
        "nginx": SAMESITE_NONE_FIX_NGINX,
        "apache": SAMESITE_NONE_FIX_APACHE,
    },
    "tls.protocol.legacy": {
        "nginx": TLS_PROTOCOLS_FIX_NGINX,
        "apache": TLS_PROTOCOLS_FIX_APACHE,
    },
    "tls.cipher.weak": {"nginx": TLS_PROTOCOLS_FIX_NGINX, "apache": TLS_PROTOCOLS_FIX_APACHE},
    "tls.cert.expiring": {"nginx": CERT_RENEW_FIX_NGINX, "apache": CERT_RENEW_FIX_APACHE},
    "tls.cert.expired": {"nginx": CERT_RENEW_FIX_NGINX, "apache": CERT_RENEW_FIX_APACHE},
    "tls.cert.self-signed": {"nginx": SELF_SIGNED_FIX_NGINX, "apache": SELF_SIGNED_FIX_APACHE},
    "tls.unavailable": {
        "nginx": TLS_UNAVAILABLE_FIX_NGINX,
        "apache": TLS_UNAVAILABLE_FIX_APACHE,
    },
    "redirect.no-https": {"nginx": REDIRECT_FIX_NGINX, "apache": REDIRECT_FIX_APACHE},
    "redirect.plaintext-served": {"nginx": REDIRECT_FIX_NGINX, "apache": REDIRECT_FIX_APACHE},
    "files.env": {"nginx": FILES_ENV_FIX_NGINX, "apache": FILES_ENV_FIX_APACHE},
    "files.git": {"nginx": FILES_GIT_FIX_NGINX, "apache": FILES_GIT_FIX_APACHE},
    "files.backup": {"nginx": FILES_BACKUP_FIX_NGINX, "apache": FILES_BACKUP_FIX_APACHE},
    "mixed.content": {"nginx": MIXED_CONTENT_FIX_NGINX, "apache": MIXED_CONTENT_FIX_APACHE},
}


def weight_for(check_id: str) -> int:
    return WEIGHTS.get(check_id, DEFAULT_WEIGHT)


def severity_rank(severity: str) -> int:
    return SEVERITY_ORDER.get(severity, 0)


def grade_for(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def verdict_for(score: int) -> str:
    if score >= 90:
        return "Strong posture. Remaining items are hardening opportunities."
    if score >= 80:
        return "Acceptable posture with correctable gaps."
    if score >= 70:
        return "Needs improvement. Several controls are missing."
    if score >= 60:
        return "Weak posture. Material exposure is present."
    return "Critical exposure. Remediate the highest-severity findings immediately."


def category_penalties(issues: list[Any]) -> list[dict]:
    """Aggregate penalty per category for the report breakdown."""

    totals: dict[str, int] = {}
    counts: dict[str, int] = {}
    for issue in issues:
        category = getattr(issue, "category", "Other")
        totals[category] = totals.get(category, 0) + weight_for(issue.check_id)
        counts[category] = counts.get(category, 0) + 1

    breakdown = []
    for category, maximum in CATEGORY_MAXIMUMS.items():
        penalty = min(totals.get(category, 0), maximum)
        breakdown.append(
            {
                "category": category,
                "penalty": penalty,
                "maximum": maximum,
                "earned": max(0, maximum - penalty),
                "failed_checks": counts.get(category, 0),
            }
        )
    return breakdown


def score_issues(issues: list[Any]) -> tuple[int, str, list[dict]]:
    """Return ``(score, grade, category_breakdown)`` for a set of issues."""

    total_penalty = sum(weight_for(issue.check_id) for issue in issues)
    score = max(0, min(100, 100 - total_penalty))
    return score, grade_for(score), category_penalties(issues)


def build_findings(issues: list[Any]) -> list[dict]:
    """Materialise issue dataclasses into storable finding dictionaries."""

    findings: list[dict] = []
    for issue in issues:
        fixes = FIXES.get(issue.check_id, {})
        findings.append(
            {
                "check_id": issue.check_id,
                "title": issue.title,
                "category": issue.category,
                "severity": issue.severity,
                "description": issue.description,
                "evidence": issue.evidence,
                "fix_nginx": fixes.get("nginx", ""),
                "fix_apache": fixes.get("apache", ""),
                "weight": weight_for(issue.check_id),
            }
        )
    return findings


def severity_counts(findings: list[dict]) -> dict[str, int]:
    counts = {level: 0 for level in ("critical", "high", "medium", "low", "info")}
    for finding in findings:
        severity = finding.get("severity", "info")
        counts[severity] = counts.get(severity, 0) + 1
    return counts


def sort_findings(findings: list[dict]) -> list[dict]:
    return sorted(
        findings,
        key=lambda item: (-severity_rank(item.get("severity", "info")), -item.get("weight", 0)),
    )
