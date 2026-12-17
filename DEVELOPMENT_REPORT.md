# WebSentinel — Development & Technology Stack Report

**Project:** WebSentinel v1.1.0 (with unreleased admin appearance/content editor)
**Location:** `F:\PROJECTS\websentinel`
**Report type:** Source-code analysis of the frontend, backend and overall website/deployment stack
**Date:** 2026-12-17

---

## 1. Executive Summary

WebSentinel is an **ownership-gated website security posture scanner**. It observes a
website's HTTP and TLS behaviour in one deterministic, non-destructive pass, scores the
result out of 100, and maps every failed check to the exact Nginx or Apache directive
that fixes it.

The product is built as a **single-origin full-stack web application**:

| Layer | Technology | Role |
| --- | --- | --- |
| Frontend | **React 18 + Vite 5 + Tailwind CSS 3 + Recharts** | Monochrome, admin-re-gradable SPA |
| Backend | **Python 3.11+ + FastAPI + SQLAlchemy + Pydantic** | REST API, scan engine, scoring, auth, reports, scheduler |
| Database | **SQLite** (default/local) / **PostgreSQL** (hosted) | Users, API keys, sites, scans, findings, settings |
| Security engine | **requests, BeautifulSoup4, SSLyze, dnspython, ssl/socket** | HTTP headers, cookies, TLS, redirects, exposed files, mixed content |
| Background jobs | **APScheduler** | 24-hour re-scans and regression detection |
| Email | **smtplib** → **MailHog** (lab) | Regression alert delivery |
| Lab fixtures | **Nginx 1.27 (bad & good vhosts), OpenSSL, MailHog** | Deliberately insecure and hardened demo targets |
| Packaging / deploy | **Docker multi-stage, Docker Compose, Vercel** | Local stack and hosted deployment |
| CLI / CI | **Python argparse + requests** | `cli.py` pipeline-friendly client with exit codes |
| Tests | **pytest** | 43 test functions across 5 files |

Four git commits exist in the repository, tracking the progression from the initial
release (`1.0.0`) through roles/admin editing (`1.1.0`) to Vercel deployment
configuration and verification-file updates.

---

## 2. High-Level Architecture

```
                            ┌──────────────────────────────────────────┐
                            │            Browser (SPA)                 │
                            │  React 18 + React Router + Tailwind      │
                            │  Recharts · Context auth · fetch()       │
                            └───────────────────┬──────────────────────┘
                                                │ /api/* (JSON, Bearer JWT or ws_ API key)
                                                │ same-origin static assets
┌───────────────────────────────────────────────▼──────────────────────────────────────┐
│                         FastAPI application (backend/main.py)                       │
│                                                                                      │
│  Auth & RBAC            Sites & verification        Scans & scoring                  │
│  security.py            services.py                 scanner.py                       │
│  PyJWT · scrypt         verification.py             scorer.py                        │
│  ws_ API keys           dnspython + requests        SSLyze + requests + bs4 + ssl    │
│                                                                                      │
│  Branding & content     Reports                     Scheduling & alerts              │
│  branding.py            report.py                   scheduler.py (APScheduler)       │
│  content.py (373 keys)  standalone HTML/JSON        mailer.py (smtplib → MailHog)    │
│                                                                                      │
│  Guardrails: netguard.py (SSRF / metadata / private-range policy)                   │
│  Persistence: SQLAlchemy 2 → SQLite (WAL)  or  PostgreSQL (psycopg 3)                │
└───────────────────────────────────────────────┬──────────────────────────────────────┘
                                                │ HTTP(S) GET probes, DNS lookups, SMTP
          ┌─────────────────┬───────────────────┼──────────────────────┬────────────────┐
          ▼                 ▼                   ▼                      ▼                ▼
   Internet targets   Lab: bad-nginx     Lab: good-nginx         MailHog         PostgreSQL
   (ownership-verified) :8080/:8081       :8083/:8082            :1025/:8025     (Vercel/Prod)
```

**Design principle:** the FastAPI backend serves both `/api` and the compiled SPA from a
single origin, so no CORS or separate web server is needed in the bundled environment.
The same backend also hosts the printable reports, the Swagger docs (admin-only via a
5-minute scoped token) and the SPA fallback route.

---

## 3. Frontend Development Stack

### 3.1 Core technologies

| Technology | Version | How it is used |
| --- | --- | --- |
| **React** | `^18.3.1` | UI library; function components + hooks only |
| **React DOM** | `^18.3.1` | Client-side rendering (`createRoot`) |
| **React Router DOM** | `^6.28.0` | Client routing with `BrowserRouter`, `Routes`, `Route`, `NavLink`, `Navigate` |
| **Recharts** | `^2.15.0` | Portfolio bar chart (Dashboard) and score-history line chart (SiteDetail) |
| **Vite** | `^5.4.11` | Dev server (`:5173`) and production bundler |
| **@vitejs/plugin-react** | `^4.3.4` | React fast-refresh and JSX transform |
| **Tailwind CSS** | `^3.4.17` | Utility-first styling mapped to CSS-variable colour tokens |
| **PostCSS + Autoprefixer** | `^8.4.49` / `^10.4.20` | Tailwind processing and vendor prefixes |
| **Inter / JetBrains Mono** | Google Fonts | Editorial sans + monospace typography loaded in `index.html` |

No component library, no state-management library and no HTTP library are used. The SPA
relies on React's built-in Context API, `useState`/`useEffect`/`useMemo`, and native
`fetch`.

### 3.2 Application structure

```
frontend/
├── index.html                     # root HTML, Google Fonts, meta, favicon
├── package.json                   # React 18 + Vite + Tailwind + Recharts
├── vite.config.js                 # dev proxy /api → 127.0.0.1:8000, manualChunks
├── tailwind.config.js             # colour tokens → CSS variables (--ws-*-rgb)
├── postcss.config.js              # tailwindcss + autoprefixer
├── vercel.json                    # SPA history fallback to /index.html
├── public/
│   ├── favicon.svg
│   └── .well-known/websentinel-verification.txt
└── src/
    ├── main.jsx                   # BrowserRouter + AuthProvider + StrictMode
    ├── App.jsx                    # public/private routes + NotFound
    ├── index.css                  # Tailwind layers, tokens, component classes, print rules
    ├── pages/
    │   ├── Login.jsx              # bootstrap / sign-in / scanner registration modes
    │   ├── Dashboard.jsx          # summary stats, Recharts bar chart, site table, run-all polling
    │   ├── AddSite.jsx            # register a target + verification instructions
    │   ├── SiteDetail.jsx         # score hero, findings, history chart, transport, verification tabs
    │   ├── Report.jsx             # printable report view (print stylesheet)
    │   ├── Lab.jsx                # register local Nginx lab fixtures + copy commands
    │   └── Admin.jsx              # branding, appearance/colour grading, 373-field content editor
    ├── components/
    │   ├── Layout.jsx             # sticky header, role tag, nav, footer
    │   ├── ui.jsx                 # Spinner, Button, Field, Alert, EmptyState, Stat, CodeBlock, CopyButton
    │   ├── VerificationPanel.jsx  # DNS TXT / file instructions + verify action
    │   ├── FindingItem.jsx        # finding card with severity, evidence, Nginx/Apache fixes
    │   ├── StatusDot.jsx          # filled/outline dot driven by accent colour
    │   └── CapabilitiesPanel.jsx  # feature overview on dashboard
    └── lib/
        ├── api.js                 # fetch wrapper, ApiError, endpoint methods
        ├── auth.jsx               # AuthProvider/useAuth: session, branding, content, login/register/logout
        ├── appearance.js          # colour grading → CSS custom properties, image URL validation
        ├── image.js               # client-side canvas resize + JPEG compression for uploads
        ├── content.js             # editable copy registry (373 fields, 11 groups)
        └── format.js              # date/score/severity formatting helpers
```

### 3.3 Routing and access control

| Route | Page | Access |
| --- | --- | --- |
| `/login` | Login | Public (bootstrap / login / register modes) |
| `/` | Dashboard | Protected (`AuthProvider` + `Navigate` to `/login`) |
| `/sites/new` | AddSite | Protected |
| `/sites/:siteId` | SiteDetail | Protected |
| `/report/:scanId` | Report | Protected |
| `/lab` | Lab | Protected (lab actions gated server-side by `ALLOW_PRIVATE_NETWORK_SCANS`) |
| `/admin` | Admin | Protected; admin-only actions enforced by the backend (`403`) |
| `*` | NotFound | Public inside layout |

A `Protected` wrapper shows a splash while auth state loads and redirects unauthenticated
users to `/login`, preserving the intended location.

### 3.4 How the frontend talks to the backend

- `src/lib/api.js` wraps `fetch('/api' + path)` with JSON headers and
  `Authorization: Bearer <token>`.
- The session token is persisted in `localStorage` under `websentinel.token.v1`.
- A `401` response clears the token and dispatches a `websentinel:unauthorized` event;
  `AuthProvider` listens and signs the user out.
- `AuthProvider` bootstraps in parallel: `GET /api/auth/status`, public branding
  (`GET /api/branding`), public website content (`GET /api/content`), and `GET /api/auth/me`
  when a token exists. Failures fall back to built-in defaults so the login screen still
  renders.
- Exposed API methods cover system, auth, API keys, branding, content, sites, scans,
  dashboard summary and reports (including `runAllStatus(jobId)` polling for hosted
  background jobs).

### 3.5 Styling, theming and editable appearance

- **Default look:** strictly monochrome — black, white and neutral greys, editorial
  typography, sharp borders. Severity is expressed by font weight and a status dot rather
  than colour.
- **Token system:** `tailwind.config.js` maps semantic colour names (`paper`, `ink`,
  `surface`, `canvas`, `accent`, `heading`, grey ramp, etc.) to
  `rgb(var(--ws-<name>-rgb) / <alpha-value>)`.
- **Runtime grading:** `appearance.js` reads admin-configured hex colours
  (`color_accent`, `color_background`, `color_surface`, `color_text`, optional
  `color_heading`), derives the grey ramp by mixing surface and ink in sRGB, computes
  accessible on-accent foreground using relative luminance, and writes CSS variables on
  `<html>`. Every component and chart re-grades live without reload.
- **Background photos:** sign-in hero and workspace backdrop accept `https://` URLs or
  base64 raster data URLs only (regex-validated both client and server). Uploaded images
  are resized and iteratively JPEG-compressed in the browser by `image.js` (canvas 2D,
  max 20 MB input, target ≤ 1.1 M data-URL characters).
- **Editable copy:** 373 text fields in 11 groups (sign-in, header/footer/shell,
  dashboard, capabilities, add-target, target detail, verification, finding cards, report,
  lab, common labels). Values are overlaid on defaults, rendered as plain text, and
  template placeholders are filled by `contentText()`. Admin edits go to
  `PUT /api/admin/content`; the public site reads them from `GET /api/content`.
- **Print handling:** printable report and print CSS always reset to black ink,
  independent of the on-screen colour grade.

### 3.6 Build and performance configuration (`vite.config.js`)

- Dev server on `127.0.0.1:5173`; `/api` proxied to `VITE_PROXY_TARGET` or
  `http://127.0.0.1:8000`.
- Production build: `outDir: dist`, `sourcemap: false`, `target: es2020`.
- Manual vendor chunks: `react` (`react`, `react-dom`, `react-router-dom`) and `charts`
  (`recharts`).
- Scripts: `npm run dev`, `npm run build`, `npm run preview --port 4173`.

---

## 4. Backend Development Stack

### 4.1 Runtime dependencies (`backend/requirements.txt`)

| Package | Version | Purpose |
| --- | --- | --- |
| **FastAPI** | `0.115.6` | HTTP framework, dependency injection, OpenAPI generation |
| **Uvicorn[standard]** | `0.32.1` | ASGI server |
| **SQLAlchemy** | `2.0.36` | ORM and connection pooling |
| **Pydantic** | `2.10.4` | Request/response validation schemas |
| **PyJWT** | `2.10.1` | HS256 access tokens and scoped docs tokens |
| **requests** | `2.32.3` | Scanner HTTP probes, ownership-file fetch, CLI |
| **dnspython** | `2.7.0` | DNS TXT ownership verification |
| **SSLyze** | `6.1.0` | TLS protocol/cipher/certificate inspection |
| **APScheduler** | `3.11.0` | Background periodic scan scheduler |
| **cryptography** | `44.0.0` | TLS support for SSLyze |
| **beautifulsoup4** | `4.12.3` | Mixed-content subresource parsing |
| **psycopg[binary]** | `3.2.13` | PostgreSQL driver for hosted/Postgres deployments |

Dev dependency: `pytest==8.3.4`. Python target is 3.11+ per requirements; `.python-version`
pins 3.12 locally and the Docker runtime image is `python:3.11-slim`.

### 4.2 Backend module map

| File | Lines | Responsibility |
| --- | --- | --- |
| `main.py` | 618 | FastAPI app, ~32 `/api` routes, CORS, admin docs endpoints, SPA hosting/fallback |
| `scanner.py` | 1108 | Deterministic observation engine for six check families |
| `scorer.py` | 498 | Check weights, severities, grade thresholds, Nginx & Apache remediation snippets |
| `services.py` | 529 | Site/scan domain services, per-site locks, regression detection, report assembly |
| `content.py` | 460 | Editable website copy registry (373 fields), limits, defaults, validation |
| `report.py` | 226 | Self-contained printable HTML report (inline CSS, A4 print layout) |
| `security.py` | 176 | scrypt hashing, JWT issue/decode, scoped tokens, `ws_` API keys, throttle, admin gate |
| `verification.py` | 154 | DNS TXT and hosted-file ownership verification |
| `branding.py` | 144 | Branding/appearance validation and persistence in `app_settings` |
| `scheduler.py` | 119 | APScheduler interval job for re-scans |
| `mailer.py` | 140 | SMTP alert email rendering and delivery |
| `schemas.py` | 133 | Pydantic models for auth, sites, scans, findings, branding, reports |
| `models.py` | 119 | SQLAlchemy models: `User`, `ApiKey`, `AppSetting`, `Site`, `Scan`, `Finding` |
| `database.py` | 84 | Engine/session, SQLite PRAGMAs, schema bootstrap, role migration |
| `netguard.py` | 87 | Target validation, metadata endpoint blocking, private-range policy |
| `config.py` | 175 | Environment-driven `Settings` dataclass; Vercel-aware defaults |
| `utils.py` | 63 | UTC timestamps, URL normalisation, truncation |
| `tests/` | 5 files | 43 test functions (branding 15, content 9, roles 5, scorer 9, utils 5) |

### 4.3 API surface

All routes are under `/api`; most require `Authorization: Bearer <JWT or ws_ API key>`.

- **System:** `GET /health`, `GET /system/status`, `GET /branding`, `GET /content`
- **Auth & account:** `GET /auth/status`, `POST /auth/bootstrap`, `POST /auth/register`,
  `POST /auth/login`, `GET /auth/me`, `GET|POST /auth/api-keys`,
  `DELETE /auth/api-keys/{key_id}`
- **Admin:** `PUT /admin/branding`, `PUT /admin/content`, `POST /admin/docs-token`
  (plus `/api/docs` and `/api/openapi.json` gated by a 5-minute admin scope token)
- **Sites:** `GET|POST /sites`, `POST /sites/lab`, `GET|PATCH|DELETE /sites/{id}`,
  `GET /sites/{id}/instructions`, `POST /sites/{id}/verify`
- **Scans:** `GET /sites/{id}/scans`, `GET /sites/{id}/latest`, `POST /scans`,
  `POST /scans/run-all`, `GET /scans/{id}`
- **Dashboard & reports:** `GET /dashboard/summary`,
  `GET /reports/scan/{scan_id}` (`?format=html|json`), `GET /reports/{site_id}`

FastAPI's built-in `/docs`, `/redoc` and default OpenAPI route are disabled
(`docs_url=None`, `redoc_url=None`, `openapi_url=None`); Swagger is served only through
the admin-token-protected `/api/docs`.

### 4.4 Data model

```
User 1──N Site 1──N Scan 1──N Finding
User 1──N ApiKey
AppSetting (key/value rows: branding keys + `site_content` JSON)
```

| Model | Key fields |
| --- | --- |
| `User` | `email` (unique), `password_hash`, `full_name`, `role` (`admin` \| `scanner`), timestamps |
| `ApiKey` | `user_id`, `name`, `prefix`, `token_hash` (SHA-256, unique), `last_used_at` |
| `Site` | `url`, `label`, `hostname`, `port`, `scheme`, `is_local`, `ownership_token`, `verified`, `verified_at`, `verification_method`, `last_scanned_at` |
| `Scan` | `site_id`, `status`, `score`, `grade`, `duration_ms`, `trigger` (`manual` \| `scheduled` \| `cli`), `error`, `raw_data` (JSON), `created_at` |
| `Finding` | `scan_id`, `check_id`, `title`, `category`, `severity`, `description`, `evidence`, `fix_nginx`, `fix_apache`, `weight` |
| `AppSetting` | `key` (PK), `value` (text) |

SQLite connections enable `PRAGMA foreign_keys=ON` and `journal_mode=WAL`; the engine uses
`pool_pre_ping=True`. `init_db()` runs `create_all` and normalises roles so the lowest user
id is the sole administrator.

### 4.5 Authentication and security

- **Passwords:** `hashlib.scrypt` (N=2^14, r=8, p=1, dklen=32, 16-byte random salt) stored
  as `scrypt$N$r$p$salt$digest`; verified with `hmac.compare_digest`.
- **Sessions:** PyJWT HS256 access tokens with `sub`, `email`, `type=access`, `iat`, `exp`
  (default 720 minutes via `JWT_EXPIRES_MINUTES`). Secret comes from `JWT_SECRET` or a
  persisted, permission-restricted `.jwt_secret` file in local mode.
- **Scoped tokens:** `type=scope`, `scope=docs`, 5-minute lifetime, accepted only by the
  admin docs endpoints—not by normal API authentication.
- **API keys:** `ws_` prefix + URL-safe random secret; only SHA-256 hash and 10-char
  prefix are stored; `last_used_at` refreshed at most hourly.
- **Roles:** exactly two—`admin` (bootstrap/first user; branding, content, docs) and
  `scanner` (self-registered; owns sites, scans, API keys).
- **Throttling:** in-process `LoginThrottle` (10 attempts per 300 s) for login and
  registration; per-IP extraction honours `X-Forwarded-For`.
- **Ownership gate:** public hosts must prove control via DNS TXT
  `_websentinel-verification.<host>` = `websentinel-verify=<token>` or a token file at
  `/.well-known/websentinel-verification.txt`. Enforced in the service layer; unverified
  scans return `403` with `code: ownership_required` and instructions. Loopback/RFC1918 lab
  targets are auto-verified.
- **SSRF guardrails (`netguard.py`):** only `http(s)` targets, URLs with credentials
  rejected, cloud metadata hosts/IPs always blocked (`169.254.169.254`,
  `metadata.google.internal`, `100.100.100.200`, `fd00:ec2::254`, …), hostnames resolved
  before checks, private/loopback/link-local targets refused unless
  `ALLOW_PRIVATE_NETWORK_SCANS=true`, reserved/multicast/unspecified addresses rejected.
- **Per-user isolation:** sites, scans, findings and keys are scoped by `user_id`; foreign
  resources return `404`.

### 4.6 Scanner engine (`scanner.py` + `scorer.py`)

The scanner performs GET-only, non-intrusive probes with a labelled user agent
(`WebSentinel/1.0 ...`); it never authenticates, submits forms or writes to targets.

| Family | What is observed |
| --- | --- |
| **Security headers** | CSP (presence, `default-src`, `unsafe-inline`, `unsafe-eval`, wildcards), HSTS (`max-age`, `includeSubDomains`), X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, `Server` / `X-Powered-By` disclosure |
| **Cookies** | `Secure`, `HttpOnly`, `SameSite` (including `SameSite=None` without `Secure`) |
| **TLS** | Protocol versions (TLS 1.0–1.3), weak ciphers, certificate expiry (expired / <30 days), self-signed certificates; SSLyze primary with stdlib `ssl`/`socket` fallback |
| **Redirects** | Whether plaintext HTTP permanently redirects to HTTPS or serves content |
| **Exposed files** | Signature-validated probes for `/.env`, `/.git/config`, `/backup.zip`; soft-404 pages ignored and `.env` values masked |
| **Mixed content** | `http://` subresources on HTTPS pages, parsed with BeautifulSoup |

**Scoring:** starts at 100, subtracts fixed per-check weights, clamps to 0–100. Category
ceilings: Headers 35, TLS 32, Exposed Files 30, Cookies 12, Redirects 11, Mixed Content 5.
Selected weights: `files.env` 12, `files.git` 10, `header.csp.missing` 10,
`tls.cert.expired` 10, `tls.protocol.legacy` 8, `header.xfo.missing` 5, `cookie.secure` 4,
`tls.cert.self-signed` 3, `header.server.disclosure` 1. Grades: A ≥ 90, B ≥ 80, C ≥ 70,
D ≥ 60, else F. `scorer.py` is the single source of truth for weights, severities, grade
boundaries and the Nginx/Apache remediation snippets used by the UI, CLI and report.

### 4.7 Services, scheduling, alerts and reports

- **`services.py`** centralises site registration, scan execution, per-site
  `threading.Lock` concurrency guard (`ScanBusyError`), regression detection
  (`new_finding`, `escalated`, `score_drop`, `resolved`), and report payload assembly, so
  interactive and scheduled runs behave identically.
- **`scheduler.py`** runs an APScheduler `BackgroundScheduler` in UTC with an interval job
  (`SCAN_INTERVAL_HOURS`, default 24 h), `coalesce=True`, `max_instances=1`, a configurable
  first-run delay (120 s default; 300 s in Compose), scanning all verified sites plus local
  lab sites. Disabled when `SCHEDULER_ENABLED=false`.
- **`mailer.py`** builds monochrome HTML + plain-text regression emails with
  `email.message.EmailMessage` and sends via `smtplib.SMTP` (optional STARTTLS/login), with
  MailHog as the default local inbox (`mailhog:1025`, UI at `:8025`).
- **`report.py`** renders a standalone HTML document (inline CSS, A4 @page rules, no
  scripts/external styles) containing score block, severity distribution, category score
  composition, ownership record, findings with evidence and Nginx/Apache remediation, and
  methodology. JSON export is available with `?format=json`.
- **`config.py`** is a frozen dataclass populated from environment variables. When
  `VERCEL` is set, defaults switch to hosted-safe behaviour: `DATABASE_URL` and
  `JWT_SECRET` are required, and scheduler, alerts and private-network scans default to
  off. `DATABASE_URL` values beginning `postgres://` or `postgresql://` are rewritten to
  `postgresql+psycopg://`.
- **`main.py`** mounts the built SPA (`STATIC_DIR`, `./static`, or `frontend/dist`) under
  `/assets` with an `index.html` history fallback that refuses `api/` paths and blocks path
  traversal via resolved-path checks.

---

## 5. Whole Website, Lab and Deployment Stack

### 5.1 Docker image (`Dockerfile`)

Two-stage build:

1. **`node:20-alpine`** — `npm ci`, copies `frontend/`, runs `npm run build` → `dist/`.
2. **`python:3.11-slim`** — installs `backend/requirements.txt`, copies `backend/` and
   `cli.py`, copies built SPA to `frontend/dist`, creates non-root user `app` (UID 10001),
   exposes `8000`, adds a `HEALTHCHECK` calling `/api/health`, and starts
   `uvicorn backend.main:app --host 0.0.0.0 --port 8000`.

### 5.2 Docker Compose stack (`docker-compose.yml`)

| Service | Image / build | Ports | Purpose |
| --- | --- | --- | --- |
| `app` | Local `Dockerfile`, `websentinel-app:1.1.0` | `8000:8000` | FastAPI API + built SPA |
| `bad-nginx` | `./nginx`, `NGINX_MODE=bad` | `8080:80`, `8081:443` | Insecure fixture: no HTTPS redirect, TLS 1.0/1.1, missing headers, exposed files, mixed content |
| `good-nginx` | `./nginx`, `NGINX_MODE=good` | `8083:80`, `8082:443` | Hardened fixture: 301 redirect, TLS 1.2/1.3, strict headers, clean root |
| `mailhog` | `mailhog/mailhog:v1.0.1` | `1025:1025`, `8025:8025` | Captures regression alert email and provides web inbox |

Named volume `websentinel-data` persists `/data/websentinel.db`. The app reaches fixtures
by service name (`https://bad-nginx`) while the browser uses published `localhost` ports
via `LAB_*_PUBLIC_URL`.

### 5.3 Nginx lab fixture image (`nginx/`)

- Base `nginx:1.27-alpine` plus `openssl`.
- `entrypoint.sh` generates a self-signed RSA-2048 certificate (10-year validity, SAN
  `localhost`, `bad-nginx`, `good-nginx`, `127.0.0.1`) at first boot, selects
  `bad-nginx.conf` or `good-nginx.conf` from `NGINX_MODE`, then execs Nginx.
- `html-bad/` contains an index, app.js, backup.zip and mixed content references;
  `dotfiles/` provides exposed `.env` and `.git/config`; `html-good/` is a clean root.

### 5.4 Hosted deployment (Vercel)

`vercel.json` defines two Vercel **Services**:

- `frontend`: root `frontend/`, framework `vite`.
- `backend`: root `.`, framework `fastapi`, entrypoint `backend.main:app`.

Rewrites send `/api/(.*)` to the backend service and everything else to the frontend
service. `frontend/vercel.json` adds SPA history fallback to `/index.html`.
`VERCEL_DEPLOY.md` documents the required environment (`DATABASE_URL` to Postgres/Neon,
`JWT_SECRET`, `PUBLIC_URL`) and notes what is unavailable on Vercel: the daily scheduled
scan and email alerts, the Docker lab/MailHog, and very long `run-all` runs (scan sites
one at a time). `config.py` detects the `VERCEL` environment variable and enforces hosted
defaults.

> **Documentation observation:** `README.md` still describes a Netlify deployment
> (`netlify/functions/*.mts`, `netlify.toml`, root `package.json`, `tsconfig.json`, Node
> test suite) and `.env.example` has a Netlify section. Those files/directories are **not
> present** in this checkout; git history shows only the later commit
> “configure Vercel deployment.” The implemented hosted deployment path is Vercel.

### 5.5 CLI (`cli.py`)

A thin Python client over the HTTP API (so it cannot bypass the ownership gate), using
`argparse`, `requests` and a JSON config stored under `~/.websentinel/config.json`
(overridable via `WEBSENTINEL_CONFIG_DIR`). Token resolution order: `--token`, environment
`WEBSENTINEL_TOKEN`, stored session, or `WEBSENTINEL_API_KEY`. Subcommands: `status`,
`login` (with `--bootstrap`), `logout`, `sites`, `add`, `lab`, `verify`, `scan`,
`scan-all`, `report`, `history`. CI exit codes: `0` = score > 80 and no critical finding,
`1` = score ≤ 80 / critical finding / unverified target, `2` = tooling/API error.

### 5.6 Configuration and environment

`.env.example` documents all settings, grouped into: Auth (`JWT_SECRET`,
`JWT_EXPIRES_MINUTES`), Storage (`DATABASE_URL`, `DATA_DIR`, `STATIC_DIR`), Scanner
(`ALLOW_PRIVATE_NETWORK_SCANS`, `SCAN_TIMEOUT`, `SCAN_TRUST_ENV_PROXIES`, `PUBLIC_URL`,
`CORS_ORIGINS`), Bundled lab (`LAB_*_URL`, `LAB_*_PUBLIC_URL`, `MAILHOG_URL`), Alerts
(`SMTP_*`, `ALERT_RECIPIENTS`, `ALERTS_ENABLED`), Scheduler (`SCHEDULER_ENABLED`,
`SCAN_INTERVAL_HOURS`, `SCHEDULER_FIRST_RUN_DELAY`), and Logging (`LOG_LEVEL`).

### 5.7 Running the project

```bash
# Full Docker stack (app + lab fixtures + MailHog)
docker compose up -d --build
# App: http://localhost:8000 · MailHog: http://localhost:8025
# Bad fixture: :8080/:8081 · Good fixture: :8083/:8082

# Backend local development
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000

# Frontend local development
cd frontend && npm ci && npm run dev     # http://127.0.0.1:5173, proxies /api

# Tests
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q
```

First run shows the workspace bootstrap screen: the first account becomes `admin`; later
registrations are `scanner` operators.

---

## 6. Development Approach and Patterns

- **Versioned, incremental delivery:** `CHANGELOG.md` follows Keep a Changelog and SemVer.
  `1.0.0` delivered the scanner, ownership gate, accounts, scheduler, reports, monochrome
  SPA, CLI and Docker lab. `1.1.0` added the two-role model, open scanner registration,
  admin branding editor and gated API docs. The Unreleased section adds the admin appearance
  editor (heading/subheading, photos, colour grading, optional heading colour) and editable
  website copy (373 fields).
- **Single source of truth:** scoring, weights and remediation live only in `scorer.py`;
  copy defaults/limits live in `content.py` mirrored by the frontend registry; domain logic
  lives in `services.py` shared by API routes and scheduler.
- **Server-enforced security:** ownership verification, role checks, per-user scoping and
  private-network policy are enforced in backend services/dependencies rather than the UI.
- **Fail-safe validation:** Pydantic schemas bound lengths and enums; branding validates
  text, hex colours and image URL/data-URL allowlists; content rejects unknown keys and
  over-limit values (`422`); HTML is escaped at every render site (SPA, printable report,
  email).
- **Resilience:** SSLyze has a standard-library TLS fallback; external calls use timeouts;
  scheduler catches exceptions so the job never dies; scan concurrency is serialised per
  site; `conftest.py` isolates test JWT secret and SQLite database in a temp directory.
- **Non-destructive security scanning:** fixed GET-only probe set, no crawling, no auth, no
  payload injection, soft-404 detection for exposed files, `.env` value masking.

---

## 7. Codebase Metrics (from this checkout)

| Area | Files (excl. generated/deps) | Approx. lines |
| --- | --- | --- |
| Backend Python (incl. tests) | 24 `.py` files | ~5,200 |
| Frontend source (`frontend/src`) | 21 files | ~5,670 |
| Nginx lab fixtures & configs | 7 files | ~220 |
| CLI | `cli.py` | ~466 |
| Docs / config / compose | README, CHANGELOG, compose, env, Dockerfile, etc. | ~1,100 |
| Backend tests | 5 test files | 43 test functions |
| Git history | 4 commits | `215304d` → `c0cf195` |

Local runtime artifacts also present (not application code): `data/websentinel.db`,
`.jwt_secret`, `.pytest_cache/`, `.venv/`.

---

## 8. Technology Stack Summary

| Layer | Technology choices |
| --- | --- |
| **Markup / styling** | HTML5, Tailwind CSS 3.4, PostCSS/Autoprefixer, CSS custom properties, print stylesheet, Inter + JetBrains Mono |
| **Frontend framework** | React 18.3, React Router 6.28, Context API, hooks, native `fetch`, localStorage session token |
| **Charts** | Recharts 2.15 (bar + line) |
| **Frontend build** | Vite 5.4, `@vitejs/plugin-react`, manual vendor chunks (react, charts), es2020 target |
| **Backend framework** | Python 3.11+, FastAPI 0.115, Pydantic 2.10, Uvicorn 0.32 |
| **ORM / database** | SQLAlchemy 2.0, SQLite (WAL, FK) default, PostgreSQL via psycopg 3 |
| **Auth / crypto** | PyJWT (HS256 + scoped tokens), hashlib scrypt, SHA-256 hashed API keys, `cryptography` |
| **Scanning** | requests, urllib3, BeautifulSoup4, SSLyze 6.1 + ssl/socket fallback, dnspython |
| **Scheduling / email** | APScheduler 3.11 BackgroundScheduler, smtplib, email.message, MailHog |
| **Reporting** | Server-rendered standalone HTML/CSS + JSON export; React print view |
| **Infrastructure** | Docker multi-stage (node:20-alpine → python:3.11-slim), Docker Compose, Nginx 1.27-alpine, OpenSSL, MailHog v1.0.1 |
| **Hosting** | Vercel Services (Vite frontend + FastAPI backend, path rewrites), Neon/Postgres |
| **Tooling / QA** | pytest 8.3, git, `.env.example`, `.dockerignore`, `.gitignore`, `cli.py` for CI/CD |

---

## 9. Conclusion

WebSentinel is a well-structured, security-focused full-stack application. The frontend
uses a deliberately small, modern React/Vite/Tailwind stack with a runtime CSS-variable
theming engine and fully editable copy. The backend is a modular FastAPI service with
clear separation between routing (`main.py`), scanning (`scanner.py`), scoring/remediation
(`scorer.py`), domain services (`services.py`), verification, scheduling, reporting and
branding. The whole website is packaged for reproducible local demos with Docker Compose
and two Nginx fixtures, and configured for hosted deployment on Vercel with PostgreSQL.

The main documentation issue found is that `README.md` and `.env.example` still reference
a Netlify Functions backend that is not in the repository, while the actual hosted
configuration is Vercel. Updating those sections would bring the documentation in line
with the code.
