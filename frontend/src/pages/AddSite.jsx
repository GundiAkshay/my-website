import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Alert, Button, CodeBlock, CopyButton, Field } from "../components/ui";
import VerificationPanel from "../components/VerificationPanel";

export default function AddSite() {
  const { t } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ url: "", label: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);
  const [labBusy, setLabBusy] = useState(false);
  const [labNotice, setLabNotice] = useState("");
  const [system, setSystem] = useState(null);
  const privateAllowed = Boolean(system?.allow_private_network_scans);

  useEffect(() => {
    let cancelled = false;
    api
      .systemStatus()
      .then((payload) => {
        if (!cancelled) setSystem(payload);
      })
      .catch(() => {
        /* Leave the lab action disabled until the deployment policy is known. */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function onSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setCreated(null);
    try {
      const payload = await api.addSite(form.url.trim(), form.label.trim());
      setCreated(payload);
      setForm({ url: "", label: "" });
    } catch (err) {
      setError(err?.message || "The site could not be registered.");
    } finally {
      setBusy(false);
    }
  }

  async function registerLab() {
    if (!privateAllowed) {
      setError(t("add_site_lab_error_private"));
      return;
    }
    setLabBusy(true);
    setError("");
    setLabNotice("");
    try {
      const payload = await api.addLabSites();
      setLabNotice(t("add_site_lab_registered", { count: payload.sites.length }));
    } catch (err) {
      setError(err?.message || "The lab targets could not be registered.");
    } finally {
      setLabBusy(false);
    }
  }

  const site = created?.site;

  return (
    <div className="mx-auto max-w-4xl px-5 pb-16 pt-12 sm:px-8 sm:pt-16">
      <div className="border-b border-gray-200 pb-8">
        <div className="eyebrow">{t("add_site_eyebrow")}</div>
        <h1 className="display mt-3 text-4xl sm:text-5xl">{t("add_site_heading")}</h1>
        <p className="mt-3 max-w-2xl whitespace-pre-line text-[13px] leading-relaxed text-gray-600">
          {t("add_site_intro")}
        </p>
      </div>

      {error ? (
        <div className="mt-6">
          <Alert onDismiss={() => setError("")}>{error}</Alert>
        </div>
      ) : null}

      <form onSubmit={onSubmit} className="mt-8 border border-gray-200 bg-white p-6 sm:p-8">
        <div className="grid gap-5 sm:grid-cols-[1.6fr_1fr]">
          <Field label={t("add_site_url_label")} hint={t("add_site_url_hint")}>
            <input
              className="input font-mono text-[13px]"
              type="text"
              inputMode="url"
              placeholder={t("add_site_url_placeholder")}
              value={form.url}
              onChange={(event) => setForm((current) => ({ ...current, url: event.target.value }))}
              required
              autoFocus
            />
          </Field>
          <Field label={t("add_site_label_label")} hint={t("add_site_label_hint")}>
            <input
              className="input"
              type="text"
              placeholder={t("add_site_label_placeholder")}
              maxLength={160}
              value={form.label}
              onChange={(event) => setForm((current) => ({ ...current, label: event.target.value }))}
            />
          </Field>
        </div>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <Button type="submit" loading={busy}>
            {t("add_site_submit")}
          </Button>
          <Button variant="ghost" onClick={() => navigate(-1)}>
            {t("add_site_cancel")}
          </Button>
        </div>

        <div className="mt-6 border-t border-gray-200 pt-4 text-[10px] uppercase tracking-[0.14em] text-gray-400">
          {privateAllowed ? t("add_site_policy_private") : t("add_site_policy_public")}
        </div>
      </form>

      {site ? (
        <div className="mt-10">
          <div className="flex flex-wrap items-end justify-between gap-4 border-b border-gray-200 pb-3">
            <div>
              <div className="eyebrow">{t("add_site_registered_eyebrow")}</div>
              <div className="mt-1 font-mono text-[13px]">{site.display_url || site.url}</div>
            </div>
            <div className="flex items-center gap-2">
              <Button size="sm" variant="ghost" onClick={() => setCreated(null)}>
                {t("add_site_registered_add_another")}
              </Button>
              <Button size="sm" onClick={() => navigate(`/sites/${site.id}`)}>
                {t("add_site_registered_open")}
              </Button>
            </div>
          </div>

          <div className="mt-5">
            <VerificationPanel
              siteId={site.id}
              instructions={created.verification}
              onVerified={() => {
                setCreated((current) =>
                  current ? { ...current, verification: { ...current.verification, verified: true } } : current
                );
              }}
            />
          </div>

          <div className="mt-6 border border-gray-200">
            <div className="border-b border-gray-200 bg-gray-50 px-4 py-2 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
              {t("add_site_cli_heading")}
            </div>
            <div className="p-4">
              <CodeBlock
                code={`python cli.py add ${site.display_url || site.url}`}
                label={t("add_site_cli_label")}
                actions={<CopyButton value={`python cli.py add ${site.display_url || site.url}`} />}
              />
              <p className="mt-2 whitespace-pre-line text-[10px] leading-relaxed text-gray-500">
                {t("add_site_cli_note")}
              </p>
            </div>
          </div>
        </div>
      ) : null}

      <section className="mt-14 border-t border-gray-200 pt-8">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <div className="eyebrow">{t("add_site_lab_eyebrow")}</div>
            <h2 className="display mt-2 text-2xl">{t("add_site_lab_title")}</h2>
            <p className="mt-2 max-w-xl whitespace-pre-line text-[12px] leading-relaxed text-gray-600">
              {t("add_site_lab_body")}
            </p>
          </div>
          <Button
            variant="ghost"
            onClick={registerLab}
            loading={labBusy}
            disabled={!privateAllowed}
            className="shrink-0"
          >
            {t("add_site_lab_button")}
          </Button>
        </div>

        {system && !privateAllowed ? (
          <div className="mt-5">
            <Alert tone="notice">
              <span className="whitespace-pre-line">{t("add_site_lab_disabled_notice")}</span>
            </Alert>
          </div>
        ) : null}

        {labNotice ? (
          <div className="mt-5">
            <Alert tone="notice" onDismiss={() => setLabNotice("")}>
              {labNotice} <Link to="/" className="underline underline-offset-4">{t("lab_open_dashboard")}</Link>.
            </Alert>
          </div>
        ) : null}

        <div className="mt-5 grid gap-4 sm:grid-cols-3">
          {[
            ["https://localhost:8081", t("add_site_fixture1_name"), t("add_site_fixture1_detail")],
            ["http://localhost:8080", t("add_site_fixture2_name"), t("add_site_fixture2_detail")],
            ["https://localhost:8082", t("add_site_fixture3_name"), t("add_site_fixture3_detail")],
          ].map(([url, name, detail]) => (
            <div key={url} className="border border-gray-200 px-4 py-4">
              <div className="text-[10px] font-semibold uppercase tracking-[0.16em]">{name}</div>
              <div className="mt-1 break-all font-mono text-[11px] text-gray-700">{url}</div>
              <div className="mt-1 text-[10px] text-gray-500">{detail}</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
