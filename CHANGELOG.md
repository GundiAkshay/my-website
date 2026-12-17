# Changelog

All notable changes to WebSentinel are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Admin appearance editor.** **Admin → Workspace settings** now edits the sign-in hero
  heading and subheading (line breaks preserved), two background photos (sign-in hero and
  workspace backdrop) and a four-colour grade (`color_accent`, `color_background`,
  `color_surface`, `color_text`) with six presets and a live preview. Photos can be
  uploaded (resized and JPEG-compressed in the browser under 1.1 M data-URL characters) or
  linked as `https://` URLs. The theme is applied through CSS custom properties, so every
  screen, chart and component re-grades immediately; the printable report and print
  stylesheet always reset to monochrome.
- **Heading colour.** New optional `color_heading` branding key (hex, default empty =
  Auto). When set, every `h1`–`h6` and the headings sitting on the accent panel use it via
  `--ws-heading-rgb` / `--ws-hero-heading-rgb`; when empty, headings follow the text colour
  and the on-accent colour over the accent. Presets reset it to Auto, the admin card has a
  picker, hex field, **Auto** button and status tag, and the live preview shows both
  heading colours. Print CSS resets the new variables to black/white.
- **Editable website content ("whole data").** 373 copy fields across 11 groups
  (navigation, shell, sign-in, capabilities, dashboard, add-site, target detail, transport,
  verification, findings, reports, lab, common labels) live in
  `frontend/src/lib/content.js` and are mirrored by the generated `backend/content.py`.
  Values are stored as JSON overrides in the `site_content` row of `app_settings`, served
  publicly by `GET /api/content` and written through the admin-only
  `PUT /api/admin/content` (flat `dict[str,str]`; unknown keys / `None` ignored, values
  trimmed, empty allowed, over-limit rejected with `422`). The admin page renders every
  field with a character count, over-limit warning and per-field **Restore default**;
  **Restore defaults** resets both branding and content; one **Save changes** saves both.
- **Branding API extension.** `GET /api/branding` and `PUT /api/admin/branding` carry the
  new keys (on the Python backend), with validation (hex colours, image URL/data-URL
  allowlists, `color_heading` optional hex). Defaults keep the original monochrome look
  and heading copy.
- **Tests.** `test_branding.py` covers the heading colour and `test_content.py` covers the
  content registry, defaults and `PUT /api/admin/content` validation (72 total).

## [1.1.0] — 2026-12-13

Role model, administrator editor and gated API reference.

### Added

- **Two roles, one administrator.** The bootstrap account is the sole `admin`; every
  self-registered account is a `scanner` restricted to target registration and scanning.
  Startup normalisation keeps the lowest user id as the only administrator, and an
  in-place `users.role` migration upgrades existing databases.
- **Open scanner registration.** `POST /api/auth/register` creates scanner accounts once
  the administrator exists, with per-IP throttling. The login screen offers a
  *Register as a scanner* mode alongside sign-in.
- **Administrator editor.** `/admin` edits application name, tagline, footer note, report
  title/subtitle/footer and alert-email footer. Values are plain text, validated and
  escaped at every render site (UI, printable report, email), stored in `app_settings`.
- **Administrator-only API reference.** The footer API link is gone; Swagger is reachable
  only from the Admin page through a five-minute scoped token. `/api/docs` and
  `/api/openapi.json` return `404` without a valid admin token, and `PUT
  /api/admin/branding` / `POST /api/admin/docs-token` return `403` for scanners.
- **Branded output.** Branding flows into the SPA, the standalone HTML report and the
  regression alert email.
- **Tests.** 11 new cases cover branding defaults/validation/persistence and the role and
  scoped-token primitives (40 total).

### Fixed

- JWT `iat`/`exp` are now derived from epoch seconds. The previous naive-UTC
  `datetime.timestamp()` could shift the window by the host's local offset and issue
  already-expired tokens on non-UTC machines.

## [1.0.0] — 2026-12-13

Initial release.

### Added

- **Ownership gate.** DNS TXT (`_websentinel-verification.<host>`) and hosted-file
  (`/.well-known/websentinel-verification.txt`) verification, enforced in the service
  layer. Loopback/RFC1918 targets are auto-verified for the bundled lab. Unverified
  public scans return `403 ownership_required` with step-by-step instructions.
- **Scan engine.** HTTP security headers (with CSP directive parsing), cookies
  (`Secure`/`HttpOnly`/`SameSite`), TLS protocol and cipher inspection via SSLyze with a
  standard-library fallback, certificate expiry and trust, HTTP→HTTPS redirect
  behaviour, signature-validated probes for `/.env`, `/.git/config` and `/backup.zip`,
  and mixed-content detection.
- **Weighted scoring.** 0–100 score with per-check weights, letter grades, category
  ceilings, and an exact Nginx **and** Apache remediation for every failed check.
- **Operator accounts.** First-run bootstrap, scrypt password hashing, JWT sessions,
  revocable `ws_...` API keys, per-account login throttling, and per-user scoping of
  sites, scans and reports.
- **Scheduling and alerts.** APScheduler re-scans every eligible target every 24 hours,
  detects regressions (new high/critical findings, severity increases, score drops) and
  sends a monochrome HTML email over SMTP. The compose lab captures it in MailHog.
- **Printable reports.** Standalone HTML report with severity distribution, score
  composition, ownership record, findings and methodology; JSON export as well.
- **Monochrome UI.** React 18 + Vite + Tailwind SPA: portfolio dashboard, target detail
  with findings/history/transport/verification tabs, add-target flow, printable report,
  and a local-lab page. Neutral grey palette only; verified targets use a black dot and
  pending targets a white dot with a black border; severity is expressed with weight.
- **CLI.** `status`, `login`/`logout`, `sites`, `add`, `lab`, `verify`, `scan`,
  `scan-all`, `report`, `history`. `scan` exits `0` only when the score exceeds 80 and
  no critical finding exists.
- **Docker lab.** Multi-stage application image (Node build + Python runtime) and a
  single Nginx lab image with two modes: an insecure vhost (plaintext without redirect,
  TLS 1.0/1.1, missing headers, exposed dotfiles/archive, mixed content) and a hardened
  vhost (permanent redirect, TLS 1.2/1.3, strict headers, clean root). MailHog provides
  the alert inbox.
- **Tests.** 29 pytest cases covering grade boundaries, score clamping, category caps,
  remediation coverage for every weighted check, finding ordering, URL normalisation and
  lab display-address mapping.

### Notes

- The lab uses a self-signed certificate generated at container start. The hardened
  fixture therefore records exactly one finding (self-signed certificate) and scores 97.
- TLS 1.0/1.1 negotiation depends on the OpenSSL build in the Nginx image; all other
  lab misconfigurations are independent of protocol support.
- `docker compose` is required for the lab. The backend can also run locally against a
  host-exposed lab.
