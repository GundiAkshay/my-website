import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { formatDate } from "../lib/format";
import { Alert, Button, CodeBlock, CopyButton, Spinner } from "../components/ui";

export default function Lab() {
  const { t } = useAuth();
  const navigate = useNavigate();
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let cancelled = false;
    api
      .systemStatus()
      .then((payload) => {
        if (!cancelled) setStatus(payload);
      })
      .catch((err) => {
        if (!cancelled) setError(err?.message || "The system status could not be loaded.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function register() {
    if (!status?.allow_private_network_scans) {
      setError(t("lab_error_private"));
      return;
    }
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const payload = await api.addLabSites();
      setNotice(t("lab_registered_notice", { count: payload.sites.length }));
    } catch (err) {
      setError(err?.message || "The lab targets could not be registered.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="mx-auto flex max-w-5xl items-center gap-3 px-5 py-24 text-[11px] uppercase tracking-[0.16em] text-gray-500 sm:px-8">
        <Spinner /> {t("lab_loading")}
      </div>
    );
  }

  const scheduler = status?.scheduler || {};
  const labTargets = status?.lab_targets || [];
  const privateAllowed = Boolean(status?.allow_private_network_scans);
  const mailhogUrl = status?.mailhog_url || "";
  const scheduledOnNetlify = scheduler.mode === "netlify-scheduled";
  const schedulerLabel = scheduledOnNetlify
    ? `${scheduler.running ? "enabled" : "disabled"} · Netlify scheduled function${
        scheduler.schedule ? ` ${scheduler.schedule}` : ""
      } (UTC) · every ${scheduler.interval_hours}h when due`
    : scheduler.running
      ? `running · every ${scheduler.interval_hours}h`
      : "disabled in this process";

  const compose = t("lab_compose_code");
  const cliSnippet = t("lab_cli_code");

  const runtimeRows = [
    [t("lab_runtime_application"), `${status?.app || "WebSentinel"} ${status?.version ? `v${status.version}` : ""}`],
    [t("lab_runtime_public_url"), status?.public_url],
    [t("lab_runtime_scheduler"), schedulerLabel],
    [
      t("lab_runtime_next_run"),
      scheduledOnNetlify
        ? "Hourly tick — scans when the interval is due"
        : scheduler.next_run_at
          ? formatDate(scheduler.next_run_at)
          : "—",
    ],
    [t("lab_runtime_timeout"), status?.scan_timeout_seconds ? `${status.scan_timeout_seconds}s` : "—"],
    [t("lab_runtime_private_scans"), privateAllowed ? "allowed" : "blocked"],
    [t("lab_runtime_alerts"), status?.alerts_enabled ? "enabled" : "disabled"],
    [t("lab_runtime_recipients"), (status?.alert_recipients || []).join(", ") || "—"],
  ];
  if (mailhogUrl) runtimeRows.push([t("lab_runtime_mailhog"), mailhogUrl]);

  return (
    <div className="mx-auto max-w-5xl px-5 pb-16 pt-12 sm:px-8 sm:pt-16">
      <div className="border-b border-gray-200 pb-8">
        <div className="eyebrow">{t("lab_eyebrow")}</div>
        <h1 className="display mt-3 text-4xl sm:text-5xl">{t("lab_heading")}</h1>
        <p className="mt-3 max-w-2xl whitespace-pre-line text-[13px] leading-relaxed text-gray-600">
          {privateAllowed ? t("lab_intro_local") : t("lab_intro_public")}
        </p>
      </div>

      {error ? (
        <div className="mt-6">
          <Alert onDismiss={() => setError("")}>{error}</Alert>
        </div>
      ) : null}
      {notice ? (
        <div className="mt-6">
          <Alert tone="notice" onDismiss={() => setNotice("")}>
            {notice}{" "}
            <button
              type="button"
              onClick={() => navigate("/")}
              className="underline underline-offset-4"
            >
              {t("lab_open_dashboard")}
            </button>
            .
          </Alert>
        </div>
      ) : null}

      {!privateAllowed ? (
        <div className="mt-6">
          <Alert tone="notice">
            <span className="whitespace-pre-line">{t("lab_disabled_notice")}</span>
          </Alert>
        </div>
      ) : null}

      <div className="mt-8 flex flex-wrap items-center gap-2">
        <Button onClick={register} loading={busy} disabled={!privateAllowed}>
          {t("lab_register_button")}
        </Button>
        <Button variant="ghost" onClick={() => navigate("/sites/new")}>
          {t("lab_add_real_target")}
        </Button>
      </div>

      <section className="mt-10">
        <div className="flex items-end justify-between border-b border-gray-200 pb-3">
          <h2 className="text-[9px] font-semibold uppercase tracking-[0.2em] text-gray-500">
            {t("lab_fixtures_title")}
          </h2>
          <span className="text-[9px] uppercase tracking-[0.14em] text-gray-400">
            {t("lab_fixtures_tag")}
          </span>
        </div>
        <div className="mt-4 grid gap-4 md:grid-cols-3">
          {labTargets.map((target) => {
            const publicUrl = target.public_url || target.url;
            return (
              <div key={publicUrl} className="flex flex-col justify-between border border-gray-200 bg-white px-5 py-5">
                <div>
                  <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-gray-500">
                    {target.role}
                  </div>
                  <a
                    href={publicUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-2 block break-all font-mono text-[11px] text-black underline-offset-4 hover:underline"
                  >
                    {publicUrl}
                  </a>
                </div>
                <div className="mt-4 border-t border-gray-100 pt-3 text-[10px] leading-relaxed text-gray-500">
                  {target.role.includes("insecure")
                    ? t("lab_fixture_insecure_detail")
                    : target.role.includes("plaintext")
                      ? t("lab_fixture_plaintext_detail")
                      : t("lab_fixture_hardened_detail")}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      <div className="mt-12 grid gap-8 lg:grid-cols-2">
        <section>
          <h2 className="border-b border-gray-200 pb-3 text-[9px] font-semibold uppercase tracking-[0.2em] text-gray-500">
            {t("lab_stack_title")}
          </h2>
          <div className="mt-4">
            <CodeBlock
              code={compose}
              label={t("lab_code_shell_label")}
              actions={<CopyButton value={compose} />}
            />
          </div>
          <p className="mt-3 whitespace-pre-line text-[11px] leading-relaxed text-gray-500">
            {t("lab_stack_body")}
          </p>
        </section>

        <section>
          <h2 className="border-b border-gray-200 pb-3 text-[9px] font-semibold uppercase tracking-[0.2em] text-gray-500">
            {t("lab_cli_title")}
          </h2>
          <div className="mt-4">
            <CodeBlock
              code={cliSnippet}
              label={t("lab_code_shell_label")}
              actions={<CopyButton value={cliSnippet} />}
            />
          </div>
          <p className="mt-3 whitespace-pre-line text-[11px] leading-relaxed text-gray-500">
            {t("lab_cli_body")}
          </p>
        </section>
      </div>

      <section className="mt-12 border border-gray-200 bg-white">
        <div className="border-b border-gray-200 bg-gray-50 px-5 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
          {t("lab_runtime_title")}
        </div>
        <dl className="divide-y divide-gray-100">
          {runtimeRows.map(([label, value]) => (
            <div key={label} className="flex flex-col gap-1 px-5 py-3 sm:flex-row sm:items-baseline sm:gap-4">
              <dt className="w-48 shrink-0 text-[9px] font-semibold uppercase tracking-[0.16em] text-gray-500">
                {label}
              </dt>
              <dd className="break-all font-mono text-[11px] text-gray-800">
                {value || <span className="text-gray-400">{t("lab_not_configured")}</span>}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="mt-8 border border-dashed border-gray-300 px-5 py-5">
        <div className="eyebrow">{t("lab_why_title")}</div>
        <p className="mt-2 whitespace-pre-line text-[11px] leading-relaxed text-gray-600">
          {t("lab_why_body")}
        </p>
      </section>
    </div>
  );
}
