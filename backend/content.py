"""Administrator-editable website copy ("whole data").

Generated from ``frontend/src/lib/content.js``; regenerate this module from that
registry when fields change so both sides keep identical keys, labels, limits and
defaults.

Overrides are stored as a JSON object in the single ``app_settings`` row
``site_content``. Values are plain text (escaped at every render site), trimmed and
length-limited, and returned merged over the defaults. Unknown keys are ignored.
"""

from __future__ import annotations

import json
from typing import NamedTuple

from sqlalchemy.orm import Session

from backend.models import AppSetting

#: ``app_settings`` key holding the JSON override map.
CONTENT_KEY = "site_content"


class ContentField(NamedTuple):
    label: str
    limit: int
    default: str
    multiline: bool
    group: str


FIELDS: dict[str, ContentField] = {
    # Sign-in screen
    'login_feature_1_term': ContentField('Hero feature 1 term', 60, 'Ownership gate', False, 'login'),
    'login_feature_1_detail': ContentField('Hero feature 1 detail', 160, 'DNS TXT or hosted token file before any scan.', False, 'login'),
    'login_feature_2_term': ContentField('Hero feature 2 term', 60, 'Weighted score', False, 'login'),
    'login_feature_2_detail': ContentField('Hero feature 2 detail', 160, 'Every failure carries a fixed penalty.', False, 'login'),
    'login_feature_3_term': ContentField('Hero feature 3 term', 60, 'Daily cadence', False, 'login'),
    'login_feature_3_detail': ContentField('Hero feature 3 detail', 160, 'Scheduled re-scans flag regressions by email.', False, 'login'),
    'login_feature_4_term': ContentField('Hero feature 4 term', 60, 'Monochrome by default', False, 'login'),
    'login_feature_4_detail': ContentField('Hero feature 4 detail', 160, 'Severity is weight, never colour.', False, 'login'),
    'login_bootstrap_eyebrow': ContentField('First-run eyebrow', 60, 'First run', False, 'login'),
    'login_bootstrap_title': ContentField('First-run title', 80, 'Create the workspace', False, 'login'),
    'login_bootstrap_detail': ContentField('First-run explanation', 400, 'No accounts exist yet. The first account becomes the administrator and the only account that can edit branding and report copy. Everyone who registers afterwards is a scanner operator.', True, 'login'),
    'login_bootstrap_submit': ContentField('First-run button', 60, 'Create workspace', False, 'login'),
    'login_login_eyebrow': ContentField('Sign-in eyebrow', 60, 'Operator access', False, 'login'),
    'login_login_title': ContentField('Sign-in title', 80, 'Sign in', False, 'login'),
    'login_login_detail': ContentField('Sign-in explanation', 400, 'Sign in to register targets and run ownership-gated scans. Branding and report copy are reserved for the administrator.', True, 'login'),
    'login_login_submit': ContentField('Sign-in button', 60, 'Sign in', False, 'login'),
    'login_register_eyebrow': ContentField('Registration eyebrow', 60, 'Scanner access', False, 'login'),
    'login_register_title': ContentField('Registration title', 80, 'Create a scanner account', False, 'login'),
    'login_register_detail': ContentField('Registration explanation', 400, 'Register to add your own targets and run scans. Scanner accounts cannot open the API reference or change the site branding.', True, 'login'),
    'login_register_submit': ContentField('Registration button', 60, 'Create scanner account', False, 'login'),
    'login_field_full_name': ContentField('Full name label', 60, 'Full name', False, 'login'),
    'login_field_full_name_placeholder': ContentField('Full name placeholder', 60, 'Alex Morgan', False, 'login'),
    'login_field_email': ContentField('Email label', 60, 'Email', False, 'login'),
    'login_field_email_placeholder': ContentField('Email placeholder', 80, 'operator@example.com', False, 'login'),
    'login_field_password': ContentField('Password label', 60, 'Password', False, 'login'),
    'login_field_password_hint': ContentField('Password hint', 160, 'Minimum 10 characters. Stored as a scrypt hash.', False, 'login'),
    'login_field_password_placeholder_new': ContentField('New password placeholder', 60, 'At least 10 characters', False, 'login'),
    'login_field_password_placeholder': ContentField('Password placeholder', 60, '••••••••••', False, 'login'),
    'login_api_online': ContentField('API online status', 60, 'API online', False, 'login'),
    'login_api_unreachable': ContentField('API unreachable status', 60, 'API unreachable', False, 'login'),
    'login_api_checking': ContentField('API checking status', 60, 'Checking API', False, 'login'),
    'login_bootstrap_alt': ContentField('First-run alternate prompt', 120, 'Already initialised this workspace elsewhere?', False, 'login'),
    'login_bootstrap_alt_action': ContentField('First-run alternate link', 60, 'Sign in instead', False, 'login'),
    'login_login_alt': ContentField('Sign-in alternate prompt', 120, 'Need an account?', False, 'login'),
    'login_login_alt_action': ContentField('Sign-in alternate link', 60, 'Register as a scanner', False, 'login'),
    'login_login_alt_note': ContentField('Sign-in alternate note', 200, 'Only the administrator can edit branding and open the API reference.', False, 'login'),
    'login_registration_closed': ContentField('Registration closed notice', 240, 'Scanner registration is closed on this workspace. Ask the administrator for an account.', False, 'login'),
    'login_register_alt': ContentField('Registration alternate prompt', 120, 'Already have an account?', False, 'login'),
    'login_register_alt_action': ContentField('Registration alternate link', 60, 'Sign in', False, 'login'),
    'login_footer_overview': ContentField('Sign-in footer link', 60, 'Overview', False, 'login'),
    'login_password_error': ContentField('Short password error', 160, 'Choose a password with at least 10 characters.', False, 'login'),
    # Header, footer & shell
    'nav_dashboard': ContentField('Dashboard nav link', 60, 'Dashboard', False, 'layout'),
    'nav_add_site': ContentField('Add-site nav link', 60, 'Add site', False, 'layout'),
    'nav_lab': ContentField('Local-lab nav link', 60, 'Local lab', False, 'layout'),
    'nav_admin': ContentField('Admin nav link', 60, 'Admin', False, 'layout'),
    'nav_sign_out': ContentField('Sign-out button', 60, 'Sign out', False, 'layout'),
    'nav_sign_in': ContentField('Sign-in link', 60, 'Sign in', False, 'layout'),
    'nav_role_admin': ContentField('Administrator tag', 60, 'Admin', False, 'layout'),
    'nav_role_scanner': ContentField('Scanner tag', 60, 'Scanner', False, 'layout'),
    'footer_overview': ContentField('Footer overview label', 60, 'Overview', False, 'layout'),
    'footer_workspace': ContentField('Footer workspace label', 60, 'Workspace', False, 'layout'),
    'footer_mailhog': ContentField('MailHog link', 60, 'MailHog', False, 'layout'),
    'shell_loading': ContentField('Workspace loading label', 80, 'Loading workspace', False, 'layout'),
    'not_found_eyebrow': ContentField('Not-found eyebrow', 40, '404', False, 'layout'),
    'not_found_title': ContentField('Not-found heading', 80, 'This page does not exist.', False, 'layout'),
    'not_found_body': ContentField('Not-found explanation', 300, 'The address may be mistyped, or the target it pointed at was deleted. The overview is the safest place to continue.', True, 'layout'),
    'not_found_action': ContentField('Not-found button', 60, 'Back to overview', False, 'layout'),
    # Dashboard
    'dashboard_eyebrow': ContentField('Dashboard eyebrow', 60, 'Portfolio', False, 'dashboard'),
    'dashboard_heading': ContentField('Dashboard heading', 80, 'Posture overview', False, 'dashboard'),
    'dashboard_intro_one': ContentField('Intro with one target', 240, '{count} registered target, scored against the same deterministic model.', True, 'dashboard'),
    'dashboard_intro_many': ContentField('Intro with several targets', 240, '{count} registered targets, scored against the same deterministic model.', True, 'dashboard'),
    'dashboard_intro_empty': ContentField('Intro with no targets', 240, 'Register a domain, prove ownership, and the scanner takes it from there.', True, 'dashboard'),
    'dashboard_action_lab': ContentField('Add lab targets button', 60, 'Add lab targets', False, 'dashboard'),
    'dashboard_action_run_all': ContentField('Run all scans button', 60, 'Run all scans', False, 'dashboard'),
    'dashboard_action_add_site': ContentField('Add site button', 60, 'Add site', False, 'dashboard'),
    'dashboard_job_running': ContentField('Scan progress label', 120, 'Running scans — {done} of {total} targets processed', False, 'dashboard'),
    'dashboard_job_starting': ContentField('Scan starting label', 60, 'Starting scans…', False, 'dashboard'),
    'dashboard_empty_eyebrow': ContentField('Empty-state eyebrow', 60, 'No targets yet', False, 'dashboard'),
    'dashboard_empty_title': ContentField('Empty-state heading', 80, 'Start with a domain you own.', False, 'dashboard'),
    'dashboard_empty_action_add': ContentField('Empty-state add button', 60, 'Add your first site', False, 'dashboard'),
    'dashboard_empty_action_lab': ContentField('Empty-state lab button', 60, 'Register the Docker lab', False, 'dashboard'),
    'dashboard_empty_body_public': ContentField('Empty-state verification note', 240, 'Verification is required before a public domain is scanned: publish a DNS TXT record or host a token file.', True, 'dashboard'),
    'dashboard_empty_body_private': ContentField('Empty-state lab note', 240, 'Loopback and private lab targets are exempt, so the bundled insecure and hardened Nginx containers work out of the box.', True, 'dashboard'),
    'dashboard_empty_body_private_disabled': ContentField('Empty-state restricted note', 240, 'Private, loopback and lab targets are disabled on this deployment, so only public sites you have proven you own can be scanned.', True, 'dashboard'),
    'dashboard_stat_average': ContentField('Average score stat label', 60, 'Average score', False, 'dashboard'),
    'dashboard_stat_average_empty': ContentField('Average score empty hint', 80, 'No completed scans', False, 'dashboard'),
    'dashboard_stat_targets': ContentField('Targets stat label', 60, 'Targets', False, 'dashboard'),
    'dashboard_stat_targets_hint': ContentField('Targets stat hint', 80, '{verified} verified · {pending} pending', False, 'dashboard'),
    'dashboard_stat_critical': ContentField('Open critical stat label', 60, 'Open critical', False, 'dashboard'),
    'dashboard_stat_critical_hint': ContentField('Open critical stat hint', 80, '{count} high severity findings', False, 'dashboard'),
    'dashboard_stat_scans': ContentField('Scans stat label', 60, 'Scans · 24h', False, 'dashboard'),
    'dashboard_stat_scans_last': ContentField('Scans stat last-run hint', 60, 'Last {when}', False, 'dashboard'),
    'dashboard_stat_scans_empty': ContentField('Scans stat empty hint', 60, 'No scans yet', False, 'dashboard'),
    'dashboard_chart_title': ContentField('Chart heading', 80, 'Score by target', False, 'dashboard'),
    'dashboard_chart_tag': ContentField('Chart tag', 60, 'Latest scan', False, 'dashboard'),
    'dashboard_chart_empty': ContentField('Chart empty text', 160, 'Run a scan to populate the score chart.', False, 'dashboard'),
    'dashboard_attention_title': ContentField('Attention heading', 80, 'Needs attention', False, 'dashboard'),
    'dashboard_attention_tag': ContentField('Attention tag', 60, 'Critical', False, 'dashboard'),
    'dashboard_attention_empty': ContentField('Attention empty text', 160, 'No open critical findings across the latest scans.', False, 'dashboard'),
    'dashboard_attention_unit': ContentField('Attention count unit', 40, 'critical', False, 'dashboard'),
    'dashboard_targets_title': ContentField('Targets heading', 80, 'Targets', False, 'dashboard'),
    'dashboard_targets_pending': ContentField('Targets pending tag', 80, '{count} awaiting verification', False, 'dashboard'),
    'dashboard_targets_all_verified': ContentField('Targets verified tag', 60, 'All verified', False, 'dashboard'),
    'dashboard_table_target': ContentField('Table header: target', 60, 'Target', False, 'dashboard'),
    'dashboard_table_ownership': ContentField('Table header: ownership', 60, 'Ownership', False, 'dashboard'),
    'dashboard_table_score': ContentField('Table header: score', 60, 'Score', False, 'dashboard'),
    'dashboard_table_critical': ContentField('Table header: critical', 60, 'Critical', False, 'dashboard'),
    'dashboard_table_last_scan': ContentField('Table header: last scan', 60, 'Last scan', False, 'dashboard'),
    'dashboard_table_hint': ContentField('Table hint', 200, 'Select a row to open its detail view and remediation plan.', False, 'dashboard'),
    'dashboard_not_scanned': ContentField('Not-scanned label', 60, 'Not scanned', False, 'dashboard'),
    'dashboard_tooltip_score': ContentField('Chart tooltip score', 60, 'Score {score} · {grade}', False, 'dashboard'),
    # Capabilities panel
    'capabilities_eyebrow': ContentField('Panel eyebrow', 80, 'Capabilities & field guide', False, 'capabilities'),
    'capabilities_heading': ContentField('Panel heading', 120, 'Six observation families. One defensible score.', False, 'capabilities'),
    'capabilities_intro': ContentField('Panel introduction', 400, '{app} observes only. It never logs in, submits forms or changes your infrastructure. Every failure ships with a copy-paste remediation.', True, 'capabilities'),
    'capabilities_how_title': ContentField('How-to column heading', 60, 'How to scan', False, 'capabilities'),
    'capabilities_step1_title': ContentField('Step 1 title', 80, 'Enter the domain', False, 'capabilities'),
    'capabilities_step1_body': ContentField('Step 1 detail', 240, 'Register the URL you operate. Everything you add stays scoped to your workspace and is never shared.', True, 'capabilities'),
    'capabilities_step2_title': ContentField('Step 2 title', 80, 'Prove ownership', False, 'capabilities'),
    'capabilities_step2_body': ContentField('Step 2 detail', 240, 'Publish a DNS TXT record or host a one-line token file. Localhost and private lab targets are exempt.', True, 'capabilities'),
    'capabilities_step2_body_restricted': ContentField('Step 2 detail (restricted deployment)', 240, 'Publish a DNS TXT record or host a one-line token file. Private, loopback and lab targets are disabled on this deployment.', True, 'capabilities'),
    'capabilities_step3_title': ContentField('Step 3 title', 80, 'Scan and track', False, 'capabilities'),
    'capabilities_step3_body': ContentField('Step 3 detail', 240, 'Run a deterministic scan, read the weighted score, copy the exact Nginx or Apache fix, and re-scan daily.', True, 'capabilities'),
    'capabilities_what_title': ContentField('Checks column heading', 60, 'What we scan', False, 'capabilities'),
    'capabilities_check1_name': ContentField('Check 1 name', 60, 'Headers', False, 'capabilities'),
    'capabilities_check1_detail': ContentField('Check 1 detail', 120, 'CSP, HSTS, framing, sniffing, referrer, permissions', False, 'capabilities'),
    'capabilities_check2_name': ContentField('Check 2 name', 60, 'Cookies', False, 'capabilities'),
    'capabilities_check2_detail': ContentField('Check 2 detail', 120, 'Secure, HttpOnly, SameSite, prefix rules', False, 'capabilities'),
    'capabilities_check3_name': ContentField('Check 3 name', 60, 'TLS', False, 'capabilities'),
    'capabilities_check3_detail': ContentField('Check 3 detail', 120, 'Protocol floor, weak ciphers, certificate expiry', False, 'capabilities'),
    'capabilities_check4_name': ContentField('Check 4 name', 60, 'Redirects', False, 'capabilities'),
    'capabilities_check4_detail': ContentField('Check 4 detail', 120, 'HTTP to HTTPS, plaintext listeners', False, 'capabilities'),
    'capabilities_check5_name': ContentField('Check 5 name', 60, 'Exposed files', False, 'capabilities'),
    'capabilities_check5_detail': ContentField('Check 5 detail', 120, '.env, .git/config, backup archives', False, 'capabilities'),
    'capabilities_check6_name': ContentField('Check 6 name', 60, 'Mixed content', False, 'capabilities'),
    'capabilities_check6_detail': ContentField('Check 6 detail', 120, 'http:// subresources on HTTPS pages', False, 'capabilities'),
    'capabilities_why_title': ContentField('Why column heading', 60, 'Why it matters', False, 'capabilities'),
    'capabilities_why_body': ContentField('Why it matters text', 600, 'Missing transport and header controls are the cheapest path to a session compromise, a defaced page or a leaked secret. Exposed environment files turn a misconfiguration into a full data breach. Regressions appear silently after routine deploys, which is why the posture is measured continuously rather than once.', True, 'capabilities'),
    'capabilities_stat1_value': ContentField('Stat 1 value', 20, '06', False, 'capabilities'),
    'capabilities_stat1_label': ContentField('Stat 1 label', 60, 'check families', False, 'capabilities'),
    'capabilities_stat2_value': ContentField('Stat 2 value', 20, '100', False, 'capabilities'),
    'capabilities_stat2_label': ContentField('Stat 2 label', 60, 'point score', False, 'capabilities'),
    'capabilities_stat3_value': ContentField('Stat 3 value', 20, '24h', False, 'capabilities'),
    'capabilities_stat3_label': ContentField('Stat 3 label', 60, 're-scan cadence', False, 'capabilities'),
    'capabilities_footer_lab_text': ContentField('Lab footer text', 120, 'Lab targets ship with the stack', False, 'capabilities'),
    'capabilities_footer_lab_urls': ContentField('Lab footer URLs', 200, 'https://localhost:8081 · http://localhost:8080 · https://localhost:8082', False, 'capabilities'),
    'capabilities_footer_public_text': ContentField('Public footer text', 120, 'Public targets only on this deployment', False, 'capabilities'),
    'capabilities_footer_public_note': ContentField('Public footer note', 120, 'Ownership verification required before every scan', False, 'capabilities'),
    # Add target page
    'add_site_eyebrow': ContentField('Add-target eyebrow', 60, 'Register', False, 'add_site'),
    'add_site_heading': ContentField('Add-target heading', 80, 'Add a target', False, 'add_site'),
    'add_site_intro': ContentField('Page introduction', 400, 'Enter the public HTTPS address you operate. The scanner records the final URL, headers, cookies and TLS posture — it never authenticates, submits forms or writes anything to your infrastructure.', True, 'add_site'),
    'add_site_url_label': ContentField('URL field label', 60, 'URL', False, 'add_site'),
    'add_site_url_hint': ContentField('URL field hint', 200, 'Include the scheme. http:// is accepted so the redirect check has something to observe.', False, 'add_site'),
    'add_site_url_placeholder': ContentField('URL placeholder', 80, 'https://example.com', False, 'add_site'),
    'add_site_label_label': ContentField('Label field label', 60, 'Label', False, 'add_site'),
    'add_site_label_hint': ContentField('Label field hint', 160, 'Optional. Shown in the dashboard instead of the raw URL.', False, 'add_site'),
    'add_site_label_placeholder': ContentField('Label placeholder', 80, 'Production marketing site', False, 'add_site'),
    'add_site_submit': ContentField('Submit button', 60, 'Register target', False, 'add_site'),
    'add_site_cancel': ContentField('Cancel button', 60, 'Cancel', False, 'add_site'),
    'add_site_policy_private': ContentField('Policy note (private scans allowed)', 200, 'Localhost, 127.0.0.1 and private ranges are auto-verified for the bundled lab.', False, 'add_site'),
    'add_site_policy_public': ContentField('Policy note (public targets only)', 240, 'Private, loopback and link-local addresses are blocked on this deployment. Only public sites you can prove ownership of can be scanned.', False, 'add_site'),
    'add_site_registered_eyebrow': ContentField('Registered eyebrow', 60, 'Registered', False, 'add_site'),
    'add_site_registered_add_another': ContentField('Add another button', 60, 'Add another', False, 'add_site'),
    'add_site_registered_open': ContentField('Open target button', 60, 'Open target', False, 'add_site'),
    'add_site_cli_heading': ContentField('CLI card heading', 80, 'CLI equivalent', False, 'add_site'),
    'add_site_cli_label': ContentField('CLI code label', 80, 'Register from a pipeline', False, 'add_site'),
    'add_site_cli_note': ContentField('CLI note', 300, 'The CLI is a thin API client, so the ownership gate still applies. Export WEBSENTINEL_TOKEN (JWT) or WEBSENTINEL_API_KEY first.', True, 'add_site'),
    'add_site_lab_eyebrow': ContentField('Lab eyebrow', 60, 'Bundled lab', False, 'add_site'),
    'add_site_lab_title': ContentField('Lab heading', 100, 'Two Nginx fixtures, one command.', False, 'add_site'),
    'add_site_lab_body': ContentField('Lab explanation', 400, 'The compose stack ships an insecure vhost (TLS 1.0, missing headers, exposed .env and .git) and a hardened vhost to compare against. Registering them is optional and idempotent.', True, 'add_site'),
    'add_site_lab_button': ContentField('Lab register button', 60, 'Register lab targets', False, 'add_site'),
    'add_site_lab_disabled_notice': ContentField('Add-target lab disabled notice', 400, 'Private network scans are disabled on this deployment, so the Docker fixtures cannot be reached from here. Register a public target above, or run the app locally with ALLOW_PRIVATE_NETWORK_SCANS=true to use the bundled lab.', True, 'add_site'),
    'add_site_fixture1_name': ContentField('Fixture 1 name', 60, 'Insecure Nginx', False, 'add_site'),
    'add_site_fixture1_detail': ContentField('Fixture 1 detail', 120, 'TLS 1.0 · no headers · files exposed', False, 'add_site'),
    'add_site_fixture2_name': ContentField('Fixture 2 name', 60, 'Plaintext listener', False, 'add_site'),
    'add_site_fixture2_detail': ContentField('Fixture 2 detail', 120, 'No HTTPS redirect · insecure cookie', False, 'add_site'),
    'add_site_fixture3_name': ContentField('Fixture 3 name', 60, 'Hardened Nginx', False, 'add_site'),
    'add_site_fixture3_detail': ContentField('Fixture 3 detail', 120, 'TLS 1.3 · strict headers · clean', False, 'add_site'),
    'add_site_lab_registered': ContentField('Lab registered notice', 200, '{count} lab targets registered. Start the Docker lab (docker compose up -d), then open the dashboard.', False, 'add_site'),
    'add_site_lab_error_private': ContentField('Lab disabled error', 240, 'Private network scans are disabled on this deployment. Enable ALLOW_PRIVATE_NETWORK_SCANS=true on a local lab instance to register the bundled fixtures.', False, 'add_site'),
    # Target detail page
    'site_detail_loading': ContentField('Target loading label', 60, 'Loading target', False, 'site_detail'),
    'site_detail_breadcrumb': ContentField('Breadcrumb root', 60, 'Portfolio', False, 'site_detail'),
    'site_detail_not_found_eyebrow': ContentField('Target not-found eyebrow', 60, 'Not found', False, 'site_detail'),
    'site_detail_not_found_title': ContentField('Target not-found heading', 100, 'This target is not in your workspace.', False, 'site_detail'),
    'site_detail_not_found_body': ContentField('Target not-found explanation', 200, 'It may have been deleted, or it belongs to another operator.', False, 'site_detail'),
    'site_detail_back_overview': ContentField('Back button', 60, 'Back to overview', False, 'site_detail'),
    'site_detail_verify_action': ContentField('Verify ownership button', 60, 'Verify ownership', False, 'site_detail'),
    'site_detail_verified': ContentField('Verified button', 60, 'Verified', False, 'site_detail'),
    'site_detail_report': ContentField('Report button', 60, 'Report', False, 'site_detail'),
    'site_detail_scan_now': ContentField('Scan now button', 60, 'Scan now', False, 'site_detail'),
    'site_detail_delete': ContentField('Delete button', 60, 'Delete', False, 'site_detail'),
    'site_detail_delete_confirm': ContentField('Delete confirmation', 160, 'Delete {hostname} and every scan recorded for it?', False, 'site_detail'),
    'site_detail_port_line': ContentField('Scheme and port line', 60, '{scheme} · port {port}', False, 'site_detail'),
    'site_detail_last_scan': ContentField('Last scan label', 80, 'Last scan {when}', False, 'site_detail'),
    'site_detail_latest_posture': ContentField('Score card eyebrow', 60, 'Latest posture', False, 'site_detail'),
    'site_detail_score_empty': ContentField('No-scan score note', 200, 'No scan has been recorded yet. Verification unlocks scanning for public domains.', False, 'site_detail'),
    'site_detail_grade_line': ContentField('Grade line', 80, 'Grade {grade} · {word}', False, 'site_detail'),
    'site_detail_scanned': ContentField('Scanned label', 80, 'Scanned {when}', False, 'site_detail'),
    'site_detail_vs_previous': ContentField('Score delta label', 60, '{delta} vs previous', False, 'site_detail'),
    'site_detail_open_findings': ContentField('Severity card eyebrow', 60, 'Open findings', False, 'site_detail'),
    'site_detail_composition': ContentField('Composition card eyebrow', 60, 'Score composition', False, 'site_detail'),
    'site_detail_composition_unit': ContentField('Composition unit', 60, 'earned / max', False, 'site_detail'),
    'site_detail_tab_findings': ContentField('Findings tab', 60, 'Findings', False, 'site_detail'),
    'site_detail_tab_history': ContentField('History tab', 60, 'History', False, 'site_detail'),
    'site_detail_tab_transport': ContentField('Transport tab', 60, 'Transport', False, 'site_detail'),
    'site_detail_tab_verification': ContentField('Verification tab', 60, 'Verification', False, 'site_detail'),
    'site_detail_scan_failed': ContentField('Target scan failed notice', 240, 'This scan failed before any check completed: {error}. The target was unreachable from the scanner.', False, 'site_detail'),
    'site_detail_clean_eyebrow': ContentField('Clean eyebrow', 60, 'Clean', False, 'site_detail'),
    'site_detail_clean_title': ContentField('Clean heading', 100, 'No findings on the latest scan.', False, 'site_detail'),
    'site_detail_clean_body': ContentField('Clean explanation', 300, 'Every observed control passed: headers, cookies, TLS, redirects, exposed files and mixed content. Keep the 24-hour cadence running to catch regressions.', True, 'site_detail'),
    'site_detail_noscans_eyebrow': ContentField('No-scans eyebrow', 60, 'No scans', False, 'site_detail'),
    'site_detail_noscans_title': ContentField('No-scans heading', 100, 'Run the first scan.', False, 'site_detail'),
    'site_detail_noscans_ready': ContentField('No-scans note (verified)', 300, 'The target is verified and ready. The first pass takes a few seconds because TLS negotiation is measured directly.', True, 'site_detail'),
    'site_detail_noscans_unverified': ContentField('No-scans note (unverified)', 300, 'Ownership verification is required before a public domain can be scanned. Open the Verification tab for the DNS and file instructions.', True, 'site_detail'),
    'site_detail_trend_title': ContentField('Trend heading', 80, 'Score trend', False, 'site_detail'),
    'site_detail_trend_completed': ContentField('Trend completed count', 60, '{count} completed', False, 'site_detail'),
    'site_detail_trend_empty': ContentField('Trend empty text', 160, 'Two completed scans are needed to draw a trend.', False, 'site_detail'),
    'site_detail_history_scan': ContentField('History header: scan', 60, 'Scan', False, 'site_detail'),
    'site_detail_history_when': ContentField('History header: when', 60, 'When', False, 'site_detail'),
    'site_detail_history_score': ContentField('History header: score', 60, 'Score', False, 'site_detail'),
    'site_detail_history_status': ContentField('History header: status', 60, 'Status', False, 'site_detail'),
    'site_detail_history_duration': ContentField('History header: duration', 60, 'Duration', False, 'site_detail'),
    'site_detail_history_report': ContentField('History report link', 60, 'Report →', False, 'site_detail'),
    'site_detail_history_empty': ContentField('History empty text', 160, 'No scans recorded for this target yet.', False, 'site_detail'),
    'site_detail_transport_empty': ContentField('Transport empty text', 160, 'Transport details appear after the first scan.', False, 'site_detail'),
    'site_detail_record_title': ContentField('Record card eyebrow', 60, 'Verification record', False, 'site_detail'),
    'site_detail_record_status': ContentField('Record: status', 60, 'Status', False, 'site_detail'),
    'site_detail_record_method': ContentField('Record: method', 60, 'Method', False, 'site_detail'),
    'site_detail_record_verified_at': ContentField('Record: verified at', 60, 'Verified at', False, 'site_detail'),
    'site_detail_record_registered': ContentField('Record: registered', 60, 'Registered', False, 'site_detail'),
    'site_detail_record_token': ContentField('Record: ownership token', 60, 'Ownership token', False, 'site_detail'),
    'site_detail_record_verified': ContentField('Record status verified', 60, 'Verified', False, 'site_detail'),
    'site_detail_record_pending': ContentField('Record status pending', 60, 'Pending', False, 'site_detail'),
    'site_detail_record_note_local': ContentField('Record local note', 240, 'Loopback and private targets are exempt because no third party can prove ownership of localhost.', False, 'site_detail'),
    'site_detail_record_note': ContentField('Record verified note', 240, 'Re-verification is not required after the first success. The proof and timestamp are stored with the target.', False, 'site_detail'),
    'site_detail_value_not_set': ContentField('Empty value fallback', 60, 'Not set', False, 'site_detail'),
    'transport_http': ContentField('Transport: HTTP panel', 80, 'HTTP response', False, 'site_detail'),
    'transport_final_url': ContentField('Transport: final URL', 60, 'Final URL', False, 'site_detail'),
    'transport_status': ContentField('Transport: status', 60, 'Status', False, 'site_detail'),
    'transport_content_type': ContentField('Transport: content type', 60, 'Content type', False, 'site_detail'),
    'transport_server': ContentField('Transport: server', 60, 'Server', False, 'site_detail'),
    'transport_response_time': ContentField('Transport: response time', 60, 'Response time', False, 'site_detail'),
    'transport_headers': ContentField('Transport: headers panel', 80, 'Security headers', False, 'site_detail'),
    'transport_tls': ContentField('Transport: TLS panel', 60, 'TLS', False, 'site_detail'),
    'transport_tls_engine': ContentField('Transport: TLS engine', 80, 'engine: {engine}', False, 'site_detail'),
    'transport_tls_not_evaluated': ContentField('Transport: TLS not evaluated', 60, 'not evaluated', False, 'site_detail'),
    'transport_weak_ciphers': ContentField('Transport: weak ciphers label', 80, 'Weak ciphers observed', False, 'site_detail'),
    'transport_cert_subject': ContentField('Transport: certificate subject', 60, 'Subject', False, 'site_detail'),
    'transport_cert_issuer': ContentField('Transport: certificate issuer', 60, 'Issuer', False, 'site_detail'),
    'transport_cert_valid_from': ContentField('Transport: valid from', 60, 'Valid from', False, 'site_detail'),
    'transport_cert_valid_until': ContentField('Transport: valid until', 60, 'Valid until', False, 'site_detail'),
    'transport_cert_days_remaining': ContentField('Transport: days remaining', 60, 'Days remaining', False, 'site_detail'),
    'transport_cert_trusted': ContentField('Transport: trusted', 60, 'Trusted', False, 'site_detail'),
    'transport_cert_sans': ContentField('Transport: SANs', 60, 'SANs', False, 'site_detail'),
    'transport_no_certificate': ContentField('Transport: no certificate note', 240, 'No certificate was retrieved for this target.', False, 'site_detail'),
    'transport_cookies': ContentField('Transport: cookies panel', 80, 'Cookies', False, 'site_detail'),
    'transport_cookie_name': ContentField('Cookie header: name', 60, 'Name', False, 'site_detail'),
    'transport_cookie_secure': ContentField('Cookie header: secure', 60, 'Secure', False, 'site_detail'),
    'transport_cookie_httponly': ContentField('Cookie header: HttpOnly', 60, 'HttpOnly', False, 'site_detail'),
    'transport_cookie_samesite': ContentField('Cookie header: SameSite', 60, 'SameSite', False, 'site_detail'),
    'transport_no_cookies': ContentField('Transport: no cookies note', 160, 'No Set-Cookie header was observed.', False, 'site_detail'),
    'transport_redirect': ContentField('Transport: redirect panel', 80, 'Redirect behaviour', False, 'site_detail'),
    'transport_redirect_ok': ContentField('Transport: redirect ok', 160, 'Plaintext requests redirect to HTTPS', False, 'site_detail'),
    'transport_redirect_missing': ContentField('Transport: redirect missing', 160, 'No permanent HTTPS redirect', False, 'site_detail'),
    'transport_redirect_not_evaluated': ContentField('Transport: redirect not evaluated', 60, 'Not evaluated', False, 'site_detail'),
    'transport_exposed_files': ContentField('Transport: exposed files panel', 80, 'Exposed files', False, 'site_detail'),
    'transport_exposed_yes': ContentField('Transport: file exposed', 60, 'EXPOSED · HTTP {status}', False, 'site_detail'),
    'transport_exposed_no': ContentField('Transport: file not exposed', 60, 'not exposed · HTTP {status}', False, 'site_detail'),
    'transport_exposed_none': ContentField('Transport: file no response', 60, 'no response', False, 'site_detail'),
    'transport_no_files': ContentField('Transport: no files note', 160, 'No file probes were recorded.', False, 'site_detail'),
    'transport_mixed_content': ContentField('Transport: mixed content panel', 80, 'Mixed content', False, 'site_detail'),
    'transport_mixed_empty': ContentField('Transport: mixed content empty', 160, 'No insecure subresources were found.', False, 'site_detail'),
    'transport_mixed_not_evaluated': ContentField('Transport: mixed content not evaluated', 160, 'Not evaluated for this response.', False, 'site_detail'),
    'transport_raw': ContentField('Transport: raw payload summary', 80, 'Raw scan payload', False, 'site_detail'),
    # Verification panel
    'verify_eyebrow': ContentField('Verification panel eyebrow', 60, 'Ownership', False, 'verification'),
    'verify_local_exempt': ContentField('Local exempt note', 120, 'Loopback targets are exempt', False, 'verification'),
    'verify_button': ContentField('Verify button', 60, 'Verify now', False, 'verification'),
    'verify_done_local': ContentField('Verified note (local lab)', 240, 'Local lab target — no third party could prove ownership, so verification is bypassed.', False, 'verification'),
    'verify_done': ContentField('Verified note', 240, 'Ownership proven via {method}. Scans are unlocked for this target.', False, 'verification'),
    'verify_method_fallback': ContentField('Verification method fallback', 60, 'a verification method', False, 'verification'),
    'verify_intro': ContentField('Verification instructions intro', 300, 'Run the scan only after you publish one of these two proofs. DNS is favourite; the file method is useful when you cannot edit DNS.', True, 'verification'),
    'verify_dns_title': ContentField('DNS card title', 80, '01 · DNS TXT record', False, 'verification'),
    'verify_copy_value': ContentField('Copy DNS value button', 60, 'Copy value', False, 'verification'),
    'verify_dns_type': ContentField('DNS row: type', 60, 'Type', False, 'verification'),
    'verify_dns_name': ContentField('DNS row: name', 60, 'Name', False, 'verification'),
    'verify_dns_value': ContentField('DNS row: value', 60, 'Value', False, 'verification'),
    'verify_file_title': ContentField('Token file card title', 80, '02 · Token file', False, 'verification'),
    'verify_copy_token': ContentField('Copy token button', 60, 'Copy token', False, 'verification'),
    'verify_serve_at': ContentField('Token file serve label', 60, 'Serve at', False, 'verification'),
    'verify_file_note': ContentField('Token file note', 240, 'Body must be exactly the token, served as text/plain at {path}. {note}', True, 'verification'),
    # Finding cards
    'finding_observed': ContentField('Observed evidence label', 60, 'Observed', False, 'finding'),
    'finding_nginx_tab': ContentField('Nginx tab label', 60, 'Nginx fix', False, 'finding'),
    'finding_apache_tab': ContentField('Apache tab label', 60, 'Apache fix', False, 'finding'),
    'finding_remediation_label': ContentField('Remediation code label', 80, '{server} remediation', False, 'finding'),
    'finding_copy_fix': ContentField('Copy fix button', 60, 'Copy fix', False, 'finding'),
    'finding_no_fix': ContentField('No-fix note', 160, 'No server-level snippet is required for this finding.', False, 'finding'),
    # Report page
    'report_loading': ContentField('Report loading label', 60, 'Assembling report', False, 'report'),
    'report_unavailable_eyebrow': ContentField('Unavailable eyebrow', 60, 'Report unavailable', False, 'report'),
    'report_unavailable_title': ContentField('Unavailable heading', 100, 'This scan cannot be rendered.', False, 'report'),
    'report_unavailable_body': ContentField('Unavailable explanation', 200, 'The scan does not exist or belongs to another operator.', False, 'report'),
    'report_go_back': ContentField('Go back button', 60, 'Go back', False, 'report'),
    'report_dashboard': ContentField('Dashboard button', 60, 'Dashboard', False, 'report'),
    'report_back_target': ContentField('Back to target button', 60, '← Target', False, 'report'),
    'report_download_json': ContentField('Download JSON button', 60, 'Download JSON', False, 'report'),
    'report_print_pdf': ContentField('Print button', 60, 'Print / Save PDF', False, 'report'),
    'report_failed_notice': ContentField('Report scan failed notice', 240, 'This scan failed before any check completed: {error}. The report records the failure for audit purposes.', False, 'report'),
    'report_score': ContentField('Score label', 60, 'Score', False, 'report'),
    'report_of_100': ContentField('Score scale label', 60, 'of 100', False, 'report'),
    'report_grade': ContentField('Grade label', 60, 'Grade {grade}', False, 'report'),
    'report_generated': ContentField('Generated line', 160, 'Generated {date} · for {who}', False, 'report'),
    'report_generated_for_fallback': ContentField('Generated-for fallback', 60, 'operator', False, 'report'),
    'report_scan_reference': ContentField('Meta: scan reference', 60, 'Scan reference', False, 'report'),
    'report_scanned_at': ContentField('Meta: scanned at', 60, 'Scanned at', False, 'report'),
    'report_duration': ContentField('Meta: duration', 60, 'Duration', False, 'report'),
    'report_trigger': ContentField('Meta: trigger', 60, 'Trigger', False, 'report'),
    'report_final_url': ContentField('Meta: final URL', 60, 'Final URL', False, 'report'),
    'report_http_status': ContentField('Meta: HTTP status', 60, 'HTTP status', False, 'report'),
    'report_failed_checks': ContentField('Meta: failed checks', 60, 'Failed checks', False, 'report'),
    'report_engine': ContentField('Meta: engine', 60, 'Engine', False, 'report'),
    'report_severity_distribution': ContentField('Severity section heading', 80, 'Severity distribution', False, 'report'),
    'report_score_composition': ContentField('Composition section heading', 80, 'Score composition', False, 'report'),
    'report_ownership_scope': ContentField('Scope section heading', 80, 'Ownership & scope', False, 'report'),
    'report_verified': ContentField('Scope: verified', 60, 'Verified', False, 'report'),
    'report_method': ContentField('Scope: method', 60, 'Method', False, 'report'),
    'report_checked_at': ContentField('Scope: checked at', 60, 'Checked at', False, 'report'),
    'report_host': ContentField('Scope: host', 60, 'Host', False, 'report'),
    'report_yes': ContentField('Yes value', 20, 'Yes', False, 'report'),
    'report_no': ContentField('No value', 20, 'No', False, 'report'),
    'report_local_suffix': ContentField('Local lab suffix', 40, ' (local lab)', False, 'report'),
    'report_scope_note': ContentField('Scope note', 400, 'The assessment is non-intrusive: it observes publicly reachable HTTP responses, TLS negotiation and a fixed set of well-known file paths. It does not authenticate, submit forms or modify the target.', True, 'report'),
    'report_findings': ContentField('Findings section heading', 80, 'Findings', False, 'report'),
    'report_findings_count': ContentField('Findings count line', 80, '{count} total · ordered by severity', False, 'report'),
    'report_no_findings': ContentField('No-findings text', 160, 'No findings were recorded. Every observed control passed.', False, 'report'),
    'report_methodology': ContentField('Methodology section heading', 80, 'Methodology', False, 'report'),
    'report_finding_heading': ContentField('Finding heading line', 100, 'Finding {number} · {category}', False, 'report'),
    'report_observed_evidence': ContentField('Report observed evidence label', 60, 'Observed evidence', False, 'report'),
    'report_nginx_remediation': ContentField('Nginx remediation label', 60, 'Nginx remediation', False, 'report'),
    'report_apache_remediation': ContentField('Apache remediation label', 60, 'Apache remediation', False, 'report'),
    'report_no_server_change': ContentField('No server change note', 160, 'No server-level change required.', False, 'report'),
    'report_tip': ContentField('Print tip', 200, "Tip: use your browser's print dialog and choose “Save as PDF” for the archival copy.", False, 'report'),
    'report_back_to_target': ContentField('Back to target link', 60, 'Back to target', False, 'report'),
    # Local lab page
    'lab_loading': ContentField('Lab loading label', 60, 'Reading system status', False, 'lab'),
    'lab_eyebrow': ContentField('Lab page eyebrow', 60, 'Local lab', False, 'lab'),
    'lab_heading': ContentField('Lab page heading', 80, 'A safe pair of targets.', False, 'lab'),
    'lab_intro_local': ContentField('Introduction (private scans allowed)', 500, 'The compose stack runs two Nginx vhosts behind self-signed certificates, plus MailHog for regression alerts. Loopback targets skip ownership verification, so the scanner is demonstrable without touching a real domain.', True, 'lab'),
    'lab_intro_public': ContentField('Introduction (public targets only)', 400, 'This hosted deployment blocks private, loopback and link-local targets, so the bundled Docker fixtures cannot be reached from here. Register a public site you control instead, or run the Docker lab locally with private network scans enabled.', True, 'lab'),
    'lab_disabled_notice': ContentField('Lab page disabled notice', 300, 'Private network scans are disabled on this deployment. The bundled Nginx fixtures can only be registered and scanned on a local lab instance with ALLOW_PRIVATE_NETWORK_SCANS=true.', True, 'lab'),
    'lab_error_private': ContentField('Lab page disabled error', 160, 'Private network scans are disabled on this deployment.', False, 'lab'),
    'lab_register_button': ContentField('Register lab targets button', 60, 'Register lab targets', False, 'lab'),
    'lab_add_real_target': ContentField('Add real target button', 60, 'Add a real target', False, 'lab'),
    'lab_fixtures_title': ContentField('Fixtures heading', 60, 'Fixtures', False, 'lab'),
    'lab_fixtures_tag': ContentField('Fixtures tag', 60, 'docker compose', False, 'lab'),
    'lab_fixture_insecure_detail': ContentField('Insecure fixture detail', 240, 'Expect TLS 1.0/1.1, absent headers, an exposed .env/.git and mixed content.', False, 'lab'),
    'lab_fixture_plaintext_detail': ContentField('Plaintext fixture detail', 200, 'Expect no HTTPS redirect, an insecure cookie and missing HSTS.', False, 'lab'),
    'lab_fixture_hardened_detail': ContentField('Hardened fixture detail', 200, 'Expect a strong score: TLS 1.3, strict CSP and a permanent redirect.', False, 'lab'),
    'lab_stack_title': ContentField('Stack section heading', 80, 'Start the stack', False, 'lab'),
    'lab_stack_body': ContentField('Stack section note', 400, 'The Nginx image builds its own self-signed certificate at boot. Ports: 8080 plaintext bad, 8081 TLS bad, 8083 plaintext good, 8082 TLS good, 8025 MailHog UI.', True, 'lab'),
    'lab_cli_title': ContentField('CLI section heading', 80, 'Scan from the CLI', False, 'lab'),
    'lab_cli_body': ContentField('CLI section note', 300, 'Exit code 0 means score above 80 with no critical findings. The insecure fixture intentionally fails, so the CLI returns 1.', True, 'lab'),
    'lab_runtime_title': ContentField('Runtime card heading', 80, 'Runtime configuration', False, 'lab'),
    'lab_runtime_application': ContentField('Runtime: application', 60, 'Application', False, 'lab'),
    'lab_runtime_public_url': ContentField('Runtime: public URL', 60, 'Public URL', False, 'lab'),
    'lab_runtime_scheduler': ContentField('Runtime: scheduler', 60, 'Scheduler', False, 'lab'),
    'lab_runtime_next_run': ContentField('Runtime: next scheduled run', 60, 'Next scheduled run', False, 'lab'),
    'lab_runtime_timeout': ContentField('Runtime: scan timeout', 60, 'Scan timeout', False, 'lab'),
    'lab_runtime_private_scans': ContentField('Runtime: private network scans', 60, 'Private network scans', False, 'lab'),
    'lab_runtime_alerts': ContentField('Runtime: regression alerts', 60, 'Regression alerts', False, 'lab'),
    'lab_runtime_recipients': ContentField('Runtime: alert recipients', 60, 'Alert recipients', False, 'lab'),
    'lab_runtime_mailhog': ContentField('Runtime: MailHog', 60, 'MailHog', False, 'lab'),
    'lab_not_configured': ContentField('Runtime empty fallback', 60, 'Not configured', False, 'lab'),
    'lab_why_title': ContentField('Certificate note eyebrow', 80, 'Why a self-signed certificate?', False, 'lab'),
    'lab_why_body': ContentField('Certificate note', 500, 'Generating trust for localhost would require installing a CA into your operating system. Instead the lab ships a self-signed certificate, and the scanner records it as a finding on purpose — the certificate check is part of the posture model. The hardened fixture cannot score 100 for the same reason; everything else passes.', True, 'lab'),
    'lab_compose_code': ContentField('Start-the-stack snippet', 600, '# from the repository root\ndocker compose up -d --build\ndocker compose ps\ndocker compose logs -f bad-nginx', True, 'lab'),
    'lab_cli_code': ContentField('CLI scan snippet', 600, '# register the three fixtures against your operator account\npython cli.py lab\n\n# or run them from the UI: Local lab -> Register lab targets\npython cli.py scan https://localhost:8081\npython cli.py scan https://localhost:8082', True, 'lab'),
    'lab_code_shell_label': ContentField('Snippet label', 40, 'Shell', False, 'lab'),
    'lab_registered_notice': ContentField('Registered notice', 160, '{count} lab targets registered. Run a scan from the dashboard.', False, 'lab'),
    'lab_open_dashboard': ContentField('Open dashboard link', 60, 'Open the dashboard', False, 'lab'),
    # Common labels
    'status_verified': ContentField('Verified status label', 40, 'Verified', False, 'common'),
    'status_pending': ContentField('Pending status label', 40, 'Pending', False, 'common'),
    'status_local_suffix': ContentField('Local suffix', 40, '(local)', False, 'common'),
    'ui_copy_default': ContentField('Copy button', 40, 'Copy', False, 'common'),
    'ui_copy_copied': ContentField('Copied state', 40, 'Copied', False, 'common'),
    'ui_copy_failed': ContentField('Copy failed state', 40, 'Select manually', False, 'common'),
    'ui_dismiss': ContentField('Dismiss button', 40, 'Close', False, 'common'),
}


def default_content() -> dict[str, str]:
    return {key: field.default for key, field in FIELDS.items()}


def _stored_content(db: Session) -> dict[str, str]:
    """Known, string-valued overrides from the stored JSON row."""

    row = db.get(AppSetting, CONTENT_KEY)
    if row is None or not row.value:
        return {}
    try:
        payload = json.loads(row.value)
    except (TypeError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    return {
        key: value
        for key, value in payload.items()
        if key in FIELDS and isinstance(value, str)
    }


def get_content(db: Session) -> dict[str, str]:
    """Defaults overlaid with the stored overrides."""

    values = default_content()
    values.update(_stored_content(db))
    return values


def clean_values(payload: dict) -> dict[str, str]:
    """Validate and normalise a content update payload.

    Unknown keys and ``None`` values are ignored, values are trimmed, and a value
    longer than its field limit raises ``ValueError`` with a readable message.
    Empty strings are allowed and clear the copy for that key.
    """

    cleaned: dict[str, str] = {}
    for key, raw in payload.items():
        spec = FIELDS.get(key)
        if spec is None or raw is None:
            continue
        value = str(raw).strip()
        if len(value) > spec.limit:
            raise ValueError(f"{spec.label} must be {spec.limit} characters or fewer")
        cleaned[key] = value
    return cleaned


def update_content(db: Session, payload: dict) -> dict[str, str]:
    cleaned = clean_values(payload)
    if not cleaned:
        return get_content(db)
    stored = _stored_content(db)
    stored.update(cleaned)
    serialized = json.dumps(stored, ensure_ascii=False, separators=(',', ':'))
    row = db.get(AppSetting, CONTENT_KEY)
    if row is None:
        db.add(AppSetting(key=CONTENT_KEY, value=serialized))
    else:
        row.value = serialized
    db.commit()
    return get_content(db)
