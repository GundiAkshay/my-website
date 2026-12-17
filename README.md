# WebSentinel

**Ownership-gated website security posture scanning.** WebSentinel observes a site's
HTTP and TLS behaviour in one deterministic pass, scores the result out of 100, and
maps every failed check to the exact Nginx or Apache directive that fixes it.

The interface is monochrome by default: black, white and neutral greys, editorial
typography, sharp borders. The administrator can change the sign-in heading, add
background photos, apply a colour grade from **Admin → Workspace settings**
(accent, page background, card surface, text and an optional heading colour) and edit
every piece of website copy shown across the app; the grey ramp and hover tones are
derived automatically. Severity is still communicated with weight rather than colour,
and the printable report always reverts to plain black ink.

---

## Use the deployed site

**Live URL:** <https://my-website-inky-rho-24.vercel.app>
(alias: <https://websentinel-scan.vercel.app>)

The hosted deployment runs the React SPA and the FastAPI backend on Vercel with a
PostgreSQL database. The workspace is already initialised, so new visitors register as
`scanner` operators; the administrator account is the one created when the workspace was
first set up.

### Quick start on the deployed link

1. **Open the link** — <https://my-website-inky-rho-24.vercel.app> — and wait for the
   sign-in screen to load.
2. **Sign in or register**
   - *Existing account:* enter your email and password and press **Sign in**.
   - *New account:* switch to **Register as a scanner** and create an account (full name,
     email, password of at least 10 characters). Scanner accounts can register targets and
     run scans on their own sites.
3. **Add a target** — **Add site** in the navigation (or `/sites/new`). Enter the full URL
   (for example `https://example.com`), an optional label, and press **Register target**.
   The target starts as **Pending** under the ownership gate.
4. **Verify ownership** — open the target and follow the **Verification** panel. It gives
   you a per-site token and two ways to prove control:
   - **DNS TXT:** publish a TXT record named `_websentinel-verification.<your-domain>`
     with the value `websentinel-verify=<token>`, or
   - **Hosted file:** serve `https://<your-domain>/.well-known/websentinel-verification.txt`
     as `text/plain`, with the token as its entire body.

   After the DNS TTL has elapsed, press **Verify** (Auto, DNS or File). Once verified, the
   status changes to **Verified** and scanning is unlocked. Unverified targets are refused
   with `403 ownership_required`.
5. **Run a scan** — on the target page press **Scan now** (or use **Run all scans** on the
   dashboard). The result shows the score out of 100, the letter grade and every finding
   with its observed evidence and the exact Nginx and Apache remediation.
6. **Read and export the report** — open the report from the target or dashboard and press
   **Print / Save PDF** to save it. The same report is available as JSON from
   `GET /api/reports/scan/{scan_id}?format=json` with an authenticated request.
7. **Administrator only** — sign in as the admin account to open **Admin** (`/admin`). From
   there you can edit branding, the sign-in heading and subheading, background photos, the
   colour grade, all 373 website copy fields, and open the admin-only API reference. Scanner
   accounts do not see this page and receive `403` from the admin endpoints.

### What works on the hosted deployment

| Feature | Status on Vercel |
| --- | --- |
| Sign in, scanner registration, own sites and scans | Enabled (`registration_open: true`) |
| Add targets, ownership verification, manual scans | Enabled |
| Single-site scans | Enabled — run synchronously, within the Vercel function duration |
| Run all scans | Synchronous; with many sites it can reach the function time limit, so scan sites one at a time |
| Printable HTML report and JSON report | Enabled |
| Admin branding, appearance and website-copy editor | Enabled for the admin account |
| 24-hour scheduled re-scans and email regression alerts | Disabled (`scheduler.enabled: false`, `alerts_enabled: false` — no always-running process) |
| Local Nginx lab and MailHog | Not available on Vercel (requires Docker); private-network scanning is disabled (`allow_private_network_scans: false`) |

### CLI against the deployed link

`cli.py` is a thin API client, so it uses the same deployed API and ownership gate:

```bash
# Sign in and store the session token locally
python cli.py --api https://my-website-inky-rho-24.vercel.app login \
  --email you@example.com --password 'your-password'

# Register, verify, scan and save the report
python cli.py --api https://my-website-inky-rho-24.vercel.app add https://example.com --label "Production"
python cli.py --api https://my-website-inky-rho-24.vercel.app verify https://example.com
python cli.py --api https://my-website-inky-rho-24.vercel.app scan https://example.com
python cli.py --api https://my-website-inky-rho-24.vercel.app report https://example.com --out report.html
```

You can set `WEBSENTINEL_API=https://my-website-inky-rho-24.vercel.app` (or pass `--api`)
once instead of repeating it. `scan` exits `0` only when the score is above 80 and no
critical finding exists, `1` when the posture fails or the target is unverified, and `2`
on an API or tooling error.

### Checking the deployment

```bash
curl https://my-website-inky-rho-24.vercel.app/api/health
# {"status":"ok","app":"WebSentinel","version":"1.1.0","time":"..."}

curl https://my-website-inky-rho-24.vercel.app/api/auth/status
# {"has_users":true,"has_admin":true,"registration_open":true,"app_name":"WebSentinel",...}
```

The API lives under `/api` on the same origin as the UI. The interactive API reference is
administrator-only: open **Admin → Open API reference** for a five-minute link; signed-out
visitors and scanners receive `404`.

---

## What it checks

| Family | Observation |
| --- | --- |
| Security headers | CSP (presence, `default-src`, `unsafe-inline`, `unsafe-eval`, wildcards), HSTS (`max-age`, `includeSubDomains`), X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, Server/X-Powered-By disclosure |
| Cookies | `Secure`, `HttpOnly`, `SameSite` (including `SameSite=None` without `Secure`) |
| TLS | Negotiated protocol versions (1.0–1.3), weak cipher suites, certificate expiry (expired / under 30 days), self-signed certificates |
| Redirects | Whether plaintext HTTP redirects permanently to HTTPS, or serves content directly |
| Exposed files | Signature-validated probes for `/.env`, `/.git/config` and `/backup.zip` (soft-404 pages are ignored) |
| Mixed content | `http://` subresources referenced by an HTTPS page |

Every observation is non-intrusive: GET-only requests with a labelled user agent. The
scanner never authenticates, submits forms, or writes to the target.

## How the score works

Each failed check has a fixed weight. The score starts at 100 and subtracts the
weights of every finding, clamped to 0–100.

| Category | Ceiling |
| --- | --- |
| Headers | 35 |
| TLS | 32 |
| Exposed files | 30 |
| Cookies | 12 |
| Redirects | 11 |
| Mixed content | 5 |

Selected weights: `files.env` 12 (critical), `files.git` 10 (critical), `header.csp.missing`
10 (high), `tls.cert.expired` 10 (critical), `tls.protocol.legacy` 8 (high),
`header.xfo.missing` 5 (medium), `cookie.secure` 4 (medium), `tls.cert.self-signed` 3
(medium), `header.server.disclosure` 1 (info). Grades: **A** ≥ 90, **B** ≥ 80,
**C** ≥ 70, **D** ≥ 60, otherwise **F**.

## The ownership gate

Scanning a domain you do not operate is abuse. Before any public hostname can be
scanned, WebSentinel requires proof of control:

1. **DNS TXT** — publish `_websentinel-verification.<host>` with the value
   `websentinel-verify=<token>`, or
2. **Hosted file** — serve `/.well-known/websentinel-verification.txt` containing the
   token as its entire body.

Loopback and RFC1918 addresses are auto-verified so the bundled lab works out of the
box. Every other unverified target is refused with HTTP `403` and
`{"detail": {"code": "ownership_required", ...}}`. The CLI is a thin API client, so it
cannot bypass the gate either.

---

## Quick start (Docker)

The compose stack runs the application, two Nginx fixtures and MailHog.

```bash
docker compose up -d --build
docker compose ps
```

Open **http://localhost:8000**. On first run the login screen switches to
*Create the workspace*: the first account becomes the **administrator** — the only
account that can edit branding, report copy, the whole website content, the sign-in
heading, background photos, colour grading and the heading colour, and open the API
reference. Everyone who registers afterwards is a
**scanner** operator who can register targets and run scans.

Then:

1. **Local lab → Register lab targets** (or `python cli.py lab`).
2. **Dashboard → Run all scans**.
3. Open the insecure target and read the findings; open the hardened target to see the
   remediation applied.

### Lab ports

| URL | Purpose |
| --- | --- |
| `http://localhost:8000` | Application (API + SPA) |
| `http://localhost:8080` | Insecure plaintext vhost — no redirect, insecure cookie |
| `https://localhost:8081` | Insecure TLS vhost — TLS 1.0/1.1, missing headers, exposed `.env`/`.git`/`backup.zip`, mixed content |
| `http://localhost:8083` | Hardened plaintext vhost — permanent redirect |
| `https://localhost:8082` | Hardened TLS vhost — TLS 1.2/1.3, strict headers, clean root |
| `http://localhost:8025` | MailHog UI (regression alerts on SMTP `1025`) |

The lab ships a self-signed certificate, so the hardened fixture records exactly one
finding (`tls.cert.self-signed`, 3 points) and tops out at 97/A. Trusting a generated
certificate would require installing a private CA on every client, which is worse for a
demo than one intentional finding.

Inside compose the scanner reaches the fixtures by service name (`https://bad-nginx`),
while the UI links to the published `localhost` ports. Set
`LAB_*_URL` / `LAB_*_PUBLIC_URL` if you need different addresses.

> **TLS 1.0/1.1:** the bad vhost requests `TLSv1`/`TLSv1.1` with `@SECLEVEL=0`. Modern
> OpenSSL builds may refuse the handshake at the library level; the fixture then reports
> whatever protocols it can negotiate, and every other misconfiguration is still
> observable.

### Regression alerts

The scheduler re-scans every verified site (and the lab) every 24 hours. When a scan
gets worse — a new high/critical finding, a severity increase, or a score drop — an
email is delivered over SMTP to `ALERT_RECIPIENTS`. In the lab that lands in MailHog;
no external mail provider is involved.

---

## Host on Netlify

The repository ships a complete Netlify deployment: the Vite SPA is published as static
files and a TypeScript backend implements the same `/api` contract on Netlify Functions.

| Function | Path / trigger | Role |
| --- | --- | --- |
| `api.mts` | `/api/*` (synchronous, 60 s limit) | Entire HTTP API, admin docs and OpenAPI spec |
| `scan-worker.mts` | `/_internal/scan-worker` (background, 15 min limit) | Runs a queued `run-all` job in batches of three sites, resuming unfinished items after interruption |
| `scheduled-scan.mts` | `0 * * * *` (hourly cron) | Queues one background scan job when `SCHEDULER_ENABLED=true` and `SCAN_INTERVAL_HOURS` is due |

`netlify.toml` pins the build (`npm --prefix frontend ci && npm --prefix frontend run build`),
publishes `frontend/dist`, bundles `netlify/functions` with esbuild, keeps `pg` external, and
uses Node 22. TypeScript custom `path` functions exist only at their configured path —
`/.netlify/functions/api` is **not** a route.

### Deploy in five steps

1. **Push** this repository to GitHub, GitLab or Bitbucket (`.gitignore` already excludes
   `node_modules/`, `frontend/dist/`, `.env` and runtime state).
2. In Netlify choose **Add new site → Import an existing project** and pick the repository.
   The build command, publish directory and functions directory come from `netlify.toml`.
3. **Attach PostgreSQL.** In the Netlify UI add a database (**Extensions → Neon / Netlify
   DB**); it injects `NETLIFY_DATABASE_URL`. Alternatively set `DATABASE_URL` to any
   PostgreSQL connection string. Tables are created idempotently on the first API request.
4. **Set environment variables** (Site configuration → Environment variables):

   | Variable | Required | Default | Notes |
   | --- | --- | --- | --- |
   | `JWT_SECRET` | yes | — | Long random value; signs session tokens and worker triggers. Missing → `/api/*` answers `503`. |
   | `NETLIFY_DATABASE_URL` / `DATABASE_URL` | yes | — | PostgreSQL connection string. Missing → `/api/*` answers `503`. |
   | `PUBLIC_URL` | no | Netlify's `URL` | Public origin used to POST the signed worker trigger to `/_internal/scan-worker`. Set it if you use a custom domain. |
   | `ALLOW_PRIVATE_NETWORK_SCANS` | no | `false` | Keep `false` publicly: loopback, private and link-local targets are refused and the lab actions are hidden. |
   | `SCHEDULER_ENABLED` | no | `false` | Set `true` to let the hourly function queue scheduled scans. |
   | `SCAN_INTERVAL_HOURS` | no | `24` | Minimum hours between scheduled jobs. |
   | `ALERTS_ENABLED` | no | `false` | Enables regression alert email for scheduled scans. |
   | `RESEND_API_KEY`, `ALERT_FROM`, `ALERT_RECIPIENTS` | no | — | Resend HTTPS API key, verified sender address, comma-separated recipients. |
   | `SCAN_TIMEOUT`, `SCAN_BUDGET_SECONDS` | no | `10`, `45` | Per-request timeout and per-site wall-clock budget; keep the budget well under Netlify's 60 s synchronous limit. |
   | `JWT_EXPIRES_MINUTES` | no | `720` | Session lifetime in minutes. |
   | `CORS_ORIGINS` | no | Vite dev origins | Only needed for a separate frontend origin; the published SPA is same-origin. |

   Generate a secret with `openssl rand -hex 48` or any 48+ random bytes.
5. **Deploy** and open the site. The first visit shows *Create the workspace*: the first
   account becomes the administrator, and later registrations are scanner operators.

### Behaviour on Netlify

- **Run all scans is asynchronous.** `POST /api/scans/run-all` returns `202` with
  `{queued, job_id, status, total, …}` and triggers the background worker with an
  HMAC-SHA256 signed request (`X-WebSentinel-Timestamp` / `X-WebSentinel-Signature`,
  derived from `JWT_SECRET`, ±15 minute skew). The dashboard polls
  `GET /api/scans/jobs/{job_id}` for progress and refreshes when the job completes.
  Netlify answers background triggers with `202` immediately and discards the handler's
  return value.
- **Single scans stay synchronous.** `POST /api/scans` runs inside the 60 s synchronous
  function limit; the default 45 s budget and 10 s request timeout keep it bounded.
- **Scheduled scans** run through the hourly `0 * * * *` cron function. It never scans
  inline: when enabled and due, it creates a job and dispatches the background worker,
  which processes three sites per batch and resumes pending items if the function is cut
  off. Regression alerts are evaluated only for scheduled scans.
- **Private targets are off by default** on Netlify, unlike the Docker lab.
  `POST /api/sites/lab` returns `400` and registering a loopback or private URL is refused
  unless `ALLOW_PRIVATE_NETWORK_SCANS=true`.
- **Ownership verification** for public sites works the same as locally: publish
  `_websentinel-verification.<host>` as a DNS TXT record or host the token at
  `/.well-known/websentinel-verification.txt`. Scan endpoints refuse unverified sites.
- **Admin API reference** opens same-origin at `/api/docs?token=…` with a five-minute
  token; scanners and anonymous visitors receive `404`.
- **Missing configuration fails closed**: `/api/health` and every other `/api/*` request
  return `503` JSON naming the missing variable, so a misconfigured deploy is obvious.

### Netlify local checks

```bash
npm ci
npm run typecheck        # tsc over netlify/
npm test                 # Node test runner with in-memory PGlite and HTTP fixtures
npm --prefix frontend run build
```

The backend tests need no database, Netlify account or external network: they boot local
HTTP fixtures and call the API router directly. The Python backend remains the
local/Docker runtime, so `pytest` and `docker compose` keep working as documented below.

---

## Local development

### Backend

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r backend/requirements.txt

uvicorn backend.main:app --reload --port 8000
```

API docs are administrator-only: open **Admin → Open API reference** after signing in as
the bootstrap account. The link carries a five-minute scoped token; `/api/docs` returns
`404` for scanners and signed-out visitors.

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Vite serves `http://127.0.0.1:5173` and proxies `/api` to the backend. For a
single-origin deployment run `npm run build`; the backend automatically serves
`frontend/dist` when it exists (or set `STATIC_DIR`).

### Lab without the application container

```bash
docker compose up -d bad-nginx good-nginx mailhog
```

The default lab URLs (`https://localhost:8081`, etc.) then work from a host-run
backend, and the UI opens the same addresses.

### Tests

```bash
pip install -r backend/requirements-dev.txt
python -m pytest backend/tests -q
```

---

## CLI

`cli.py` talks to the API, stores a session token locally, and is safe to use in CI.
Authentication comes from `--token`, `WEBSENTINEL_TOKEN`, or a stored login. API keys
(`ws_...`) are also sent as a Bearer token.

```bash
# First operator (only when no accounts exist)
python cli.py login --bootstrap --email operator@example.com --password 'strong-password' --name 'Alex Morgan'

python cli.py status
python cli.py lab
python cli.py sites
python cli.py add https://example.com --label "Production"

# Scan one target and fail the build when the posture is unacceptable
python cli.py scan https://example.com

# Scan every verified site
python cli.py scan-all

# Save the printable HTML report
python cli.py report https://example.com --out report.html

python cli.py history https://example.com --limit 10
```

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Score > 80 **and** no critical finding |
| `1` | Score ≤ 80, a critical finding, or an unverified target |
| `2` | Tooling/API error |

Example CI step:

```yaml
- name: Security posture
  run: python cli.py scan https://staging.example.com
  env:
    WEBSENTINEL_API: https://sentinel.internal
    WEBSENTINEL_API_KEY: ${{ secrets.WEBSENTINEL_API_KEY }}
```

---

## API

All endpoints live under `/api` and require `Authorization: Bearer <jwt-or-api-key>`.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Liveness probe |
| `GET` | `/system/status` | Version, scheduler, lab targets, alert config |
| `GET` | `/auth/status` | Whether the workspace is initialised, plus public branding |
| `POST` | `/auth/bootstrap` | Create the administrator (first account only) |
| `POST` | `/auth/register` | Self-service scanner account (after bootstrap) |
| `POST` | `/auth/login` | Issue a JWT |
| `GET` | `/auth/me` | Current account, including `role` and `is_admin` |
| `GET/POST` | `/auth/api-keys` | List / create API keys |
| `DELETE` | `/auth/api-keys/{id}` | Revoke a key |
| `GET` | `/branding` | Public branding, appearance (heading, photos, colours) and report copy |
| `PUT` | `/admin/branding` | **Admin only** — edit branding, copy, appearance and heading colour |
| `GET` | `/content` | Public website content (defaults overlaid with admin edits) |
| `PUT` | `/admin/content` | **Admin only** — edit the editable website copy (all labels, headings and sentences) |
| `POST` | `/admin/docs-token` | **Admin only** — issue a five-minute docs link |
| `GET/POST` | `/sites` | List / register targets |
| `POST` | `/sites/lab` | Register the bundled fixtures (idempotent) |
| `GET/PATCH/DELETE` | `/sites/{id}` | Read / rename / delete a target |
| `GET` | `/sites/{id}/instructions` | DNS and file verification instructions |
| `POST` | `/sites/{id}/verify` | Attempt verification (`auto`, `dns`, `file`) |
| `GET` | `/sites/{id}/scans` | Scan history |
| `GET` | `/sites/{id}/latest` | Latest scan with findings |
| `POST` | `/scans` | Run a scan (`site_id`, optional `trigger`) |
| `POST` | `/scans/run-all` | Scan every eligible target. The Netlify backend queues a background job and answers `202` with `{queued, job_id, status, total, …}`; the local Python backend still runs synchronously and returns `{scanned, skipped, scans}` |
| `GET` | `/scans/jobs/{job_id}` | Netlify backend only — progress and results of a `run-all` job |
| `GET` | `/scans/{id}` | One scan |
| `GET` | `/dashboard/summary` | Portfolio aggregates |
| `GET` | `/reports/scan/{id}` | Printable report (`?format=html\|json`) |
| `GET` | `/reports/{site_id}` | Report for the latest scan of a site |

Sites, scans, findings and API keys are scoped to the authenticated operator; requests
for another operator's resources return `404`. Branding and the API reference are
administrator-only and return `403` for scanner accounts.

## Roles

WebSentinel has exactly two roles:

| Role | Created by | Can do |
| --- | --- | --- |
| `admin` | The bootstrap account (first user) | Everything: scan, edit branding/report/email copy, website content and appearance, open the API reference |
| `scanner` | Open self-registration | Register targets and run scans; own sites, scans and API keys |

On startup the lowest user id is always normalised to `admin` and every other account to
`scanner`, so the role model stays single-administrator even for databases created before
roles existed. Branding is stored in `app_settings`; text values are plain text escaped at
every render site (UI, printable report, alert email), photo values must be `https://`
URLs or base64 PNG/JPEG/WebP/GIF data URLs, and colour values must be hex colours.
Editable website copy is stored as JSON overrides in the single `app_settings` row
`site_content`; unknown keys and `None` are ignored, values are trimmed, empty values
hide the field, and over-limit values return `422`.

### Admin appearance editor

**Admin → Workspace settings** edits the sign-in screen, the overall colour grade and the
whole website content:

| Setting | Stored as | Notes |
| --- | --- | --- |
| Hero heading / subheading | `hero_heading`, `hero_subheading` | Line breaks preserved; heading is required (160 / 400 chars) |
| Sign-in hero photo | `login_background_url` | Shown behind the sign-in hero under an accent overlay |
| Workspace backdrop photo | `app_background_url` | Shown faintly behind workspace pages |
| Colour grading | `color_accent`, `color_background`, `color_surface`, `color_text` | Hex colours; the neutral grey ramp, button foreground and hover tone are derived automatically |
| Heading colour | `color_heading` | Optional hex; empty = Auto (headings follow text colour, and the on-accent colour over the accent panel) |
| Website content | `site_content` (JSON overrides) | 373 copy fields in 11 groups (navigation, sign-in, dashboard, reporting, findings, lab, common labels…) with per-field limits and a "Restore default" action |

Photos can be uploaded (resized and JPEG-compressed in the browser to stay under
1,100,000 data-URL characters) or linked as `https://` URLs. Because the upload is stored
inline in `app_settings`, keep payloads in mind on serverless databases; hosted URLs are
the lighter option. Presets (Monochrome, Slate, Midnight, Forest, Burgundy, Sand) are
provided, and the defaults remain strictly monochrome. The printable report and its print
stylesheet always render in plain ink, regardless of the screen grade. The settings flow
through the public `GET /api/branding` response, and copy through the public
`GET /api/content` response; both are saved in a single **Save changes** action from the
admin page.

---

## Configuration

All settings are environment variables (see `.env.example`). The important ones:

| Variable | Default | Notes |
| --- | --- | --- |
| `JWT_SECRET` | persisted to `DATA_DIR/.jwt_secret` | Set explicitly in production |
| `DATABASE_URL` | `sqlite:///./data/websentinel.db` | Any SQLAlchemy URL |
| `DATA_DIR` | `.` | Holds the generated JWT secret |
| `STATIC_DIR` | auto-detected | Directory containing the built SPA |
| `ALLOW_PRIVATE_NETWORK_SCANS` | `true` | Required for the lab; set `false` in production |
| `SCAN_TIMEOUT` | `15` | Per-request timeout in seconds |
| `SCHEDULER_ENABLED` | `true` | APScheduler background re-scans |
| `SCAN_INTERVAL_HOURS` | `24` | Re-scan cadence |
| `SMTP_HOST` / `SMTP_PORT` | `mailhog` / `1025` | Alert delivery |
| `ALERTS_ENABLED` | `true` | Master switch |
| `ALERT_RECIPIENTS` | empty | Comma-separated addresses |
| `LAB_*_URL` | `https://localhost:8081`, … | Addresses the scanner fetches |
| `LAB_*_PUBLIC_URL` | same as scan URLs | Addresses the UI links to |
| `MAILHOG_URL` | `http://localhost:8025` | UI footer link |

### Guardrails

- Only `http(s)` targets are accepted; URLs containing credentials are rejected.
- Cloud metadata endpoints (`169.254.169.254`, `metadata.google.internal`, …) are always
  refused, even for local scans.
- Hostnames are resolved before each request so a DNS record cannot quietly point a
  public name at an internal address.
- Private ranges require `ALLOW_PRIVATE_NETWORK_SCANS=true`.
- Passwords are stored as scrypt hashes; login attempts are throttled per account.

---

## Project layout

```
websentinel/
├── backend/
│   ├── main.py            # FastAPI routes, SPA hosting
│   ├── scanner.py         # deterministic HTTP/TLS observation engine
│   ├── scorer.py          # weights, grades, Nginx/Apache remediation
│   ├── services.py        # sites, scans, regressions, report assembly
│   ├── verification.py    # DNS TXT / hosted-file ownership proof
│   ├── scheduler.py       # 24h APScheduler job + change detection
│   ├── mailer.py          # SMTP regression email (MailHog compatible)
│   ├── report.py          # standalone printable HTML report
│   ├── branding.py        # admin-editable copy, appearance, photo & colour validation
│   ├── content.py         # editable website copy registry, limits, defaults & validation
│   ├── security.py        # JWT, scrypt, API keys, login throttle, admin gate
│   ├── netguard.py        # SSRF guardrails and private-range policy
│   ├── config.py          # environment-driven settings
│   ├── database.py        # engine/session/init
│   ├── models.py          # User, ApiKey, Site, Scan, Finding
│   ├── schemas.py         # request/response models
│   ├── utils.py           # time, URL normalisation, serialisation
│   └── tests/             # pytest suite
├── netlify/
│   ├── functions/         # api.mts (/api/*), scan-worker.mts, scheduled-scan.mts
│   ├── lib/               # TypeScript port of the API, scanner, scorer, reports, jobs
│   └── tests/             # Node test runner suite (PGlite + local HTTP fixtures)
├── netlify.toml           # Netlify build, function bundling, headers, SPA redirect
├── package.json           # Root Node dependencies (pg, TypeScript, test tooling)
├── tsconfig.json          # TypeScript settings for netlify/
├── frontend/
│   ├── src/pages/         # Login, Dashboard, AddSite, SiteDetail, Report, Lab, Admin
│   ├── src/components/    # Layout, UI primitives, VerificationPanel, FindingItem
│   ├── src/lib/           # API client, auth context, appearance theme engine, content registry, image compressor
│   └── tailwind.config.js # CSS-variable colour tokens fed by the appearance engine
├── nginx/
│   ├── Dockerfile         # one image, two vhosts
│   ├── entrypoint.sh      # certificate generation + mode selection
│   ├── bad-nginx.conf     # deliberately insecure
│   ├── good-nginx.conf    # hardened
│   ├── html-bad/          # exposed .env, .git/config, backup.zip, mixed content
│   └── html-good/         # clean document root
├── cli.py
├── docker-compose.yml
├── Dockerfile
├── .env.example
├── CHANGELOG.md
└── README.md
```

## Design notes

- **One scoring source of truth.** `scorer.py` owns weights, severity and remediation,
  so the UI, CLI and printable report cannot disagree.
- **Verification before action.** The gate is enforced in the service layer, not just the
  UI, and the CLI has no privileged path around it.
- **Deterministic, non-destructive scanning.** A fixed probe set, no crawling, no
  authentication, no payload injection.
- **Monochrome by default, regradable by the administrator.** Every colour token resolves
  through CSS variables derived from the admin-chosen colours (accent, background, surface,
  text and an optional heading colour), and the default grade is pure monochrome. Severity is expressed with font weight and a status dot filled with
  the accent colour (pending is an outline), so the grading never carries meaning on its
  own. The print stylesheet and report reset to plain black ink regardless of the screen
  grade.
- **Single-origin deployment.** FastAPI serves the built SPA, avoiding CORS and a second
  web server in the lab.

## Limitations

- The scanner assesses what is observable from one network vantage point; it is not a
  vulnerability scanner and does not test application logic.
- Nonstandard plaintext listeners other than the same host on port 80 (or the URL's
  port) are not probed for redirects.
- A self-signed certificate is only reported for non-local hosts; the bundled lab is
  expected to show that single finding.
- SQLite is the default store. Point `DATABASE_URL` at PostgreSQL for multi-instance
  deployments, and run a single scheduler process.
- **Netlify runtime limits apply to the hosted deployment.** Synchronous API requests
  (including single-site scans) have 60 seconds; scheduled functions have 30 seconds; the
  background scan worker has 15 minutes and a 256 KB payload. `run-all` therefore runs as
  a background job in batches of three sites and resumes interrupted jobs. The function
  triggers the worker by POSTing to `${PUBLIC_URL}/_internal/scan-worker`, so `PUBLIC_URL`
  (or Netlify's `URL`) must be the reachable public origin of the site. Private scans and
  the Docker lab are disabled on Netlify by default; regression alerts use Resend's HTTPS
  API and only run for scheduled scans.

## License

Released for educational and authorised assessment use. Only scan systems you own or
have explicit permission to test.
