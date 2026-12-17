"""Printable, monochrome HTML report rendering.

The markup is deliberately self-contained (no external CSS, no scripts) so the
same document can be printed to PDF, saved, or attached to an email.
"""

from __future__ import annotations

import html

PRINT_CSS = """
@page { size: A4; margin: 14mm 13mm; }
* { box-sizing: border-box; }
html, body { background: #FFFFFF; color: #111111; margin: 0; padding: 0; }
body { font-family: Inter, Roboto, "Helvetica Neue", Arial, sans-serif; font-size: 10.5pt; line-height: 1.5; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.sheet { max-width: 190mm; margin: 0 auto; padding: 10mm 0 16mm; }
.brandbar { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #000000; padding-bottom: 10px; }
.brand { display: flex; align-items: center; gap: 10px; font-size: 9pt; font-weight: 800; letter-spacing: 0.26em; text-transform: uppercase; }
.mark { width: 12px; height: 12px; background: #000000; display: inline-block; }
.meta { text-align: right; font-size: 8pt; letter-spacing: 0.12em; text-transform: uppercase; color: #4B5563; }
h1 { font-size: 26pt; font-weight: 300; letter-spacing: -0.02em; margin: 26px 0 2px; line-height: 1.15; }
.subtitle { font-size: 9pt; letter-spacing: 0.18em; text-transform: uppercase; color: #4B5563; margin: 0 0 22px; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid #E5E7EB; border-left: 1px solid #E5E7EB; margin-bottom: 24px; }
.cell { border-right: 1px solid #E5E7EB; border-bottom: 1px solid #E5E7EB; padding: 10px 12px; }
.label { font-size: 7.5pt; letter-spacing: 0.14em; text-transform: uppercase; color: #6B7280; margin-bottom: 4px; }
.value { font-size: 10pt; font-weight: 600; word-break: break-word; }
.scoreblock { display: grid; grid-template-columns: 120px 1fr; border: 1px solid #000000; margin-bottom: 26px; }
.scorebox { border-right: 1px solid #000000; padding: 18px 16px; text-align: center; }
.score { font-size: 44pt; font-weight: 200; line-height: 1; letter-spacing: -0.04em; }
.grade { font-size: 8pt; letter-spacing: 0.2em; text-transform: uppercase; color: #4B5563; margin-top: 6px; }
.scorecopy { padding: 18px 20px; }
.verdict { font-size: 12.5pt; font-weight: 600; margin: 0 0 6px; }
.muted { color: #4B5563; font-size: 9.5pt; margin: 0; }
.sevrow { display: flex; gap: 0; border-top: 1px solid #E5E7EB; border-bottom: 1px solid #E5E7EB; margin-bottom: 26px; }
.sev { flex: 1; padding: 10px 12px; border-right: 1px solid #E5E7EB; }
.sev:last-child { border-right: none; }
.sev b { display: block; font-size: 18pt; font-weight: 300; }
h2 { font-size: 8.5pt; letter-spacing: 0.22em; text-transform: uppercase; color: #111111; border-bottom: 1px solid #000000; padding-bottom: 6px; margin: 30px 0 12px; }
table { width: 100%; border-collapse: collapse; font-size: 9pt; }
th { text-align: left; font-size: 7.5pt; letter-spacing: 0.12em; text-transform: uppercase; color: #4B5563; padding: 7px 6px; border-bottom: 1px solid #000000; }
td { padding: 7px 6px; border-bottom: 1px solid #E5E7EB; vertical-align: top; }
.bar { height: 5px; background: #E5E7EB; width: 100%; }
.bar span { display: block; height: 5px; background: #111111; }
.finding { border: 1px solid #E5E7EB; border-left: 3px solid #000000; padding: 14px 16px; margin-bottom: 12px; break-inside: avoid; }
.finding.high, .finding.critical { border-left-width: 6px; }
.findinghead { display: flex; justify-content: space-between; gap: 12px; align-items: baseline; }
.findingtitle { font-weight: 700; font-size: 10.5pt; }
.sevtag { font-size: 7pt; letter-spacing: 0.16em; text-transform: uppercase; white-space: nowrap; color: #4B5563; }
.finding p { margin: 8px 0 0; font-size: 9.5pt; color: #1F2937; }
.evidence { font-family: "SFMono-Regular", Consolas, "Liberation Mono", monospace; font-size: 8pt; background: #F3F4F6; border: 1px solid #E5E7EB; padding: 7px 9px; margin: 9px 0 0; white-space: pre-wrap; word-break: break-word; }
pre { font-family: "SFMono-Regular", Consolas, "Liberation Mono", monospace; font-size: 7.8pt; line-height: 1.45; background: #F3F4F6; border: 1px solid #E5E7EB; padding: 10px 12px; margin: 8px 0 0; white-space: pre-wrap; word-break: break-word; }
.snippet-label { font-size: 7pt; letter-spacing: 0.16em; text-transform: uppercase; color: #6B7280; margin-top: 10px; }
footer { border-top: 1px solid #E5E7EB; margin-top: 30px; padding-top: 10px; font-size: 8pt; color: #6B7280; display: flex; justify-content: space-between; }
.printbar { max-width: 190mm; margin: 14px auto 0; display: flex; justify-content: flex-end; gap: 8px; }
button { font: inherit; background: #000000; color: #FFFFFF; border: 1px solid #000000; padding: 8px 16px; cursor: pointer; letter-spacing: 0.12em; font-size: 8pt; text-transform: uppercase; }
@media print { .printbar { display: none; } .sheet { padding-top: 0; } .finding, tr { break-inside: avoid; } h2 { break-after: avoid; } }
"""

SEVERITY_CLASS = {
    "critical": "critical",
    "high": "high",
    "medium": "medium",
    "low": "low",
    "info": "info",
}
SEVERITY_LABEL = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
    "info": "Info",
}


def _e(value) -> str:
    return html.escape("" if value is None else str(value))


def render_report_html(payload: dict) -> str:
    site = payload["site"]
    scan = payload["scan"]
    summary = payload["summary"]
    findings = payload.get("findings", [])
    counts = summary.get("severity_counts", {})
    brand = payload.get("branding") or {}
    app_name = brand.get("app_name") or payload.get("app_name") or "WebSentinel"
    report_title = brand.get("report_title") or "Security posture report"
    report_subtitle = (
        brand.get("report_subtitle") or "External security posture assessment"
    )
    report_footer = brand.get("report_footer") or "Non-destructive external assessment"

    section_rows = []
    for section in summary.get("sections", []):
        maximum = max(1, int(section.get("maximum", 1)))
        earned = int(section.get("earned", 0))
        pct = max(0, min(100, round(earned / maximum * 100)))
        section_rows.append(
            "<tr>"
            f"<td>{_e(section.get('category'))}</td>"
            f"<td>{earned} / {maximum}</td>"
            f"<td>{int(section.get('penalty', 0))} pts</td>"
            f"<td style=\"width:38%\"><div class=\"bar\"><span style=\"width:{pct}%\"></span></div></td>"
            "</tr>"
        )

    finding_rows = []
    details = []
    for index, finding in enumerate(findings, start=1):
        severity = finding.get("severity", "info")
        finding_rows.append(
            "<tr>"
            f"<td>{index:02d}</td>"
            f"<td style=\"font-weight:{'700' if severity in {'critical', 'high'} else '400'}\">{_e(finding.get('title'))}</td>"
            f"<td>{_e(finding.get('category'))}</td>"
            f"<td style=\"text-transform:uppercase;letter-spacing:.1em;font-size:7.5pt\">{_e(SEVERITY_LABEL.get(severity, severity))}</td>"
            f"<td style=\"text-align:right\">-{int(finding.get('weight', 0))}</td>"
            "</tr>"
        )
        details.append(
            f"<div class=\"finding {SEVERITY_CLASS.get(severity, '')}\">"
            "<div class=\"findinghead\">"
            f"<span class=\"findingtitle\">{index:02d} &nbsp;{_e(finding.get('title'))}</span>"
            f"<span class=\"sevtag\">{_e(SEVERITY_LABEL.get(severity, severity))} &middot; {_e(finding.get('category'))} &middot; -{int(finding.get('weight', 0))} pts</span>"
            "</div>"
            f"<p>{_e(finding.get('description'))}</p>"
            + (
                f"<div class=\"evidence\">{_e(finding.get('evidence'))}</div>"
                if finding.get("evidence")
                else ""
            )
            + (
                "<div class=\"snippet-label\">Nginx</div>"
                f"<pre>{_e(finding.get('fix_nginx'))}</pre>"
                if finding.get("fix_nginx")
                else ""
            )
            + (
                "<div class=\"snippet-label\">Apache</div>"
                f"<pre>{_e(finding.get('fix_apache'))}</pre>"
                if finding.get("fix_apache")
                else ""
            )
            + "</div>"
        )

    methodology_rows = "".join(
        f"<tr><td style=\"width:28%;font-weight:600\">{_e(item.get('family'))}</td>"
        f"<td>{_e(item.get('detail'))}</td></tr>"
        for item in payload.get("methodology", [])
    )

    verification = payload.get("verification", {})
    scope_note = (
        "Local lab target (ownership verification bypassed by design)."
        if site.get("is_local")
        else "Ownership was proven before any scan was executed."
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(payload.get('report_id'))} &middot; {_e(site.get('hostname'))} &middot; {_e(app_name)}</title>
<style>{PRINT_CSS}</style>
</head>
<body>
<div class="printbar">
  <button onclick="window.print()">Print / Save as PDF</button>
</div>
<div class="sheet">
  <div class="brandbar">
    <div class="brand"><span class="mark"></span> {_e(app_name)}</div>
    <div class="meta">
      {_e(report_title)}<br>
      {_e(payload.get('report_id'))}
    </div>
  </div>

  <h1>{_e(site.get('hostname'))}</h1>
  <p class="subtitle">{_e(report_subtitle)} &middot; {_e(payload.get('generated_at', '')[:10])}</p>

  <div class="grid">
    <div class="cell"><div class="label">Target</div><div class="value">{_e(site.get('url'))}</div></div>
    <div class="cell"><div class="label">Scan</div><div class="value">#{_e(scan.get('id'))} &middot; {_e(scan.get('trigger'))}</div></div>
    <div class="cell"><div class="label">Scanned at</div><div class="value">{_e(summary.get('scanned_at'))}</div></div>
    <div class="cell"><div class="label">Generated for</div><div class="value">{_e(payload.get('generated_for'))}</div></div>
  </div>

  <div class="scoreblock">
    <div class="scorebox">
      <div class="score">{_e(summary.get('score'))}</div>
      <div class="grade">Grade {_e(summary.get('grade'))} / 100</div>
    </div>
    <div class="scorecopy">
      <p class="verdict">{_e(summary.get('verdict'))}</p>
      <p class="muted">
        {_e(summary.get('failed_checks'))} failed checks across six observation families.
        Weighted penalty: {100 - int(summary.get('score', 0))} points.
        Duration {_e(summary.get('duration_ms'))} ms.
      </p>
      <p class="muted" style="margin-top:6px">{_e(scope_note)}</p>
    </div>
  </div>

  <div class="sevrow">
    <div class="sev"><div class="label">Critical</div><b>{int(counts.get('critical', 0))}</b></div>
    <div class="sev"><div class="label">High</div><b>{int(counts.get('high', 0))}</b></div>
    <div class="sev"><div class="label">Medium</div><b>{int(counts.get('medium', 0))}</b></div>
    <div class="sev"><div class="label">Low</div><b>{int(counts.get('low', 0))}</b></div>
    <div class="sev"><div class="label">Info</div><b>{int(counts.get('info', 0))}</b></div>
  </div>

  <h2>Score composition</h2>
  <table>
    <thead><tr><th>Family</th><th>Earned</th><th>Penalty</th><th>Coverage</th></tr></thead>
    <tbody>{''.join(section_rows)}</tbody>
  </table>

  <h2>Findings overview</h2>
  <table>
    <thead><tr><th>#</th><th>Check</th><th>Family</th><th>Severity</th><th style="text-align:right">Cost</th></tr></thead>
    <tbody>{''.join(finding_rows) or '<tr><td colspan="5">No findings. All implemented checks passed.</td></tr>'}</tbody>
  </table>

  <h2>Findings &amp; remediation</h2>
  {''.join(details) or '<p class="muted">No remediation required for this scan.</p>'}

  <h2>Methodology</h2>
  <table><tbody>{methodology_rows}</tbody></table>

  <h2>Scope &amp; verification</h2>
  <table>
    <tbody>
      <tr><td style="width:28%;font-weight:600">Verification</td><td>{_e(verification.get('note'))}</td></tr>
      <tr><td style="font-weight:600">Method</td><td>{_e(verification.get('method') or 'n/a')}</td></tr>
      <tr><td style="font-weight:600">Verified at</td><td>{_e(verification.get('checked_at') or 'n/a')}</td></tr>
      <tr><td style="font-weight:600">Observed URL</td><td>{_e(summary.get('final_url') or site.get('url'))}</td></tr>
      <tr><td style="font-weight:600">HTTP status</td><td>{_e(summary.get('status_code'))}</td></tr>
    </tbody>
  </table>

  <footer>
    <span>{_e(app_name)} {_e(payload.get('app_version'))} &middot; {_e(payload.get('report_id'))}</span>
    <span>{_e(report_footer)} &middot; {_e(payload.get('generated_at'))}</span>
  </footer>
</div>
</body>
</html>"""
