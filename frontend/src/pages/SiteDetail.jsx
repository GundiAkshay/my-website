import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import {
  SEVERITY_LABEL,
  displayHostname,
  formatDate,
  formatDay,
  scoreDelta,
  scoreWord,
  sortBySeverity,
  timeAgo,
} from "../lib/format";
import { Alert, Button, CodeBlock, EmptyState, Spinner } from "../components/ui";
import StatusDot from "../components/StatusDot";
import FindingItem from "../components/FindingItem";
import VerificationPanel from "../components/VerificationPanel";

const SEVERITIES = ["critical", "high", "medium", "low", "info"];

const KEY_HEADERS = [
  ["content-security-policy", "Content-Security-Policy"],
  ["strict-transport-security", "Strict-Transport-Security"],
  ["x-frame-options", "X-Frame-Options"],
  ["x-content-type-options", "X-Content-Type-Options"],
  ["referrer-policy", "Referrer-Policy"],
  ["permissions-policy", "Permissions-Policy"],
  ["server", "Server"],
  ["x-powered-by", "X-Powered-By"],
];

function countSeverities(findings) {
  const counts = Object.fromEntries(SEVERITIES.map((level) => [level, 0]));
  for (const finding of findings || []) {
    counts[finding.severity] = (counts[finding.severity] || 0) + 1;
  }
  return counts;
}

function ScoreHero({ scan, previous }) {
  const { t } = useAuth();
  if (!scan) {
    return (
      <div className="border border-dashed border-gray-300 px-6 py-10">
        <div className="eyebrow">{t("site_detail_latest_posture")}</div>
        <div className="display mt-3 text-5xl text-gray-300">—</div>
        <p className="mt-3 whitespace-pre-line text-[12px] leading-relaxed text-gray-500">
          {t("site_detail_score_empty")}
        </p>
      </div>
    );
  }

  const delta = previous ? scoreDelta(scan.score, previous.score) : null;

  return (
    <div className="flex h-full flex-col justify-between border border-gray-200 bg-white px-6 py-6">
      <div>
        <div className="flex items-start justify-between">
          <div className="eyebrow">{t("site_detail_latest_posture")}</div>
          <span className="tag">{scan.status}</span>
        </div>
        <div className="mt-3 flex items-end gap-4">
          <span className="display tabular-nums text-7xl leading-none">{scan.score}</span>
          <span className="pb-2 text-[10px] uppercase tracking-[0.18em] text-gray-500">
            / 100
            <span className="mt-1 block text-black">
              {t("site_detail_grade_line", { grade: scan.grade, word: scoreWord(scan.score) })}
            </span>
          </span>
        </div>
      </div>

      <div className="mt-6 flex items-end justify-between gap-4 border-t border-gray-200 pt-3 text-[10px] uppercase tracking-[0.14em] text-gray-500">
        <span>{t("site_detail_scanned", { when: timeAgo(scan.created_at) })}</span>
        {delta !== null && delta !== 0 ? (
          <span className={`font-semibold ${delta > 0 ? "text-black" : "text-gray-700"}`}>
            {t("site_detail_vs_previous", {
              delta: `${delta > 0 ? "+" : ""}${delta}`,
            })}
          </span>
        ) : (
          <span className="text-gray-400">{scan.duration_ms ? `${scan.duration_ms} ms` : ""}</span>
        )}
      </div>
    </div>
  );
}

function SeverityGrid({ findings }) {
  const { t } = useAuth();
  const counts = countSeverities(findings);
  return (
    <div className="border border-gray-200 bg-white px-6 py-6">
      <div className="eyebrow">{t("site_detail_open_findings")}</div>
      <dl className="mt-4 divide-y divide-gray-100">
        {SEVERITIES.map((level) => (
          <div key={level} className="flex items-baseline justify-between py-2 first:pt-0">
            <dt
              className={`text-[10px] uppercase tracking-[0.16em] ${
                level === "critical" ? "font-bold text-black" : level === "info" ? "text-gray-400" : "text-gray-600"
              }`}
            >
              {SEVERITY_LABEL[level]}
            </dt>
            <dd
              className={`tabular-nums text-sm ${
                counts[level] ? (level === "critical" ? "font-bold" : "font-medium") : "text-gray-300"
              }`}
            >
              {counts[level]}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function CategoryBars({ sections }) {
  const { t } = useAuth();
  if (!sections?.length) return null;
  return (
    <div className="border border-gray-200 bg-white px-6 py-6">
      <div className="flex items-baseline justify-between">
        <div className="eyebrow">{t("site_detail_composition")}</div>
        <span className="text-[9px] uppercase tracking-[0.14em] text-gray-400">
          {t("site_detail_composition_unit")}
        </span>
      </div>
      <ul className="mt-4 space-y-3">
        {sections.map((section) => {
          const ratio = section.maximum ? Math.min(1, section.earned / section.maximum) : 0;
          return (
            <li key={section.category}>
              <div className="flex items-baseline justify-between gap-3 text-[10px]">
                <span className="uppercase tracking-[0.12em] text-gray-600">{section.category}</span>
                <span className="tabular-nums text-gray-500">
                  {section.earned}/{section.maximum}
                </span>
              </div>
              <div className="mt-1 h-1.5 w-full bg-gray-100" role="presentation">
                <div className="h-full bg-accent" style={{ width: `${Math.round(ratio * 100)}%` }} />
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function Trend({ scans }) {
  const { t } = useAuth();
  const data = useMemo(
    () =>
      [...scans]
        .filter((scan) => scan.status === "completed" && scan.score !== null)
        .reverse()
        .map((scan) => ({
          day: formatDay(scan.created_at),
          score: scan.score,
          id: scan.id,
        })),
    [scans]
  );

  if (data.length < 2) {
    return (
      <p className="border border-dashed border-gray-300 px-5 py-10 text-center text-[12px] text-gray-500">
        {t("site_detail_trend_empty")}
      </p>
    );
  }

  return (
    <div className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, left: -20, bottom: 0 }}>
          <CartesianGrid stroke="rgb(var(--ws-gray-200-rgb))" vertical={false} />
          <XAxis
            dataKey="day"
            tick={{ fill: "rgb(var(--ws-gray-500-rgb))", fontSize: 9 }}
            tickLine={false}
            axisLine={{ stroke: "rgb(var(--ws-gray-300-rgb))" }}
          />
          <YAxis
            domain={[0, 100]}
            ticks={[0, 25, 50, 75, 100]}
            tick={{ fill: "rgb(var(--ws-gray-400-rgb))", fontSize: 9 }}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            contentStyle={{
              border: "1px solid rgb(var(--ws-ink-rgb))",
              borderRadius: 0,
              fontSize: 11,
              background: "rgb(var(--ws-surface-rgb))",
              padding: "6px 10px",
            }}
            labelStyle={{ color: "rgb(var(--ws-gray-500-rgb))", fontSize: 10 }}
            formatter={(value) => [`${t("site_detail_history_score")} ${value}`, ""]}
          />
          <Line
            type="monotone"
            dataKey="score"
            stroke="rgb(var(--ws-accent-rgb))"
            strokeWidth={1.5}
            dot={{ r: 2.5, fill: "rgb(var(--ws-accent-rgb))", strokeWidth: 0 }}
            activeDot={{ r: 4, fill: "rgb(var(--ws-accent-rgb))" }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

function ValueRow({ label, value, mono = true }) {
  const { t } = useAuth();
  return (
    <div className="flex flex-col gap-1 border-b border-gray-100 py-2.5 last:border-b-0 sm:flex-row sm:items-baseline sm:gap-4">
      <span className="w-40 shrink-0 text-[9px] font-semibold uppercase tracking-[0.16em] text-gray-500">
        {label}
      </span>
      <span className={`min-w-0 break-all text-[11px] ${mono ? "font-mono" : ""} text-gray-800`}>
        {value || <span className="text-gray-400">{t("site_detail_value_not_set")}</span>}
      </span>
    </div>
  );
}

function Transport({ scan }) {
  const { t } = useAuth();
  const raw = scan?.raw_data || {};
  const headers = raw.headers || {};
  const http = raw.http || {};
  const tls = raw.tls || {};
  const cert = tls.certificate;
  const redirect = raw.redirect || {};
  const cookies = raw.cookies || [];
  const files = raw.exposed_files || [];
  const mixed = raw.mixed_content || {};

  return (
    <div className="space-y-6">
      <section className="border border-gray-200 bg-white">
        <div className="border-b border-gray-200 bg-gray-50 px-5 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("transport_http")}
        </div>
        <div className="px-5 py-3">
          <ValueRow label={t("transport_final_url")} value={http.final_url} />
          <ValueRow
            label={t("transport_status")}
            value={http.status_code ? String(http.status_code) : ""}
          />
          <ValueRow label={t("transport_content_type")} value={http.content_type} />
          <ValueRow label={t("transport_server")} value={http.server} />
          <ValueRow
            label={t("transport_response_time")}
            value={http.response_time_ms !== undefined ? `${http.response_time_ms} ms` : ""}
          />
        </div>
      </section>

      <section className="border border-gray-200 bg-white">
        <div className="border-b border-gray-200 bg-gray-50 px-5 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("transport_headers")}
        </div>
        <div className="px-5 py-3">
          {KEY_HEADERS.map(([key, label]) => (
            <ValueRow key={key} label={label} value={headers[key]} />
          ))}
        </div>
      </section>

      <section className="border border-gray-200 bg-white">
        <div className="flex items-center justify-between border-b border-gray-200 bg-gray-50 px-5 py-2">
          <span className="text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
            {t("transport_tls")}
          </span>
          <span className="text-[9px] uppercase tracking-[0.14em] text-gray-400">
            {tls.engine
              ? t("transport_tls_engine", { engine: tls.engine })
              : t("transport_tls_not_evaluated")}
          </span>
        </div>
        <div className="px-5 py-4">
          <div className="flex flex-wrap gap-2">
            {["TLSv1.0", "TLSv1.1", "TLSv1.2", "TLSv1.3"].map((protocol) => {
              const enabled = Boolean(tls.protocols?.[protocol]);
              return (
                <span
                  key={protocol}
                  className={`inline-flex items-center gap-2 border px-2.5 py-1 text-[10px] ${
                    enabled ? "border-black font-semibold text-black" : "border-gray-200 text-gray-400"
                  }`}
                >
                  <span
                    className={`inline-block h-1.5 w-1.5 rounded-full ${
                      enabled ? "bg-accent" : "border border-gray-400 bg-white"
                    }`}
                    aria-hidden="true"
                  />
                  {protocol}
                </span>
              );
            })}
          </div>

          {tls.weak_ciphers?.length ? (
            <div className="mt-4">
              <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-gray-500">
                {t("transport_weak_ciphers")}
              </div>
              <p className="mt-1 break-words font-mono text-[11px] text-gray-800">
                {tls.weak_ciphers.join(", ")}
              </p>
            </div>
          ) : null}

          {cert ? (
            <div className="mt-4 border-t border-gray-100 pt-2">
              <ValueRow label={t("transport_cert_subject")} value={cert.subject} />
              <ValueRow label={t("transport_cert_issuer")} value={cert.issuer} />
              <ValueRow
                label={t("transport_cert_valid_from")}
                value={cert.not_before ? formatDate(cert.not_before) : ""}
              />
              <ValueRow
                label={t("transport_cert_valid_until")}
                value={cert.not_after ? formatDate(cert.not_after) : ""}
              />
              <ValueRow
                label={t("transport_cert_days_remaining")}
                value={cert.days_remaining !== null && cert.days_remaining !== undefined ? String(cert.days_remaining) : ""}
              />
              <ValueRow
                label={t("transport_cert_trusted")}
                value={
                  tls.trusted === undefined
                    ? ""
                    : tls.trusted
                      ? t("report_yes")
                      : t("report_no")
                }
              />
              <ValueRow label={t("transport_cert_sans")} value={(cert.san || []).join(", ")} />
            </div>
          ) : (
            <p className="mt-4 text-[11px] text-gray-500">
              {tls.error || t("transport_no_certificate")}
            </p>
          )}
        </div>
      </section>

      <section className="border border-gray-200 bg-white">
        <div className="border-b border-gray-200 bg-gray-50 px-5 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("transport_cookies")}
        </div>
        {cookies.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] border-collapse text-left text-[11px]">
              <thead>
                <tr className="border-b border-gray-200 text-[9px] uppercase tracking-[0.14em] text-gray-500">
                  <th className="px-5 py-2 font-semibold">{t("transport_cookie_name")}</th>
                  <th className="px-3 py-2 font-semibold">{t("transport_cookie_secure")}</th>
                  <th className="px-3 py-2 font-semibold">{t("transport_cookie_httponly")}</th>
                  <th className="px-3 py-2 font-semibold">{t("transport_cookie_samesite")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {cookies.map((cookie, index) => (
                  <tr key={`${cookie.name}-${index}`}>
                    <td className="max-w-[240px] truncate px-5 py-2 font-mono">{cookie.name}</td>
                    <td className={`px-3 py-2 ${cookie.secure ? "" : "font-semibold"}`}>
                      {cookie.secure ? t("report_yes").toLowerCase() : t("report_no").toLowerCase()}
                    </td>
                    <td className={`px-3 py-2 ${cookie.httponly ? "" : "font-semibold"}`}>
                      {cookie.httponly ? t("report_yes").toLowerCase() : t("report_no").toLowerCase()}
                    </td>
                    <td className="px-3 py-2 font-mono">{cookie.samesite || "unset"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="px-5 py-4 text-[11px] text-gray-500">{t("transport_no_cookies")}</p>
        )}
      </section>

      <section className="border border-gray-200 bg-white">
        <div className="border-b border-gray-200 bg-gray-50 px-5 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("transport_redirect")}
        </div>
        <div className="px-5 py-4">
          <div className="flex items-center gap-2 text-[11px]">
            <span
              className={`inline-block h-1.5 w-1.5 rounded-full ${
                redirect.ok ? "bg-accent" : "border border-black"
              }`}
              aria-hidden="true"
            />
            <span className="font-medium">
              {redirect.ok === undefined
                ? t("transport_redirect_not_evaluated")
                : redirect.ok
                  ? t("transport_redirect_ok")
                  : t("transport_redirect_missing")}
            </span>
          </div>
          {redirect.note ? <p className="mt-2 text-[11px] text-gray-500">{redirect.note}</p> : null}
          {redirect.tested?.length ? (
            <ul className="mt-3 divide-y divide-gray-100 border-t border-gray-100">
              {redirect.tested.map((item) => (
                <li key={item.url} className="py-2 font-mono text-[10px] leading-relaxed text-gray-700">
                  <span className="text-gray-400">{item.url}</span> → {item.status}
                  {item.location ? <span className="break-all"> {item.location}</span> : null}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      </section>

      <section className="border border-gray-200 bg-white">
        <div className="border-b border-gray-200 bg-gray-50 px-5 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("transport_exposed_files")}
        </div>
        <div className="px-5 py-3">
          {files.length ? (
            files.map((file) => (
              <ValueRow
                key={file.path}
                label={file.path}
                value={
                  file.exposed
                    ? t("transport_exposed_yes", { status: file.status })
                    : file.status
                      ? t("transport_exposed_no", { status: file.status })
                      : t("transport_exposed_none")
                }
              />
            ))
          ) : (
            <p className="py-2 text-[11px] text-gray-500">{t("transport_no_files")}</p>
          )}
        </div>
      </section>

      <section className="border border-gray-200 bg-white">
        <div className="border-b border-gray-200 bg-gray-50 px-5 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("transport_mixed_content")}
        </div>
        <div className="px-5 py-4">
          {mixed.evaluated ? (
            mixed.count ? (
              <ul className="space-y-1 font-mono text-[11px] text-gray-800">
                {mixed.urls.map((url) => (
                  <li key={url} className="break-all">
                    {url}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-[11px] text-gray-500">{t("transport_mixed_empty")}</p>
            )
          ) : (
            <p className="text-[11px] text-gray-500">{t("transport_mixed_not_evaluated")}</p>
          )}
        </div>
      </section>

      <details className="border border-gray-200 bg-white">
        <summary className="cursor-pointer px-5 py-3 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("transport_raw")}
        </summary>
        <div className="p-4">
          <CodeBlock code={JSON.stringify(raw, null, 2)} />
        </div>
      </details>
    </div>
  );
}

export default function SiteDetail() {
  const { siteId } = useParams();
  const { t } = useAuth();
  const navigate = useNavigate();
  const [site, setSite] = useState(null);
  const [instructions, setInstructions] = useState(null);
  const [scans, setScans] = useState([]);
  const [activeScan, setActiveScan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [tab, setTab] = useState("findings");

  const load = useCallback(async () => {
    setError("");
    try {
      const [sitePayload, scanPayload] = await Promise.all([
        api.getSite(siteId),
        api.listScans(siteId, 60),
      ]);
      setSite(sitePayload.site);
      setInstructions(sitePayload.verification);
      const list = Array.isArray(scanPayload) ? scanPayload : [];
      setScans(list);
      if (list.length) {
        const full = await api.getScan(list[0].id);
        setActiveScan(full);
      } else {
        setActiveScan(null);
      }
    } catch (err) {
      setError(err?.message || "Could not load this target.");
    } finally {
      setLoading(false);
    }
  }, [siteId]);

  useEffect(() => {
    setLoading(true);
    load();
  }, [load]);

  async function runScan() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const scan = await api.scanSite(siteId);
      setActiveScan(scan);
      setScans((current) => [scan, ...current.filter((item) => item.id !== scan.id)]);
      if (scan.status === "failed") {
        setError(scan.error || "The scan failed.");
      } else {
        setNotice(
          `Scan complete in ${scan.duration_ms} ms — score ${scan.score} (${scan.grade}), ${scan.findings?.length || 0} finding${scan.findings?.length === 1 ? "" : "s"}.`
        );
      }
      const refreshed = await api.getSite(siteId);
      setSite(refreshed.site);
      setInstructions(refreshed.verification);
    } catch (err) {
      setError(err?.message || "The scan could not be started.");
    } finally {
      setBusy(false);
    }
  }

  async function removeSite() {
    const hostname = site ? displayHostname(site) : "this target";
    if (!window.confirm(t("site_detail_delete_confirm", { hostname }))) return;
    setBusy(true);
    try {
      await api.deleteSite(siteId);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err?.message || "The target could not be deleted.");
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-5 py-24 text-[11px] uppercase tracking-[0.16em] text-gray-500 sm:px-8">
        <Spinner /> {t("site_detail_loading")}
      </div>
    );
  }

  if (!site) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 sm:px-8">
        <EmptyState
          eyebrow={t("site_detail_not_found_eyebrow")}
          title={t("site_detail_not_found_title")}
          action={
            <Button onClick={() => navigate("/")}>{t("site_detail_back_overview")}</Button>
          }
        >
          {error || t("site_detail_not_found_body")}
        </EmptyState>
      </div>
    );
  }

  const previousScan = scans.find((scan) => scan.id !== activeScan?.id && scan.status === "completed");
  const findings = sortBySeverity(activeScan?.findings || []);
  const sections = activeScan?.sections || activeScan?.raw_data?.sections || [];
  const tabs = [
    [
      "findings",
      `${t("site_detail_tab_findings")}${findings.length ? ` (${findings.length})` : ""}`,
    ],
    ["history", `${t("site_detail_tab_history")}${scans.length ? ` (${scans.length})` : ""}`],
    ["transport", t("site_detail_tab_transport")],
    ["verification", t("site_detail_tab_verification")],
  ];

  return (
    <div className="mx-auto max-w-6xl px-5 pb-16 pt-10 sm:px-8 sm:pt-14">
      <nav className="print-hidden flex items-center gap-2 text-[9px] uppercase tracking-[0.16em] text-gray-400">
        <Link to="/" className="hover:text-black">
          {t("site_detail_breadcrumb")}
        </Link>
        <span aria-hidden="true">/</span>
        <span className="truncate text-gray-600">{displayHostname(site)}</span>
      </nav>

      <header className="mt-4 flex flex-col gap-6 border-b border-gray-200 pb-7 lg:flex-row lg:items-end lg:justify-between">
        <div className="min-w-0">
          <h1 className="display truncate text-3xl sm:text-4xl">{site.label || displayHostname(site)}</h1>
          <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-2 text-[11px] text-gray-500">
            <a
              href={site.display_url || site.url}
              target="_blank"
              rel="noreferrer"
              className="break-all font-mono text-gray-700 underline-offset-4 hover:underline"
            >
              {site.display_url || site.url}
            </a>
            <span className="flex items-center gap-2">
              <StatusDot verified={site.verified} isLocal={site.is_local} />
            </span>
            <span>
              {t("site_detail_port_line", {
                scheme: site.scheme.toUpperCase(),
                port: site.port,
              })}
            </span>
            <span>{t("site_detail_last_scan", { when: timeAgo(site.latest_scan_at) })}</span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setTab("verification")}
            disabled={site.verified || site.is_local}
          >
            {site.verified || site.is_local
              ? t("site_detail_verified")
              : t("site_detail_verify_action")}
          </Button>
          {activeScan?.status === "completed" ? (
            <Button variant="ghost" size="sm" onClick={() => navigate(`/report/${activeScan.id}`)}>
              {t("site_detail_report")}
            </Button>
          ) : null}
          <Button size="sm" onClick={runScan} loading={busy} disabled={!site.verified && !site.is_local}>
            {t("site_detail_scan_now")}
          </Button>
          <button
            type="button"
            onClick={removeSite}
            disabled={busy}
            className="border border-transparent px-2 py-1.5 text-[9px] font-medium uppercase tracking-[0.16em] text-gray-400 transition-colors hover:text-black disabled:opacity-40"
          >
            {t("site_detail_delete")}
          </button>
        </div>
      </header>

      {error ? (
        <div className="mt-5">
          <Alert onDismiss={() => setError("")}>{error}</Alert>
        </div>
      ) : null}
      {notice ? (
        <div className="mt-5">
          <Alert tone="notice" onDismiss={() => setNotice("")}>
            {notice}
          </Alert>
        </div>
      ) : null}

      <div className="mt-8 grid gap-4 lg:grid-cols-[1.35fr_0.55fr_0.6fr]">
        <ScoreHero scan={activeScan} previous={previousScan} />
        <SeverityGrid findings={findings} />
        <CategoryBars sections={sections} />
      </div>

      <div className="print-hidden mt-9 flex items-center gap-1 overflow-x-auto border-b border-gray-200">
        {tabs.map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`-mb-px shrink-0 border-b px-4 pb-3 pt-1 text-[9px] font-semibold uppercase tracking-[0.18em] transition-colors ${
              tab === key ? "border-black text-black" : "border-transparent text-gray-400 hover:text-black"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {tab === "findings" ? (
          activeScan ? (
            activeScan.status === "failed" ? (
              <Alert>
                {t("site_detail_scan_failed", { error: activeScan.error || "unknown error" })}
              </Alert>
            ) : findings.length ? (
              <div className="space-y-2.5">
                {findings.map((finding, index) => (
                  <FindingItem key={finding.id} finding={finding} index={index} defaultOpen={index === 0} />
                ))}
              </div>
            ) : (
              <EmptyState
                eyebrow={t("site_detail_clean_eyebrow")}
                title={t("site_detail_clean_title")}
              >
                <span className="whitespace-pre-line">{t("site_detail_clean_body")}</span>
              </EmptyState>
            )
          ) : (
            <EmptyState
              eyebrow={t("site_detail_noscans_eyebrow")}
              title={t("site_detail_noscans_title")}
              action={
                <Button onClick={runScan} loading={busy} disabled={!site.verified && !site.is_local}>
                  {t("site_detail_scan_now")}
                </Button>
              }
            >
              <span className="whitespace-pre-line">
                {site.verified || site.is_local
                  ? t("site_detail_noscans_ready")
                  : t("site_detail_noscans_unverified")}
              </span>
            </EmptyState>
          )
        ) : null}

        {tab === "history" ? (
          <div className="space-y-8">
            <section>
              <div className="flex items-end justify-between border-b border-gray-200 pb-2">
                <h2 className="text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
                  {t("site_detail_trend_title")}
                </h2>
                <span className="text-[9px] uppercase tracking-[0.14em] text-gray-400">
                  {t("site_detail_trend_completed", {
                    count: scans.filter((scan) => scan.status === "completed").length,
                  })}
                </span>
              </div>
              <div className="mt-4">
                <Trend scans={scans} />
              </div>
            </section>

            {scans.length ? (
              <div className="overflow-x-auto border border-gray-200">
                <table className="w-full min-w-[640px] border-collapse text-left">
                  <thead>
                    <tr className="border-b border-gray-200 bg-gray-50 text-[9px] uppercase tracking-[0.16em] text-gray-500">
                      <th className="px-4 py-3 font-semibold">{t("site_detail_history_scan")}</th>
                      <th className="px-4 py-3 font-semibold">{t("site_detail_history_when")}</th>
                      <th className="px-4 py-3 font-semibold">{t("site_detail_history_score")}</th>
                      <th className="px-4 py-3 font-semibold">{t("site_detail_history_status")}</th>
                      <th className="px-4 py-3 font-semibold">{t("site_detail_history_duration")}</th>
                      <th className="px-4 py-3" aria-label={t("site_detail_report")} />
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {scans.map((scan) => (
                      <tr key={scan.id} className="text-[11px]">
                        <td className="px-4 py-3 font-mono text-gray-500">#{String(scan.id).padStart(4, "0")}</td>
                        <td className="px-4 py-3">
                          <div>{formatDate(scan.created_at)}</div>
                          <div className="text-[10px] uppercase tracking-[0.12em] text-gray-400">
                            {scan.trigger}
                          </div>
                        </td>
                        <td className="px-4 py-3">
                          {scan.status === "completed" ? (
                            <span className="tabular-nums text-sm font-medium">{scan.score}</span>
                          ) : (
                            <span className="text-gray-400">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3 uppercase tracking-[0.12em] text-gray-500">{scan.status}</td>
                        <td className="px-4 py-3 tabular-nums text-gray-500">{scan.duration_ms} ms</td>
                        <td className="px-4 py-3 text-right">
                          {scan.status === "completed" ? (
                            <Link
                              to={`/report/${scan.id}`}
                              className="text-[9px] font-semibold uppercase tracking-[0.16em] underline-offset-4 hover:underline"
                            >
                              {t("site_detail_history_report")}
                            </Link>
                          ) : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="border border-dashed border-gray-300 px-5 py-10 text-center text-[12px] text-gray-500">
                {t("site_detail_history_empty")}
              </p>
            )}
          </div>
        ) : null}

        {tab === "transport" ? (
          activeScan ? (
            <Transport scan={activeScan} />
          ) : (
            <p className="border border-dashed border-gray-300 px-5 py-10 text-center text-[12px] text-gray-500">
              {t("site_detail_transport_empty")}
            </p>
          )
        ) : null}

        {tab === "verification" ? (
          <div className="grid gap-6 lg:grid-cols-[1.3fr_0.7fr]">
            <VerificationPanel
              siteId={site.id}
              instructions={instructions}
              onVerified={(payload) => {
                setInstructions(payload.verification);
                setSite(payload.site);
              }}
            />
            <aside className="border border-gray-200 bg-white px-5 py-5">
              <div className="eyebrow">{t("site_detail_record_title")}</div>
              <dl className="mt-4 space-y-2.5 text-[11px]">
                <div className="flex justify-between gap-3">
                  <dt className="text-gray-500">{t("site_detail_record_status")}</dt>
                  <dd className={site.verified ? "font-semibold" : "text-gray-500"}>
                    {site.verified
                      ? t("site_detail_record_verified")
                      : t("site_detail_record_pending")}
                  </dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-gray-500">{t("site_detail_record_method")}</dt>
                  <dd className="font-mono">{site.verification_method || "—"}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-gray-500">{t("site_detail_record_verified_at")}</dt>
                  <dd className="text-right">{site.verified_at ? formatDate(site.verified_at) : "—"}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-gray-500">{t("site_detail_record_registered")}</dt>
                  <dd className="text-right">{formatDate(site.created_at)}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-gray-500">{t("site_detail_record_token")}</dt>
                  <dd className="break-all text-right font-mono text-[10px]">{site.ownership_token}</dd>
                </div>
              </dl>
              <p className="mt-4 border-t border-gray-200 pt-3 text-[10px] leading-relaxed text-gray-500">
                {site.is_local
                  ? t("site_detail_record_note_local")
                  : t("site_detail_record_note")}
              </p>
            </aside>
          </div>
        ) : null}
      </div>
    </div>
  );
}
