import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { SEVERITY_LABEL, formatDate, sortBySeverity } from "../lib/format";
import { Alert, Button, CodeBlock, EmptyState, Spinner } from "../components/ui";

function MetaPair({ label, value, mono = false }) {
  return (
    <div className="report-block">
      <dt className="text-[8px] font-semibold uppercase tracking-[0.18em] text-gray-500">{label}</dt>
      <dd className={`mt-1 break-words text-[10px] leading-relaxed ${mono ? "font-mono" : ""} text-black`}>
        {value || "—"}
      </dd>
    </div>
  );
}

function PrintFinding({ finding, index }) {
  const { t } = useAuth();
  return (
    <article className="report-block border-t border-black pt-4">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="text-[8px] font-semibold uppercase tracking-[0.18em] text-gray-500">
            {t("report_finding_heading", {
              number: String(index + 1).padStart(2, "0"),
              category: finding.category,
            })}
          </div>
          <h3
            className={`mt-1 text-[12px] leading-snug ${
              finding.severity === "critical" ? "font-bold" : finding.severity === "high" ? "font-semibold" : "font-medium"
            }`}
          >
            {finding.title}
          </h3>
        </div>
        <div className="shrink-0 text-right">
          <div className="text-[8px] font-semibold uppercase tracking-[0.16em]">
            {SEVERITY_LABEL[finding.severity] || finding.severity}
          </div>
          <div className="mt-0.5 font-mono text-[9px] text-gray-500">−{finding.weight} pts</div>
        </div>
      </div>

      <p className="mt-2 max-w-3xl text-[10px] leading-relaxed text-gray-700">{finding.description}</p>

      {finding.evidence ? (
        <div className="mt-2.5">
          <div className="text-[7.5px] font-semibold uppercase tracking-[0.18em] text-gray-500">
            {t("report_observed_evidence")}
          </div>
          <p className="mt-1 break-words border border-gray-300 bg-gray-50 px-2.5 py-1.5 font-mono text-[9px] leading-relaxed text-gray-800">
            {finding.evidence}
          </p>
        </div>
      ) : null}

      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        {[
          [t("report_nginx_remediation"), finding.fix_nginx],
          [t("report_apache_remediation"), finding.fix_apache],
        ].map(([label, code]) => (
          <div key={label} className="min-w-0">
            <div className="text-[7.5px] font-semibold uppercase tracking-[0.18em] text-gray-500">{label}</div>
            {code ? (
              <pre className="mt-1 max-h-64 overflow-hidden whitespace-pre-wrap break-words border border-gray-300 bg-white px-2.5 py-2 font-mono text-[8px] leading-relaxed text-gray-800 print:max-h-none">
                {code}
              </pre>
            ) : (
              <p className="mt-1 text-[9px] text-gray-500">{t("report_no_server_change")}</p>
            )}
          </div>
        ))}
      </div>
      <div className="mt-2 font-mono text-[8px] text-gray-400">{finding.check_id}</div>
    </article>
  );
}

export default function Report() {
  const { scanId } = useParams();
  const { t, branding: liveBranding } = useAuth();
  const navigate = useNavigate();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    api
      .reportForScan(scanId)
      .then((payload) => {
        if (!cancelled) setReport(payload);
      })
      .catch((err) => {
        if (!cancelled) setError(err?.message || "");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [scanId]);

  const findings = useMemo(() => sortBySeverity(report?.findings || []), [report]);

  function downloadJson() {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${report.report_id || "websentinel-report"}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  }

  if (loading) {
    return (
      <div className="mx-auto flex max-w-4xl items-center gap-3 px-5 py-24 text-[11px] uppercase tracking-[0.16em] text-gray-500 sm:px-8">
        <Spinner /> {t("report_loading")}
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 sm:px-8">
        <EmptyState
          eyebrow={t("report_unavailable_eyebrow")}
          title={t("report_unavailable_title")}
          action={
            <>
              <Button onClick={() => navigate(-1)}>{t("report_go_back")}</Button>
              <Button variant="ghost" onClick={() => navigate("/")}>
                {t("report_dashboard")}
              </Button>
            </>
          }
        >
          {error || t("report_unavailable_body")}
        </EmptyState>
      </div>
    );
  }

  const {
    site,
    scan,
    summary,
    methodology,
    verification,
    generated_at: generatedAt,
    branding: brand = {},
  } = report;
  const reportTitle = brand.report_title || liveBranding.report_title || "";
  const reportSubtitle = brand.report_subtitle || liveBranding.report_subtitle || "";
  const reportFooter = brand.report_footer || liveBranding.report_footer || "";
  const reportAppName = brand.app_name || liveBranding.app_name || report.app_name;
  let reportHost = site.hostname;
  try {
    reportHost = new URL(site.display_url || site.url).host;
  } catch {
    /* keep the stored hostname */
  }

  return (
    <div className="mx-auto max-w-5xl px-4 pb-20 pt-8 sm:px-8">
      <div className="print-hidden mb-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={() => navigate(`/sites/${site.id}`)}>
            {t("report_back_target")}
          </Button>
          <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-gray-400">
            {report.report_id}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={downloadJson}>
            {t("report_download_json")}
          </Button>
          <Button size="sm" onClick={() => window.print()}>
            {t("report_print_pdf")}
          </Button>
        </div>
      </div>

      {scan.status === "failed" ? (
        <div className="print-hidden mb-6">
          <Alert>{t("report_failed_notice", { error: scan.error || "unknown error" })}</Alert>
        </div>
      ) : null}

      <article className="report-sheet border border-gray-300 bg-white px-8 py-10 sm:px-14 sm:py-14">
        {/* Masthead */}
        <header className="border-b-2 border-black pb-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="h-6 w-6 bg-black" aria-hidden="true" />
              <span className="text-[10px] font-extrabold uppercase tracking-[0.3em]">
                {reportAppName}
              </span>
            </div>
            <div className="text-right text-[8px] uppercase tracking-[0.16em] text-gray-500">
              <div>{reportTitle}</div>
              <div className="mt-1 font-mono text-[9px] text-black">{report.report_id}</div>
            </div>
          </div>

          <div className="mt-8 flex flex-col gap-6 sm:flex-row sm:items-end sm:justify-between">
            <div className="min-w-0">
              <div className="text-[8px] font-semibold uppercase tracking-[0.22em] text-gray-500">
                {reportSubtitle}
              </div>
              <h1 className="display mt-2 break-all text-3xl sm:text-4xl">{reportHost}</h1>
              <p className="mt-1 break-all font-mono text-[10px] text-gray-600">{site.display_url || site.url}</p>
              <p className="mt-3 text-[9px] uppercase tracking-[0.14em] text-gray-500">
                {t("report_generated", {
                  date: formatDate(generatedAt),
                  who: report.generated_for || t("report_generated_for_fallback"),
                })}
              </p>
            </div>
            <div className="flex items-end gap-4 border border-black px-5 py-4">
              <div>
                <div className="text-[8px] font-semibold uppercase tracking-[0.18em] text-gray-500">
                  {t("report_score")}
                </div>
                <div className="display tabular-nums text-5xl leading-none">{summary.score}</div>
              </div>
              <div className="border-l border-gray-300 pl-4 text-[8px] uppercase tracking-[0.16em] text-gray-600">
                <div>{t("report_of_100")}</div>
                <div className="mt-1 text-[11px] font-bold text-black">
                  {t("report_grade", { grade: summary.grade })}
                </div>
              </div>
            </div>
          </div>
          <p className="mt-5 max-w-2xl text-[10px] leading-relaxed text-gray-700">{summary.verdict}</p>
        </header>

        {/* Summary grid */}
        <section className="mt-6 grid grid-cols-2 gap-x-8 gap-y-4 border-b border-gray-300 pb-6 sm:grid-cols-4">
          <MetaPair
            label={t("report_scan_reference")}
            value={`#${String(scan.id).padStart(5, "0")}`}
            mono
          />
          <MetaPair label={t("report_scanned_at")} value={formatDate(scan.created_at)} />
          <MetaPair label={t("report_duration")} value={`${scan.duration_ms} ms`} />
          <MetaPair label={t("report_trigger")} value={scan.trigger} />
          <MetaPair label={t("report_final_url")} value={summary.final_url} mono />
          <MetaPair
            label={t("report_http_status")}
            value={summary.status_code ? String(summary.status_code) : ""}
            mono
          />
          <MetaPair label={t("report_failed_checks")} value={String(summary.failed_checks)} />
          <MetaPair label={t("report_engine")} value={summary.engine} />
        </section>

        {/* Severity + composition */}
        <section className="mt-6 grid gap-8 border-b border-gray-300 pb-6 sm:grid-cols-2">
          <div>
            <h2 className="text-[8px] font-semibold uppercase tracking-[0.22em] text-gray-500">
              {t("report_severity_distribution")}
            </h2>
            <table className="mt-3 w-full border-collapse text-left">
              <tbody>
                {["critical", "high", "medium", "low", "info"].map((level) => (
                  <tr key={level} className="border-b border-gray-200 last:border-b-0">
                    <th className="py-1.5 text-[9px] font-medium uppercase tracking-[0.14em] text-gray-600">
                      {SEVERITY_LABEL[level]}
                    </th>
                    <td className="py-1.5 text-right tabular-nums text-[11px] font-medium">
                      {summary.severity_counts?.[level] ?? 0}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div>
            <h2 className="text-[8px] font-semibold uppercase tracking-[0.22em] text-gray-500">
              {t("report_score_composition")}
            </h2>
            <ul className="mt-3 space-y-2">
              {(summary.sections || []).map((section) => {
                const ratio = section.maximum ? Math.min(1, section.earned / section.maximum) : 0;
                return (
                  <li key={section.category}>
                    <div className="flex items-baseline justify-between text-[8px] uppercase tracking-[0.12em]">
                      <span className="text-gray-600">{section.category}</span>
                      <span className="tabular-nums text-gray-500">
                        {section.earned}/{section.maximum}
                      </span>
                    </div>
                    <div className="mt-1 h-1 w-full bg-gray-200">
                      <div className="h-full bg-black" style={{ width: `${Math.round(ratio * 100)}%` }} />
                    </div>
                  </li>
                );
              })}
            </ul>
          </div>
        </section>

        {/* Verification */}
        <section className="mt-6 border-b border-gray-300 pb-6">
          <h2 className="text-[8px] font-semibold uppercase tracking-[0.22em] text-gray-500">
            {t("report_ownership_scope")}
          </h2>
          <div className="mt-3 grid grid-cols-2 gap-x-8 gap-y-4 sm:grid-cols-4">
            <MetaPair
              label={t("report_verified")}
              value={verification.verified ? t("report_yes") : t("report_no")}
            />
            <MetaPair label={t("report_method")} value={verification.method || "—"} />
            <MetaPair
              label={t("report_checked_at")}
              value={verification.checked_at ? formatDate(verification.checked_at) : "—"}
            />
            <MetaPair
              label={t("report_host")}
              value={`${reportHost}${site.is_local ? t("report_local_suffix") : ""}`}
              mono
            />
          </div>
          <p className="mt-3 text-[9px] leading-relaxed text-gray-600">{verification.note}</p>
          <p className="mt-2 whitespace-pre-line text-[9px] leading-relaxed text-gray-600">
            {t("report_scope_note")}
          </p>
        </section>

        {/* Findings */}
        <section className="mt-6">
          <div className="flex items-baseline justify-between">
            <h2 className="text-[8px] font-semibold uppercase tracking-[0.22em] text-gray-500">
              {t("report_findings")}
            </h2>
            <span className="text-[8px] uppercase tracking-[0.16em] text-gray-400">
              {t("report_findings_count", { count: findings.length })}
            </span>
          </div>

          {findings.length ? (
            <div className="mt-4 space-y-5">
              {findings.map((finding, index) => (
                <PrintFinding key={finding.id} finding={finding} index={index} />
              ))}
            </div>
          ) : (
            <p className="mt-4 border-t border-black pt-4 text-[10px] text-gray-700">
              {t("report_no_findings")}
            </p>
          )}
        </section>

        {/* Methodology */}
        <section className="report-page-break mt-8 border-t-2 border-black pt-5">
          <h2 className="text-[8px] font-semibold uppercase tracking-[0.22em] text-gray-500">
            {t("report_methodology")}
          </h2>
          <dl className="mt-3 divide-y divide-gray-200">
            {methodology.map((item) => (
              <div key={item.family} className="grid gap-1 py-2 sm:grid-cols-[140px_1fr] sm:gap-4">
                <dt className="text-[9px] font-semibold uppercase tracking-[0.14em] text-black">
                  {item.family}
                </dt>
                <dd className="text-[9px] leading-relaxed text-gray-600">{item.detail}</dd>
              </div>
            ))}
          </dl>
        </section>

        <footer className="mt-8 flex flex-wrap items-end justify-between gap-3 border-t border-gray-300 pt-4 text-[8px] uppercase tracking-[0.16em] text-gray-400">
          <span>
            {reportAppName} v{report.app_version} · {report.report_id}
          </span>
          <span>{reportFooter} · {formatDate(generatedAt)}</span>
        </footer>
      </article>

      <div className="print-hidden mt-6 flex flex-wrap items-center justify-between gap-3 text-[10px] text-gray-500">
        <span>{t("report_tip")}</span>
        <Link to={`/sites/${site.id}`} className="font-medium text-black underline underline-offset-4">
          {t("report_back_to_target")}
        </Link>
      </div>
    </div>
  );
}
