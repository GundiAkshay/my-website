import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { displayHostname, formatDate, scoreWord, timeAgo } from "../lib/format";
import { Alert, Button, EmptyState, Spinner, Stat } from "../components/ui";
import StatusDot from "../components/StatusDot";
import CapabilitiesPanel from "../components/CapabilitiesPanel";

function ScoreCell({ site }) {
  const { t } = useAuth();
  if (site.latest_score === null || site.latest_score === undefined) {
    return <span className="text-[11px] text-gray-400">{t("dashboard_not_scanned")}</span>;
  }
  return (
    <span className="inline-flex items-baseline gap-2">
      <span className="tabular-nums text-lg font-light">{site.latest_score}</span>
      <span className="text-[9px] font-semibold uppercase tracking-[0.14em] text-gray-500">
        {site.latest_grade || ""}
      </span>
    </span>
  );
}

function ChartTooltip({ active, payload }) {
  const { t } = useAuth();
  if (!active || !payload || !payload.length) return null;
  const item = payload[0].payload;
  return (
    <div className="border border-black bg-white px-3 py-2 text-[11px] shadow-sm">
      <div className="font-semibold">{item.full}</div>
      <div className="mt-0.5 tabular-nums text-gray-600">
        {item.scanned
          ? t("dashboard_tooltip_score", { score: item.score, grade: item.grade })
          : t("dashboard_not_scanned")}
      </div>
    </div>
  );
}

const TERMINAL_JOB_STATUSES = new Set(["completed", "failed"]);
const JOB_POLL_INTERVAL_MS = 1200;
const JOB_POLL_TIMEOUT_MS = 15 * 60 * 1000;

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function jobSummary(progress) {
  if (progress?.total === 0) return "No verified sites are eligible to scan yet.";
  const scanned = progress?.scanned ?? 0;
  const skipped = progress?.skipped ?? 0;
  const failed = progress?.failed ?? 0;
  const alerts = progress?.alerts ?? 0;
  const parts = [`Scanned ${scanned} site${scanned === 1 ? "" : "s"}`];
  if (skipped) parts.push(`${skipped} skipped because a scan was already running`);
  if (failed) parts.push(`${failed} failed`);
  if (alerts) parts.push(`${alerts} regression alert${alerts === 1 ? "" : "s"} sent`);
  return `${parts.join(", ")}.`;
}

export default function Dashboard() {
  const { user, t } = useAuth();
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [system, setSystem] = useState(null);
  const [job, setJob] = useState(null);
  const aliveRef = useRef(true);

  const load = useCallback(async () => {
    setError("");
    try {
      const [summaryPayload, sitePayload] = await Promise.all([api.summary(), api.listSites()]);
      setSummary(summaryPayload);
      setSites(Array.isArray(sitePayload) ? sitePayload : []);
    } catch (err) {
      setError(err?.message || "Could not load the dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    aliveRef.current = true;
    return () => {
      aliveRef.current = false;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    api
      .systemStatus()
      .then((payload) => {
        if (!cancelled) setSystem(payload);
      })
      .catch(() => {
        /* The private-scan notice simply stays on its conservative default. */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const chartData = useMemo(() => {
    return sites
      .filter((site) => site.latest_score !== null && site.latest_score !== undefined)
      .slice(0, 12)
      .map((site) => {
        const host = displayHostname(site);
        return {
          name: host.length > 18 ? `${host.slice(0, 17)}…` : host,
          full: host,
          score: site.latest_score,
          grade: site.latest_grade || "",
          scanned: true,
        };
      });
  }, [sites]);

  const attention = useMemo(
    () =>
      [...sites]
        .filter((site) => site.open_critical > 0)
        .sort((a, b) => b.open_critical - a.open_critical || (a.latest_score ?? 101) - (b.latest_score ?? 101))
        .slice(0, 5),
    [sites]
  );

  async function waitForJob(initial) {
    let progress = initial;
    const deadline = Date.now() + JOB_POLL_TIMEOUT_MS;
    let transientErrors = 0;
    while (
      aliveRef.current &&
      !TERMINAL_JOB_STATUSES.has(progress.status) &&
      Date.now() < deadline
    ) {
      await sleep(JOB_POLL_INTERVAL_MS);
      if (!aliveRef.current) return null;
      try {
        progress = await api.runAllStatus(initial.job_id);
        transientErrors = 0;
      } catch (err) {
        transientErrors += 1;
        if (transientErrors >= 3) throw err;
        continue;
      }
      if (aliveRef.current) setJob(progress);
    }
    if (!aliveRef.current) return null;
    if (TERMINAL_JOB_STATUSES.has(progress.status)) return progress;
    throw new Error(
      "The scan job is still running. It may still finish in the background — refresh the dashboard to see its progress."
    );
  }

  async function runAll() {
    if (busy || job) return;
    setBusy("all");
    setError("");
    setNotice("");
    try {
      const result = await api.runAllScans();
      // The hosted backend queues a job and scans in a background worker. The
      // local Python backend still answers synchronously without a job_id.
      if (result?.job_id === undefined || result?.job_id === null) {
        setNotice(jobSummary(result));
        await load();
        return;
      }
      setJob(result);
      let final = result;
      if (!TERMINAL_JOB_STATUSES.has(result.status)) {
        final = await waitForJob(result);
        if (!final) return;
      }
      if (!aliveRef.current) return;
      setJob(null);
      await load();
      if (final.status === "failed") {
        setError(final.error ? `The scan job failed: ${final.error}` : "The scan job failed.");
      } else {
        setNotice(jobSummary(final));
      }
    } catch (err) {
      if (aliveRef.current) {
        setJob(null);
        setError(err?.message || "Could not run the scans.");
      }
    } finally {
      if (aliveRef.current) setBusy("");
    }
  }

  async function addLab() {
    setBusy("lab");
    setError("");
    setNotice("");
    try {
      const result = await api.addLabSites();
      setNotice(
        `Registered ${result.sites.length} lab targets. Start the Docker lab, then run a scan.`
      );
      await load();
    } catch (err) {
      setError(err?.message || "Could not register the lab targets.");
    } finally {
      setBusy("");
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl px-5 py-16 sm:px-8">
        <div className="h-3 w-24 animate-pulse bg-gray-200" />
        <div className="mt-6 h-10 w-2/3 animate-pulse bg-gray-100" />
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((key) => (
            <div key={key} className="h-28 animate-pulse border border-gray-200 bg-gray-50" />
          ))}
        </div>
      </div>
    );
  }

  const hasSites = sites.length > 0;
  const privateAllowed = system ? Boolean(system.allow_private_network_scans) : false;
  const jobTotal = job?.total || 0;
  const jobDone = job ? Math.min((job.scanned || 0) + (job.skipped || 0) + (job.failed || 0), jobTotal) : 0;
  const jobPct = jobTotal ? Math.round((jobDone / jobTotal) * 100) : 0;

  return (
    <div>
      <div className="mx-auto max-w-6xl px-5 pb-10 pt-12 sm:px-8 sm:pt-16">
        <div className="flex flex-col gap-6 border-b border-gray-200 pb-8 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <div className="eyebrow">{t("dashboard_eyebrow")}</div>
            <h1 className="display mt-3 text-4xl sm:text-5xl">{t("dashboard_heading")}</h1>
            <p className="mt-3 max-w-xl whitespace-pre-line text-[13px] leading-relaxed text-gray-600">
              {user?.full_name ? `${user.full_name} · ` : ""}
              {hasSites
                ? t(sites.length === 1 ? "dashboard_intro_one" : "dashboard_intro_many", {
                    count: sites.length,
                  })
                : t("dashboard_intro_empty")}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {privateAllowed ? (
              <Button
                variant="ghost"
                size="sm"
                onClick={addLab}
                loading={busy === "lab"}
                disabled={Boolean(job)}
              >
                {t("dashboard_action_lab")}
              </Button>
            ) : null}
            <Button
              variant="ghost"
              size="sm"
              onClick={runAll}
              loading={busy === "all"}
              disabled={!hasSites || Boolean(job)}
            >
              {t("dashboard_action_run_all")}
            </Button>
            <Button size="sm" onClick={() => navigate("/sites/new")}>
              {t("dashboard_action_add_site")}
            </Button>
          </div>
        </div>

        {error ? (
          <div className="mt-6">
            <Alert onDismiss={() => setError("")}>{error}</Alert>
          </div>
        ) : null}
        {notice ? (
          <div className="mt-6">
            <Alert tone="notice" onDismiss={() => setNotice("")}>
              {notice}
            </Alert>
          </div>
        ) : null}
        {job ? (
          <div className="mt-6 border border-gray-300 bg-gray-50 px-4 py-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-[12px]">
              <span className="flex items-center gap-2">
                <Spinner />
                {jobTotal
                  ? t("dashboard_job_running", { done: jobDone, total: jobTotal })
                  : t("dashboard_job_starting")}
              </span>
              <span className="text-[10px] uppercase tracking-[0.14em] text-gray-500">
                {job.status || "queued"}
              </span>
            </div>
            <div
              className="mt-2 h-1 w-full bg-gray-200"
              role="progressbar"
              aria-label="Scan job progress"
              aria-valuemin={0}
              aria-valuemax={jobTotal || 1}
              aria-valuenow={jobDone}
            >
              <div
                className="h-full bg-accent transition-all duration-500"
                style={{ width: `${jobPct}%` }}
              />
            </div>
          </div>
        ) : null}

        {!hasSites ? (
          <div className="mt-10">
            <EmptyState
              eyebrow={t("dashboard_empty_eyebrow")}
              title={t("dashboard_empty_title")}
              action={
                <>
                  <Button onClick={() => navigate("/sites/new")}>
                    {t("dashboard_empty_action_add")}
                  </Button>
                  {privateAllowed ? (
                    <Button variant="ghost" onClick={addLab} loading={busy === "lab"}>
                      {t("dashboard_empty_action_lab")}
                    </Button>
                  ) : null}
                </>
              }
            >
              {t("dashboard_empty_body_public")}{" "}
              {privateAllowed
                ? t("dashboard_empty_body_private")
                : t("dashboard_empty_body_private_disabled")}
            </EmptyState>
          </div>
        ) : (
          <>
            <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Stat
                label={t("dashboard_stat_average")}
                value={summary?.average_score ?? "—"}
                hint={
                  summary?.average_score !== null && summary?.average_score !== undefined
                    ? scoreWord(summary.average_score)
                    : t("dashboard_stat_average_empty")
                }
                emphasis
              />
              <Stat
                label={t("dashboard_stat_targets")}
                value={summary?.sites_total ?? sites.length}
                hint={t("dashboard_stat_targets_hint", {
                  verified: summary?.sites_verified ?? 0,
                  pending: summary?.sites_pending ?? 0,
                })}
              />
              <Stat
                label={t("dashboard_stat_critical")}
                value={summary?.critical_total ?? 0}
                hint={t("dashboard_stat_critical_hint", { count: summary?.high_total ?? 0 })}
                emphasis
              />
              <Stat
                label={t("dashboard_stat_scans")}
                value={summary?.scans_last_24h ?? 0}
                hint={
                  summary?.last_scan_at
                    ? t("dashboard_stat_scans_last", { when: timeAgo(summary.last_scan_at) })
                    : t("dashboard_stat_scans_empty")
                }
              />
            </div>

            <div className="mt-10 grid gap-10 lg:grid-cols-[1.4fr_0.6fr]">
              <section className="min-w-0">
                <div className="flex items-end justify-between border-b border-gray-200 pb-3">
                  <h2 className="text-[10px] font-semibold uppercase tracking-[0.2em]">
                    {t("dashboard_chart_title")}
                  </h2>
                  <span className="text-[10px] uppercase tracking-[0.14em] text-gray-400">
                    {t("dashboard_chart_tag")}
                  </span>
                </div>
                {chartData.length ? (
                  <div className="mt-5 h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={chartData} margin={{ top: 8, right: 4, left: -18, bottom: 4 }}>
                        <CartesianGrid stroke="rgb(var(--ws-gray-200-rgb))" vertical={false} />
                        <XAxis
                          dataKey="name"
                          tick={{ fill: "rgb(var(--ws-gray-500-rgb))", fontSize: 9 }}
                          tickLine={false}
                          axisLine={{ stroke: "rgb(var(--ws-gray-300-rgb))" }}
                          interval={0}
                          angle={-18}
                          textAnchor="end"
                          height={54}
                        />
                        <YAxis
                          domain={[0, 100]}
                          tick={{ fill: "rgb(var(--ws-gray-400-rgb))", fontSize: 9 }}
                          tickLine={false}
                          axisLine={false}
                          ticks={[0, 25, 50, 75, 100]}
                        />
                        <Tooltip
                          content={<ChartTooltip />}
                          cursor={{ fill: "rgb(var(--ws-gray-100-rgb))" }}
                        />
                        <Bar dataKey="score" maxBarSize={44}>
                          {chartData.map((entry) => (
                            <Cell
                              key={entry.full}
                              fill={
                                entry.score >= 80
                                  ? "rgb(var(--ws-accent-rgb))"
                                  : entry.score >= 60
                                    ? "rgb(var(--ws-gray-700-rgb))"
                                    : "rgb(var(--ws-gray-400-rgb))"
                              }
                            />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <p className="mt-5 border border-dashed border-gray-300 px-5 py-10 text-center text-[12px] text-gray-500">
                    {t("dashboard_chart_empty")}
                  </p>
                )}
              </section>

              <section className="min-w-0">
                <div className="flex items-end justify-between border-b border-gray-200 pb-3">
                  <h2 className="text-[10px] font-semibold uppercase tracking-[0.2em]">
                    {t("dashboard_attention_title")}
                  </h2>
                  <span className="text-[10px] uppercase tracking-[0.14em] text-gray-400">
                    {t("dashboard_attention_tag")}
                  </span>
                </div>
                {attention.length ? (
                  <ul className="mt-2 divide-y divide-gray-200">
                    {attention.map((site) => (
                      <li key={site.id}>
                        <Link
                          to={`/sites/${site.id}`}
                          className="flex items-center justify-between gap-3 py-3 transition-colors hover:bg-gray-50"
                        >
                          <span className="min-w-0">
                            <span className="block truncate text-[12px] font-medium">{displayHostname(site)}</span>
                            <span className="mt-0.5 block text-[10px] text-gray-500">
                              {site.label || site.display_url || site.url}
                            </span>
                          </span>
                          <span className="shrink-0 text-right">
                            <span className="block tabular-nums text-sm font-semibold">
                              {site.open_critical}
                            </span>
                            <span className="text-[9px] uppercase tracking-[0.14em] text-gray-400">
                              {t("dashboard_attention_unit")}
                            </span>
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-5 border border-dashed border-gray-300 px-5 py-8 text-center text-[12px] text-gray-500">
                    {t("dashboard_attention_empty")}
                  </p>
                )}
              </section>
            </div>

            <section className="mt-12">
              <div className="flex items-end justify-between border-b border-gray-200 pb-3">
                <h2 className="text-[10px] font-semibold uppercase tracking-[0.2em]">
                  {t("dashboard_targets_title")}
                </h2>
                <span className="text-[10px] uppercase tracking-[0.14em] text-gray-400">
                  {summary?.sites_pending
                    ? t("dashboard_targets_pending", { count: summary.sites_pending })
                    : t("dashboard_targets_all_verified")}
                </span>
              </div>

              <div className="mt-4 overflow-x-auto border border-gray-200">
                <table className="w-full min-w-[760px] border-collapse text-left">
                  <thead>
                    <tr className="border-b border-gray-200 bg-gray-50 text-[9px] uppercase tracking-[0.16em] text-gray-500">
                      <th className="px-4 py-3 font-semibold">{t("dashboard_table_target")}</th>
                      <th className="px-4 py-3 font-semibold">{t("dashboard_table_ownership")}</th>
                      <th className="px-4 py-3 font-semibold">{t("dashboard_table_score")}</th>
                      <th className="px-4 py-3 font-semibold">{t("dashboard_table_critical")}</th>
                      <th className="px-4 py-3 font-semibold">{t("dashboard_table_last_scan")}</th>
                      <th className="px-4 py-3" aria-label="Open" />
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200">
                    {sites.map((site) => (
                      <tr
                        key={site.id}
                        className="cursor-pointer transition-colors hover:bg-gray-50"
                        onClick={() => navigate(`/sites/${site.id}`)}
                      >
                        <td className="max-w-[260px] px-4 py-4">
                          <div className="truncate text-[12px] font-medium">{displayHostname(site)}</div>
                          <div className="mt-0.5 truncate text-[10px] text-gray-500">
                            {site.label || site.display_url || site.url}
                          </div>
                        </td>
                        <td className="px-4 py-4">
                          <StatusDot verified={site.verified} isLocal={site.is_local} />
                        </td>
                        <td className="px-4 py-4">
                          <ScoreCell site={site} />
                        </td>
                        <td className="px-4 py-4">
                          {site.open_critical > 0 ? (
                            <span className="tabular-nums text-sm font-semibold">{site.open_critical}</span>
                          ) : (
                            <span className="text-[11px] text-gray-400">0</span>
                          )}
                        </td>
                        <td className="px-4 py-4">
                          <div className="text-[11px] text-gray-700">{timeAgo(site.latest_scan_at)}</div>
                          <div className="mt-0.5 text-[10px] text-gray-400">
                            {site.latest_scan_at ? formatDate(site.latest_scan_at, { withTime: false }) : "—"}
                          </div>
                        </td>
                        <td className="px-4 py-4 text-right">
                          <span className="font-mono text-[11px] text-gray-400" aria-hidden="true">
                            →
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mt-3 text-[10px] uppercase tracking-[0.14em] text-gray-400">
                {t("dashboard_table_hint")}
              </p>
            </section>
          </>
        )}
      </div>

      {!hasSites ? <CapabilitiesPanel showLab={privateAllowed} /> : null}
    </div>
  );
}
