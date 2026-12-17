/** Administrator-editable website copy ("whole data").
 *
 * Every piece of static visible copy across the SPA lives in this registry.
 * The administrator edits the values on the Admin page; overrides are stored
 * as JSON in the single `app_settings` row `site_content` (see
 * backend/content.py, which is generated from this registry) and rendered in
 * plain text, so no value is ever interpreted as HTML.
 *
 * Keys may contain `{placeholder}` tokens filled by contentText().
 */

function f(key, label, value, limit, multiline = false) {
  return multiline
    ? { key, label, default: value, limit, multiline: true }
    : { key, label, default: value, limit };
}

export const CONTENT_GROUPS = [
  {
    id: "login",
    title: "Sign-in screen",
    detail: "Hero feature terms, the three access modes, field labels and footer links.",
    fields: [
      f("login_feature_1_term", "Hero feature 1 term", "Ownership gate", 60),
      f("login_feature_1_detail", "Hero feature 1 detail", "DNS TXT or hosted token file before any scan.", 160),
      f("login_feature_2_term", "Hero feature 2 term", "Weighted score", 60),
      f("login_feature_2_detail", "Hero feature 2 detail", "Every failure carries a fixed penalty.", 160),
      f("login_feature_3_term", "Hero feature 3 term", "Daily cadence", 60),
      f("login_feature_3_detail", "Hero feature 3 detail", "Scheduled re-scans flag regressions by email.", 160),
      f("login_feature_4_term", "Hero feature 4 term", "Monochrome by default", 60),
      f("login_feature_4_detail", "Hero feature 4 detail", "Severity is weight, never colour.", 160),
      f("login_bootstrap_eyebrow", "First-run eyebrow", "First run", 60),
      f("login_bootstrap_title", "First-run title", "Create the workspace", 80),
      f(
        "login_bootstrap_detail",
        "First-run explanation",
        "No accounts exist yet. The first account becomes the administrator and the only account that can edit branding and report copy. Everyone who registers afterwards is a scanner operator.",
        400,
        true
      ),
      f("login_bootstrap_submit", "First-run button", "Create workspace", 60),
      f("login_login_eyebrow", "Sign-in eyebrow", "Operator access", 60),
      f("login_login_title", "Sign-in title", "Sign in", 80),
      f(
        "login_login_detail",
        "Sign-in explanation",
        "Sign in to register targets and run ownership-gated scans. Branding and report copy are reserved for the administrator.",
        400,
        true
      ),
      f("login_login_submit", "Sign-in button", "Sign in", 60),
      f("login_register_eyebrow", "Registration eyebrow", "Scanner access", 60),
      f("login_register_title", "Registration title", "Create a scanner account", 80),
      f(
        "login_register_detail",
        "Registration explanation",
        "Register to add your own targets and run scans. Scanner accounts cannot open the API reference or change the site branding.",
        400,
        true
      ),
      f("login_register_submit", "Registration button", "Create scanner account", 60),
      f("login_field_full_name", "Full name label", "Full name", 60),
      f("login_field_full_name_placeholder", "Full name placeholder", "Alex Morgan", 60),
      f("login_field_email", "Email label", "Email", 60),
      f("login_field_email_placeholder", "Email placeholder", "operator@example.com", 80),
      f("login_field_password", "Password label", "Password", 60),
      f(
        "login_field_password_hint",
        "Password hint",
        "Minimum 10 characters. Stored as a scrypt hash.",
        160
      ),
      f("login_field_password_placeholder_new", "New password placeholder", "At least 10 characters", 60),
      f("login_field_password_placeholder", "Password placeholder", "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022", 60),
      f("login_api_online", "API online status", "API online", 60),
      f("login_api_unreachable", "API unreachable status", "API unreachable", 60),
      f("login_api_checking", "API checking status", "Checking API", 60),
      f("login_bootstrap_alt", "First-run alternate prompt", "Already initialised this workspace elsewhere?", 120),
      f("login_bootstrap_alt_action", "First-run alternate link", "Sign in instead", 60),
      f("login_login_alt", "Sign-in alternate prompt", "Need an account?", 120),
      f("login_login_alt_action", "Sign-in alternate link", "Register as a scanner", 60),
      f(
        "login_login_alt_note",
        "Sign-in alternate note",
        "Only the administrator can edit branding and open the API reference.",
        200
      ),
      f(
        "login_registration_closed",
        "Registration closed notice",
        "Scanner registration is closed on this workspace. Ask the administrator for an account.",
        240
      ),
      f("login_register_alt", "Registration alternate prompt", "Already have an account?", 120),
      f("login_register_alt_action", "Registration alternate link", "Sign in", 60),
      f("login_footer_overview", "Sign-in footer link", "Overview", 60),
      f("login_password_error", "Short password error", "Choose a password with at least 10 characters.", 160),
    ],
  },
  {
    id: "layout",
    title: "Header, footer & shell",
    detail: "Navigation links, role tags, loading text and the not-found page.",
    fields: [
      f("nav_dashboard", "Dashboard nav link", "Dashboard", 60),
      f("nav_add_site", "Add-site nav link", "Add site", 60),
      f("nav_lab", "Local-lab nav link", "Local lab", 60),
      f("nav_admin", "Admin nav link", "Admin", 60),
      f("nav_sign_out", "Sign-out button", "Sign out", 60),
      f("nav_sign_in", "Sign-in link", "Sign in", 60),
      f("nav_role_admin", "Administrator tag", "Admin", 60),
      f("nav_role_scanner", "Scanner tag", "Scanner", 60),
      f("footer_overview", "Footer overview label", "Overview", 60),
      f("footer_workspace", "Footer workspace label", "Workspace", 60),
      f("footer_mailhog", "MailHog link", "MailHog", 60),
      f("shell_loading", "Workspace loading label", "Loading workspace", 80),
      f("not_found_eyebrow", "Not-found eyebrow", "404", 40),
      f("not_found_title", "Not-found heading", "This page does not exist.", 80),
      f(
        "not_found_body",
        "Not-found explanation",
        "The address may be mistyped, or the target it pointed at was deleted. The overview is the safest place to continue.",
        300,
        true
      ),
      f("not_found_action", "Not-found button", "Back to overview", 60),
    ],
  },
  {
    id: "dashboard",
    title: "Dashboard",
    detail: "Portfolio heading, actions, empty states, stats, chart and target table.",
    fields: [
      f("dashboard_eyebrow", "Dashboard eyebrow", "Portfolio", 60),
      f("dashboard_heading", "Dashboard heading", "Posture overview", 80),
      f(
        "dashboard_intro_one",
        "Intro with one target",
        "{count} registered target, scored against the same deterministic model.",
        240,
        true
      ),
      f(
        "dashboard_intro_many",
        "Intro with several targets",
        "{count} registered targets, scored against the same deterministic model.",
        240,
        true
      ),
      f(
        "dashboard_intro_empty",
        "Intro with no targets",
        "Register a domain, prove ownership, and the scanner takes it from there.",
        240,
        true
      ),
      f("dashboard_action_lab", "Add lab targets button", "Add lab targets", 60),
      f("dashboard_action_run_all", "Run all scans button", "Run all scans", 60),
      f("dashboard_action_add_site", "Add site button", "Add site", 60),
      f(
        "dashboard_job_running",
        "Scan progress label",
        "Running scans \u2014 {done} of {total} targets processed",
        120
      ),
      f("dashboard_job_starting", "Scan starting label", "Starting scans\u2026", 60),
      f("dashboard_empty_eyebrow", "Empty-state eyebrow", "No targets yet", 60),
      f("dashboard_empty_title", "Empty-state heading", "Start with a domain you own.", 80),
      f("dashboard_empty_action_add", "Empty-state add button", "Add your first site", 60),
      f("dashboard_empty_action_lab", "Empty-state lab button", "Register the Docker lab", 60),
      f(
        "dashboard_empty_body_public",
        "Empty-state verification note",
        "Verification is required before a public domain is scanned: publish a DNS TXT record or host a token file.",
        240,
        true
      ),
      f(
        "dashboard_empty_body_private",
        "Empty-state lab note",
        "Loopback and private lab targets are exempt, so the bundled insecure and hardened Nginx containers work out of the box.",
        240,
        true
      ),
      f(
        "dashboard_empty_body_private_disabled",
        "Empty-state restricted note",
        "Private, loopback and lab targets are disabled on this deployment, so only public sites you have proven you own can be scanned.",
        240,
        true
      ),
      f("dashboard_stat_average", "Average score stat label", "Average score", 60),
      f("dashboard_stat_average_empty", "Average score empty hint", "No completed scans", 80),
      f("dashboard_stat_targets", "Targets stat label", "Targets", 60),
      f("dashboard_stat_targets_hint", "Targets stat hint", "{verified} verified \u00b7 {pending} pending", 80),
      f("dashboard_stat_critical", "Open critical stat label", "Open critical", 60),
      f("dashboard_stat_critical_hint", "Open critical stat hint", "{count} high severity findings", 80),
      f("dashboard_stat_scans", "Scans stat label", "Scans \u00b7 24h", 60),
      f("dashboard_stat_scans_last", "Scans stat last-run hint", "Last {when}", 60),
      f("dashboard_stat_scans_empty", "Scans stat empty hint", "No scans yet", 60),
      f("dashboard_chart_title", "Chart heading", "Score by target", 80),
      f("dashboard_chart_tag", "Chart tag", "Latest scan", 60),
      f("dashboard_chart_empty", "Chart empty text", "Run a scan to populate the score chart.", 160),
      f("dashboard_attention_title", "Attention heading", "Needs attention", 80),
      f("dashboard_attention_tag", "Attention tag", "Critical", 60),
      f("dashboard_attention_empty", "Attention empty text", "No open critical findings across the latest scans.", 160),
      f("dashboard_attention_unit", "Attention count unit", "critical", 40),
      f("dashboard_targets_title", "Targets heading", "Targets", 80),
      f("dashboard_targets_pending", "Targets pending tag", "{count} awaiting verification", 80),
      f("dashboard_targets_all_verified", "Targets verified tag", "All verified", 60),
      f("dashboard_table_target", "Table header: target", "Target", 60),
      f("dashboard_table_ownership", "Table header: ownership", "Ownership", 60),
      f("dashboard_table_score", "Table header: score", "Score", 60),
      f("dashboard_table_critical", "Table header: critical", "Critical", 60),
      f("dashboard_table_last_scan", "Table header: last scan", "Last scan", 60),
      f(
        "dashboard_table_hint",
        "Table hint",
        "Select a row to open its detail view and remediation plan.",
        200
      ),
      f("dashboard_not_scanned", "Not-scanned label", "Not scanned", 60),
      f("dashboard_tooltip_score", "Chart tooltip score", "Score {score} \u00b7 {grade}", 60),
    ],
  },
  {
    id: "capabilities",
    title: "Capabilities panel",
    detail: "The sign-in overview shown when the workspace has no targets yet.",
    fields: [
      f("capabilities_eyebrow", "Panel eyebrow", "Capabilities & field guide", 80),
      f("capabilities_heading", "Panel heading", "Six observation families. One defensible score.", 120),
      f(
        "capabilities_intro",
        "Panel introduction",
        "{app} observes only. It never logs in, submits forms or changes your infrastructure. Every failure ships with a copy-paste remediation.",
        400,
        true
      ),
      f("capabilities_how_title", "How-to column heading", "How to scan", 60),
      f("capabilities_step1_title", "Step 1 title", "Enter the domain", 80),
      f(
        "capabilities_step1_body",
        "Step 1 detail",
        "Register the URL you operate. Everything you add stays scoped to your workspace and is never shared.",
        240,
        true
      ),
      f("capabilities_step2_title", "Step 2 title", "Prove ownership", 80),
      f(
        "capabilities_step2_body",
        "Step 2 detail",
        "Publish a DNS TXT record or host a one-line token file. Localhost and private lab targets are exempt.",
        240,
        true
      ),
      f(
        "capabilities_step2_body_restricted",
        "Step 2 detail (restricted deployment)",
        "Publish a DNS TXT record or host a one-line token file. Private, loopback and lab targets are disabled on this deployment.",
        240,
        true
      ),
      f("capabilities_step3_title", "Step 3 title", "Scan and track", 80),
      f(
        "capabilities_step3_body",
        "Step 3 detail",
        "Run a deterministic scan, read the weighted score, copy the exact Nginx or Apache fix, and re-scan daily.",
        240,
        true
      ),
      f("capabilities_what_title", "Checks column heading", "What we scan", 60),
      f("capabilities_check1_name", "Check 1 name", "Headers", 60),
      f("capabilities_check1_detail", "Check 1 detail", "CSP, HSTS, framing, sniffing, referrer, permissions", 120),
      f("capabilities_check2_name", "Check 2 name", "Cookies", 60),
      f("capabilities_check2_detail", "Check 2 detail", "Secure, HttpOnly, SameSite, prefix rules", 120),
      f("capabilities_check3_name", "Check 3 name", "TLS", 60),
      f("capabilities_check3_detail", "Check 3 detail", "Protocol floor, weak ciphers, certificate expiry", 120),
      f("capabilities_check4_name", "Check 4 name", "Redirects", 60),
      f("capabilities_check4_detail", "Check 4 detail", "HTTP to HTTPS, plaintext listeners", 120),
      f("capabilities_check5_name", "Check 5 name", "Exposed files", 60),
      f("capabilities_check5_detail", "Check 5 detail", ".env, .git/config, backup archives", 120),
      f("capabilities_check6_name", "Check 6 name", "Mixed content", 60),
      f("capabilities_check6_detail", "Check 6 detail", "http:// subresources on HTTPS pages", 120),
      f("capabilities_why_title", "Why column heading", "Why it matters", 60),
      f(
        "capabilities_why_body",
        "Why it matters text",
        "Missing transport and header controls are the cheapest path to a session compromise, a defaced page or a leaked secret. Exposed environment files turn a misconfiguration into a full data breach. Regressions appear silently after routine deploys, which is why the posture is measured continuously rather than once.",
        600,
        true
      ),
      f("capabilities_stat1_value", "Stat 1 value", "06", 20),
      f("capabilities_stat1_label", "Stat 1 label", "check families", 60),
      f("capabilities_stat2_value", "Stat 2 value", "100", 20),
      f("capabilities_stat2_label", "Stat 2 label", "point score", 60),
      f("capabilities_stat3_value", "Stat 3 value", "24h", 20),
      f("capabilities_stat3_label", "Stat 3 label", "re-scan cadence", 60),
      f("capabilities_footer_lab_text", "Lab footer text", "Lab targets ship with the stack", 120),
      f(
        "capabilities_footer_lab_urls",
        "Lab footer URLs",
        "https://localhost:8081 \u00b7 http://localhost:8080 \u00b7 https://localhost:8082",
        200
      ),
      f("capabilities_footer_public_text", "Public footer text", "Public targets only on this deployment", 120),
      f(
        "capabilities_footer_public_note",
        "Public footer note",
        "Ownership verification required before every scan",
        120
      ),
    ],
  },
  {
    id: "add_site",
    title: "Add target page",
    detail: "Registration form, CLI note, bundled lab section and fixture cards.",
    fields: [
      f("add_site_eyebrow", "Add-target eyebrow", "Register", 60),
      f("add_site_heading", "Add-target heading", "Add a target", 80),
      f(
        "add_site_intro",
        "Page introduction",
        "Enter the public HTTPS address you operate. The scanner records the final URL, headers, cookies and TLS posture \u2014 it never authenticates, submits forms or writes anything to your infrastructure.",
        400,
        true
      ),
      f("add_site_url_label", "URL field label", "URL", 60),
      f(
        "add_site_url_hint",
        "URL field hint",
        "Include the scheme. http:// is accepted so the redirect check has something to observe.",
        200
      ),
      f("add_site_url_placeholder", "URL placeholder", "https://example.com", 80),
      f("add_site_label_label", "Label field label", "Label", 60),
      f("add_site_label_hint", "Label field hint", "Optional. Shown in the dashboard instead of the raw URL.", 160),
      f("add_site_label_placeholder", "Label placeholder", "Production marketing site", 80),
      f("add_site_submit", "Submit button", "Register target", 60),
      f("add_site_cancel", "Cancel button", "Cancel", 60),
      f(
        "add_site_policy_private",
        "Policy note (private scans allowed)",
        "Localhost, 127.0.0.1 and private ranges are auto-verified for the bundled lab.",
        200
      ),
      f(
        "add_site_policy_public",
        "Policy note (public targets only)",
        "Private, loopback and link-local addresses are blocked on this deployment. Only public sites you can prove ownership of can be scanned.",
        240
      ),
      f("add_site_registered_eyebrow", "Registered eyebrow", "Registered", 60),
      f("add_site_registered_add_another", "Add another button", "Add another", 60),
      f("add_site_registered_open", "Open target button", "Open target", 60),
      f("add_site_cli_heading", "CLI card heading", "CLI equivalent", 80),
      f("add_site_cli_label", "CLI code label", "Register from a pipeline", 80),
      f(
        "add_site_cli_note",
        "CLI note",
        "The CLI is a thin API client, so the ownership gate still applies. Export WEBSENTINEL_TOKEN (JWT) or WEBSENTINEL_API_KEY first.",
        300,
        true
      ),
      f("add_site_lab_eyebrow", "Lab eyebrow", "Bundled lab", 60),
      f("add_site_lab_title", "Lab heading", "Two Nginx fixtures, one command.", 100),
      f(
        "add_site_lab_body",
        "Lab explanation",
        "The compose stack ships an insecure vhost (TLS 1.0, missing headers, exposed .env and .git) and a hardened vhost to compare against. Registering them is optional and idempotent.",
        400,
        true
      ),
      f("add_site_lab_button", "Lab register button", "Register lab targets", 60),
      f(
        "add_site_lab_disabled_notice",
        "Add-target lab disabled notice",
        "Private network scans are disabled on this deployment, so the Docker fixtures cannot be reached from here. Register a public target above, or run the app locally with ALLOW_PRIVATE_NETWORK_SCANS=true to use the bundled lab.",
        400,
        true
      ),
      f("add_site_fixture1_name", "Fixture 1 name", "Insecure Nginx", 60),
      f("add_site_fixture1_detail", "Fixture 1 detail", "TLS 1.0 \u00b7 no headers \u00b7 files exposed", 120),
      f("add_site_fixture2_name", "Fixture 2 name", "Plaintext listener", 60),
      f("add_site_fixture2_detail", "Fixture 2 detail", "No HTTPS redirect \u00b7 insecure cookie", 120),
      f("add_site_fixture3_name", "Fixture 3 name", "Hardened Nginx", 60),
      f("add_site_fixture3_detail", "Fixture 3 detail", "TLS 1.3 \u00b7 strict headers \u00b7 clean", 120),
      f(
        "add_site_lab_registered",
        "Lab registered notice",
        "{count} lab targets registered. Start the Docker lab (docker compose up -d), then open the dashboard.",
        200
      ),
      f(
        "add_site_lab_error_private",
        "Lab disabled error",
        "Private network scans are disabled on this deployment. Enable ALLOW_PRIVATE_NETWORK_SCANS=true on a local lab instance to register the bundled fixtures.",
        240
      ),
    ],
  },
  {
    id: "site_detail",
    title: "Target detail page",
    detail: "Target header, score cards, scan tabs, history table and transport panels.",
    fields: [
      f("site_detail_loading", "Target loading label", "Loading target", 60),
      f("site_detail_breadcrumb", "Breadcrumb root", "Portfolio", 60),
      f("site_detail_not_found_eyebrow", "Target not-found eyebrow", "Not found", 60),
      f("site_detail_not_found_title", "Target not-found heading", "This target is not in your workspace.", 100),
      f(
        "site_detail_not_found_body",
        "Target not-found explanation",
        "It may have been deleted, or it belongs to another operator.",
        200
      ),
      f("site_detail_back_overview", "Back button", "Back to overview", 60),
      f("site_detail_verify_action", "Verify ownership button", "Verify ownership", 60),
      f("site_detail_verified", "Verified button", "Verified", 60),
      f("site_detail_report", "Report button", "Report", 60),
      f("site_detail_scan_now", "Scan now button", "Scan now", 60),
      f("site_detail_delete", "Delete button", "Delete", 60),
      f(
        "site_detail_delete_confirm",
        "Delete confirmation",
        "Delete {hostname} and every scan recorded for it?",
        160
      ),
      f("site_detail_port_line", "Scheme and port line", "{scheme} \u00b7 port {port}", 60),
      f("site_detail_last_scan", "Last scan label", "Last scan {when}", 80),
      f("site_detail_latest_posture", "Score card eyebrow", "Latest posture", 60),
      f(
        "site_detail_score_empty",
        "No-scan score note",
        "No scan has been recorded yet. Verification unlocks scanning for public domains.",
        200
      ),
      f("site_detail_grade_line", "Grade line", "Grade {grade} \u00b7 {word}", 80),
      f("site_detail_scanned", "Scanned label", "Scanned {when}", 80),
      f("site_detail_vs_previous", "Score delta label", "{delta} vs previous", 60),
      f("site_detail_open_findings", "Severity card eyebrow", "Open findings", 60),
      f("site_detail_composition", "Composition card eyebrow", "Score composition", 60),
      f("site_detail_composition_unit", "Composition unit", "earned / max", 60),
      f("site_detail_tab_findings", "Findings tab", "Findings", 60),
      f("site_detail_tab_history", "History tab", "History", 60),
      f("site_detail_tab_transport", "Transport tab", "Transport", 60),
      f("site_detail_tab_verification", "Verification tab", "Verification", 60),
      f(
        "site_detail_scan_failed",
        "Target scan failed notice",
        "This scan failed before any check completed: {error}. The target was unreachable from the scanner.",
        240
      ),
      f("site_detail_clean_eyebrow", "Clean eyebrow", "Clean", 60),
      f("site_detail_clean_title", "Clean heading", "No findings on the latest scan.", 100),
      f(
        "site_detail_clean_body",
        "Clean explanation",
        "Every observed control passed: headers, cookies, TLS, redirects, exposed files and mixed content. Keep the 24-hour cadence running to catch regressions.",
        300,
        true
      ),
      f("site_detail_noscans_eyebrow", "No-scans eyebrow", "No scans", 60),
      f("site_detail_noscans_title", "No-scans heading", "Run the first scan.", 100),
      f(
        "site_detail_noscans_ready",
        "No-scans note (verified)",
        "The target is verified and ready. The first pass takes a few seconds because TLS negotiation is measured directly.",
        300,
        true
      ),
      f(
        "site_detail_noscans_unverified",
        "No-scans note (unverified)",
        "Ownership verification is required before a public domain can be scanned. Open the Verification tab for the DNS and file instructions.",
        300,
        true
      ),
      f("site_detail_trend_title", "Trend heading", "Score trend", 80),
      f("site_detail_trend_completed", "Trend completed count", "{count} completed", 60),
      f("site_detail_trend_empty", "Trend empty text", "Two completed scans are needed to draw a trend.", 160),
      f("site_detail_history_scan", "History header: scan", "Scan", 60),
      f("site_detail_history_when", "History header: when", "When", 60),
      f("site_detail_history_score", "History header: score", "Score", 60),
      f("site_detail_history_status", "History header: status", "Status", 60),
      f("site_detail_history_duration", "History header: duration", "Duration", 60),
      f("site_detail_history_report", "History report link", "Report \u2192", 60),
      f("site_detail_history_empty", "History empty text", "No scans recorded for this target yet.", 160),
      f("site_detail_transport_empty", "Transport empty text", "Transport details appear after the first scan.", 160),
      f("site_detail_record_title", "Record card eyebrow", "Verification record", 60),
      f("site_detail_record_status", "Record: status", "Status", 60),
      f("site_detail_record_method", "Record: method", "Method", 60),
      f("site_detail_record_verified_at", "Record: verified at", "Verified at", 60),
      f("site_detail_record_registered", "Record: registered", "Registered", 60),
      f("site_detail_record_token", "Record: ownership token", "Ownership token", 60),
      f("site_detail_record_verified", "Record status verified", "Verified", 60),
      f("site_detail_record_pending", "Record status pending", "Pending", 60),
      f(
        "site_detail_record_note_local",
        "Record local note",
        "Loopback and private targets are exempt because no third party can prove ownership of localhost.",
        240
      ),
      f(
        "site_detail_record_note",
        "Record verified note",
        "Re-verification is not required after the first success. The proof and timestamp are stored with the target.",
        240
      ),
      f("site_detail_value_not_set", "Empty value fallback", "Not set", 60),
      f("transport_http", "Transport: HTTP panel", "HTTP response", 80),
      f("transport_final_url", "Transport: final URL", "Final URL", 60),
      f("transport_status", "Transport: status", "Status", 60),
      f("transport_content_type", "Transport: content type", "Content type", 60),
      f("transport_server", "Transport: server", "Server", 60),
      f("transport_response_time", "Transport: response time", "Response time", 60),
      f("transport_headers", "Transport: headers panel", "Security headers", 80),
      f("transport_tls", "Transport: TLS panel", "TLS", 60),
      f("transport_tls_engine", "Transport: TLS engine", "engine: {engine}", 80),
      f("transport_tls_not_evaluated", "Transport: TLS not evaluated", "not evaluated", 60),
      f("transport_weak_ciphers", "Transport: weak ciphers label", "Weak ciphers observed", 80),
      f("transport_cert_subject", "Transport: certificate subject", "Subject", 60),
      f("transport_cert_issuer", "Transport: certificate issuer", "Issuer", 60),
      f("transport_cert_valid_from", "Transport: valid from", "Valid from", 60),
      f("transport_cert_valid_until", "Transport: valid until", "Valid until", 60),
      f("transport_cert_days_remaining", "Transport: days remaining", "Days remaining", 60),
      f("transport_cert_trusted", "Transport: trusted", "Trusted", 60),
      f("transport_cert_sans", "Transport: SANs", "SANs", 60),
      f(
        "transport_no_certificate",
        "Transport: no certificate note",
        "No certificate was retrieved for this target.",
        240
      ),
      f("transport_cookies", "Transport: cookies panel", "Cookies", 80),
      f("transport_cookie_name", "Cookie header: name", "Name", 60),
      f("transport_cookie_secure", "Cookie header: secure", "Secure", 60),
      f("transport_cookie_httponly", "Cookie header: HttpOnly", "HttpOnly", 60),
      f("transport_cookie_samesite", "Cookie header: SameSite", "SameSite", 60),
      f("transport_no_cookies", "Transport: no cookies note", "No Set-Cookie header was observed.", 160),
      f("transport_redirect", "Transport: redirect panel", "Redirect behaviour", 80),
      f("transport_redirect_ok", "Transport: redirect ok", "Plaintext requests redirect to HTTPS", 160),
      f("transport_redirect_missing", "Transport: redirect missing", "No permanent HTTPS redirect", 160),
      f("transport_redirect_not_evaluated", "Transport: redirect not evaluated", "Not evaluated", 60),
      f("transport_exposed_files", "Transport: exposed files panel", "Exposed files", 80),
      f("transport_exposed_yes", "Transport: file exposed", "EXPOSED \u00b7 HTTP {status}", 60),
      f("transport_exposed_no", "Transport: file not exposed", "not exposed \u00b7 HTTP {status}", 60),
      f("transport_exposed_none", "Transport: file no response", "no response", 60),
      f("transport_no_files", "Transport: no files note", "No file probes were recorded.", 160),
      f("transport_mixed_content", "Transport: mixed content panel", "Mixed content", 80),
      f("transport_mixed_empty", "Transport: mixed content empty", "No insecure subresources were found.", 160),
      f(
        "transport_mixed_not_evaluated",
        "Transport: mixed content not evaluated",
        "Not evaluated for this response.",
        160
      ),
      f("transport_raw", "Transport: raw payload summary", "Raw scan payload", 80),
    ],
  },
  {
    id: "verification",
    title: "Verification panel",
    detail: "Ownership proof cards (DNS TXT record and hosted token file).",
    fields: [
      f("verify_eyebrow", "Verification panel eyebrow", "Ownership", 60),
      f("verify_local_exempt", "Local exempt note", "Loopback targets are exempt", 120),
      f("verify_button", "Verify button", "Verify now", 60),
      f(
        "verify_done_local",
        "Verified note (local lab)",
        "Local lab target \u2014 no third party could prove ownership, so verification is bypassed.",
        240
      ),
      f(
        "verify_done",
        "Verified note",
        "Ownership proven via {method}. Scans are unlocked for this target.",
        240
      ),
      f("verify_method_fallback", "Verification method fallback", "a verification method", 60),
      f(
        "verify_intro",
        "Verification instructions intro",
        "Run the scan only after you publish one of these two proofs. DNS is favourite; the file method is useful when you cannot edit DNS.",
        300,
        true
      ),
      f("verify_dns_title", "DNS card title", "01 \u00b7 DNS TXT record", 80),
      f("verify_copy_value", "Copy DNS value button", "Copy value", 60),
      f("verify_dns_type", "DNS row: type", "Type", 60),
      f("verify_dns_name", "DNS row: name", "Name", 60),
      f("verify_dns_value", "DNS row: value", "Value", 60),
      f("verify_file_title", "Token file card title", "02 \u00b7 Token file", 80),
      f("verify_copy_token", "Copy token button", "Copy token", 60),
      f("verify_serve_at", "Token file serve label", "Serve at", 60),
      f(
        "verify_file_note",
        "Token file note",
        "Body must be exactly the token, served as text/plain at {path}. {note}",
        240,
        true
      ),
    ],
  },
  {
    id: "finding",
    title: "Finding cards",
    detail: "Labels inside each expandable finding on the target detail page.",
    fields: [
      f("finding_observed", "Observed evidence label", "Observed", 60),
      f("finding_nginx_tab", "Nginx tab label", "Nginx fix", 60),
      f("finding_apache_tab", "Apache tab label", "Apache fix", 60),
      f("finding_remediation_label", "Remediation code label", "{server} remediation", 80),
      f("finding_copy_fix", "Copy fix button", "Copy fix", 60),
      f(
        "finding_no_fix",
        "No-fix note",
        "No server-level snippet is required for this finding.",
        160
      ),
    ],
  },
  {
    id: "report",
    title: "Report page",
    detail: "Toolbar, document labels and notes on the printable report (report title, subtitle and footer are under Branding).",
    fields: [
      f("report_loading", "Report loading label", "Assembling report", 60),
      f("report_unavailable_eyebrow", "Unavailable eyebrow", "Report unavailable", 60),
      f("report_unavailable_title", "Unavailable heading", "This scan cannot be rendered.", 100),
      f(
        "report_unavailable_body",
        "Unavailable explanation",
        "The scan does not exist or belongs to another operator.",
        200
      ),
      f("report_go_back", "Go back button", "Go back", 60),
      f("report_dashboard", "Dashboard button", "Dashboard", 60),
      f("report_back_target", "Back to target button", "\u2190 Target", 60),
      f("report_download_json", "Download JSON button", "Download JSON", 60),
      f("report_print_pdf", "Print button", "Print / Save PDF", 60),
      f(
        "report_failed_notice",
        "Report scan failed notice",
        "This scan failed before any check completed: {error}. The report records the failure for audit purposes.",
        240
      ),
      f("report_score", "Score label", "Score", 60),
      f("report_of_100", "Score scale label", "of 100", 60),
      f("report_grade", "Grade label", "Grade {grade}", 60),
      f("report_generated", "Generated line", "Generated {date} \u00b7 for {who}", 160),
      f("report_generated_for_fallback", "Generated-for fallback", "operator", 60),
      f("report_scan_reference", "Meta: scan reference", "Scan reference", 60),
      f("report_scanned_at", "Meta: scanned at", "Scanned at", 60),
      f("report_duration", "Meta: duration", "Duration", 60),
      f("report_trigger", "Meta: trigger", "Trigger", 60),
      f("report_final_url", "Meta: final URL", "Final URL", 60),
      f("report_http_status", "Meta: HTTP status", "HTTP status", 60),
      f("report_failed_checks", "Meta: failed checks", "Failed checks", 60),
      f("report_engine", "Meta: engine", "Engine", 60),
      f("report_severity_distribution", "Severity section heading", "Severity distribution", 80),
      f("report_score_composition", "Composition section heading", "Score composition", 80),
      f("report_ownership_scope", "Scope section heading", "Ownership & scope", 80),
      f("report_verified", "Scope: verified", "Verified", 60),
      f("report_method", "Scope: method", "Method", 60),
      f("report_checked_at", "Scope: checked at", "Checked at", 60),
      f("report_host", "Scope: host", "Host", 60),
      f("report_yes", "Yes value", "Yes", 20),
      f("report_no", "No value", "No", 20),
      f("report_local_suffix", "Local lab suffix", " (local lab)", 40),
      f(
        "report_scope_note",
        "Scope note",
        "The assessment is non-intrusive: it observes publicly reachable HTTP responses, TLS negotiation and a fixed set of well-known file paths. It does not authenticate, submit forms or modify the target.",
        400,
        true
      ),
      f("report_findings", "Findings section heading", "Findings", 80),
      f("report_findings_count", "Findings count line", "{count} total \u00b7 ordered by severity", 80),
      f(
        "report_no_findings",
        "No-findings text",
        "No findings were recorded. Every observed control passed.",
        160
      ),
      f("report_methodology", "Methodology section heading", "Methodology", 80),
      f("report_finding_heading", "Finding heading line", "Finding {number} \u00b7 {category}", 100),
      f("report_observed_evidence", "Report observed evidence label", "Observed evidence", 60),
      f("report_nginx_remediation", "Nginx remediation label", "Nginx remediation", 60),
      f("report_apache_remediation", "Apache remediation label", "Apache remediation", 60),
      f("report_no_server_change", "No server change note", "No server-level change required.", 160),
      f(
        "report_tip",
        "Print tip",
        "Tip: use your browser's print dialog and choose \u201cSave as PDF\u201d for the archival copy.",
        200
      ),
      f("report_back_to_target", "Back to target link", "Back to target", 60),
    ],
  },
  {
    id: "lab",
    title: "Local lab page",
    detail: "Lab heading, notices, fixture notes, shell snippets, runtime labels and the certificate note.",
    fields: [
      f("lab_loading", "Lab loading label", "Reading system status", 60),
      f("lab_eyebrow", "Lab page eyebrow", "Local lab", 60),
      f("lab_heading", "Lab page heading", "A safe pair of targets.", 80),
      f(
        "lab_intro_local",
        "Introduction (private scans allowed)",
        "The compose stack runs two Nginx vhosts behind self-signed certificates, plus MailHog for regression alerts. Loopback targets skip ownership verification, so the scanner is demonstrable without touching a real domain.",
        500,
        true
      ),
      f(
        "lab_intro_public",
        "Introduction (public targets only)",
        "This hosted deployment blocks private, loopback and link-local targets, so the bundled Docker fixtures cannot be reached from here. Register a public site you control instead, or run the Docker lab locally with private network scans enabled.",
        400,
        true
      ),
      f(
        "lab_disabled_notice",
        "Lab page disabled notice",
        "Private network scans are disabled on this deployment. The bundled Nginx fixtures can only be registered and scanned on a local lab instance with ALLOW_PRIVATE_NETWORK_SCANS=true.",
        300,
        true
      ),
      f("lab_error_private", "Lab page disabled error", "Private network scans are disabled on this deployment.", 160),
      f("lab_register_button", "Register lab targets button", "Register lab targets", 60),
      f("lab_add_real_target", "Add real target button", "Add a real target", 60),
      f("lab_fixtures_title", "Fixtures heading", "Fixtures", 60),
      f("lab_fixtures_tag", "Fixtures tag", "docker compose", 60),
      f(
        "lab_fixture_insecure_detail",
        "Insecure fixture detail",
        "Expect TLS 1.0/1.1, absent headers, an exposed .env/.git and mixed content.",
        240
      ),
      f(
        "lab_fixture_plaintext_detail",
        "Plaintext fixture detail",
        "Expect no HTTPS redirect, an insecure cookie and missing HSTS.",
        200
      ),
      f(
        "lab_fixture_hardened_detail",
        "Hardened fixture detail",
        "Expect a strong score: TLS 1.3, strict CSP and a permanent redirect.",
        200
      ),
      f("lab_stack_title", "Stack section heading", "Start the stack", 80),
      f(
        "lab_stack_body",
        "Stack section note",
        "The Nginx image builds its own self-signed certificate at boot. Ports: 8080 plaintext bad, 8081 TLS bad, 8083 plaintext good, 8082 TLS good, 8025 MailHog UI.",
        400,
        true
      ),
      f("lab_cli_title", "CLI section heading", "Scan from the CLI", 80),
      f(
        "lab_cli_body",
        "CLI section note",
        "Exit code 0 means score above 80 with no critical findings. The insecure fixture intentionally fails, so the CLI returns 1.",
        300,
        true
      ),
      f("lab_runtime_title", "Runtime card heading", "Runtime configuration", 80),
      f("lab_runtime_application", "Runtime: application", "Application", 60),
      f("lab_runtime_public_url", "Runtime: public URL", "Public URL", 60),
      f("lab_runtime_scheduler", "Runtime: scheduler", "Scheduler", 60),
      f("lab_runtime_next_run", "Runtime: next scheduled run", "Next scheduled run", 60),
      f("lab_runtime_timeout", "Runtime: scan timeout", "Scan timeout", 60),
      f("lab_runtime_private_scans", "Runtime: private network scans", "Private network scans", 60),
      f("lab_runtime_alerts", "Runtime: regression alerts", "Regression alerts", 60),
      f("lab_runtime_recipients", "Runtime: alert recipients", "Alert recipients", 60),
      f("lab_runtime_mailhog", "Runtime: MailHog", "MailHog", 60),
      f("lab_not_configured", "Runtime empty fallback", "Not configured", 60),
      f("lab_why_title", "Certificate note eyebrow", "Why a self-signed certificate?", 80),
      f(
        "lab_why_body",
        "Certificate note",
        "Generating trust for localhost would require installing a CA into your operating system. Instead the lab ships a self-signed certificate, and the scanner records it as a finding on purpose \u2014 the certificate check is part of the posture model. The hardened fixture cannot score 100 for the same reason; everything else passes.",
        500,
        true
      ),
      f(
        "lab_compose_code",
        "Start-the-stack snippet",
        "# from the repository root\ndocker compose up -d --build\ndocker compose ps\ndocker compose logs -f bad-nginx",
        600,
        true
      ),
      f(
        "lab_cli_code",
        "CLI scan snippet",
        "# register the three fixtures against your operator account\npython cli.py lab\n\n# or run them from the UI: Local lab -> Register lab targets\npython cli.py scan https://localhost:8081\npython cli.py scan https://localhost:8082",
        600,
        true
      ),
      f("lab_code_shell_label", "Snippet label", "Shell", 40),
      f(
        "lab_registered_notice",
        "Registered notice",
        "{count} lab targets registered. Run a scan from the dashboard.",
        160
      ),
      f("lab_open_dashboard", "Open dashboard link", "Open the dashboard", 60),
    ],
  },
  {
    id: "common",
    title: "Common labels",
    detail: "Status pills and small shared buttons used across pages.",
    fields: [
      f("status_verified", "Verified status label", "Verified", 40),
      f("status_pending", "Pending status label", "Pending", 40),
      f("status_local_suffix", "Local suffix", "(local)", 40),
      f("ui_copy_default", "Copy button", "Copy", 40),
      f("ui_copy_copied", "Copied state", "Copied", 40),
      f("ui_copy_failed", "Copy failed state", "Select manually", 40),
      f("ui_dismiss", "Dismiss button", "Close", 40),
    ],
  },
];

export const CONTENT_FIELDS = {};
export const CONTENT_DEFAULTS = {};
for (const group of CONTENT_GROUPS) {
  for (const field of group.fields) {
    if (CONTENT_FIELDS[field.key]) {
      throw new Error(`Duplicate content key: ${field.key}`);
    }
    CONTENT_FIELDS[field.key] = { ...field, group: group.id, groupTitle: group.title };
    CONTENT_DEFAULTS[field.key] = field.default;
  }
}

/** Resolve a copy key from live content, falling back to the registry default.
 *  Optional `vars` fill `{placeholder}` tokens (unknown tokens are left intact).
 */
export function contentText(content, key, vars) {
  const fallback = Object.prototype.hasOwnProperty.call(CONTENT_DEFAULTS, key)
    ? CONTENT_DEFAULTS[key]
    : "";
  const raw =
    content && typeof content[key] === "string" ? content[key] : fallback;
  if (!vars) return raw;
  return raw.replace(/\{(\w+)\}/g, (match, name) =>
    Object.prototype.hasOwnProperty.call(vars, name) ? String(vars[name]) : match
  );
}
