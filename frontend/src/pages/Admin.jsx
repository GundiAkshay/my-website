import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import {
  accentForeground,
  normalizeHex,
  normalizeOptionalHex,
  photoPreviewStyle,
  safeImageValue,
} from "../lib/appearance";
import { BRANDING_DEFAULTS, useAuth } from "../lib/auth";
import { CONTENT_DEFAULTS, CONTENT_GROUPS } from "../lib/content";
import { compressImageFile } from "../lib/image";
import { Alert, Button, EmptyState, Field } from "../components/ui";

const GROUPS = [
  {
    title: "Interface",
    detail: "Shown in the header, footer and on the sign-in screen.",
    fields: [
      { key: "app_name", label: "Application name", limit: 80, required: true },
      { key: "tagline", label: "Tagline", limit: 160 },
      { key: "footer_note", label: "Footer note", limit: 200 },
    ],
  },
  {
    title: "Landing heading",
    detail: "The large heading and supporting paragraph on the sign-in screen.",
    fields: [
      {
        key: "hero_heading",
        label: "Hero heading",
        limit: 160,
        required: true,
        multiline: true,
        hint: "Line breaks are preserved.",
      },
      { key: "hero_subheading", label: "Hero subheading", limit: 400, multiline: true },
    ],
  },
  {
    title: "Report",
    detail: "Used on the printable report and the exported HTML document.",
    fields: [
      { key: "report_title", label: "Report title", limit: 80, required: true },
      { key: "report_subtitle", label: "Report subtitle", limit: 160 },
      { key: "report_footer", label: "Report footer", limit: 200 },
    ],
  },
  {
    title: "Alert email",
    detail: "Used in the footer of regression alert emails.",
    fields: [{ key: "email_footer", label: "Email footer", limit: 300, multiline: true }],
  },
];

const PHOTO_FIELDS = [
  {
    key: "login_background_url",
    label: "Sign-in hero photo",
    detail:
      "Layered behind the heading on the sign-in screen under an accent-coloured overlay so the text stays legible.",
  },
  {
    key: "app_background_url",
    label: "Workspace backdrop photo",
    detail:
      "Shown faintly behind the dashboard and workspace pages, softened by a tint of the page background.",
  },
];

const GRADE_FIELDS = [
  {
    key: "color_accent",
    label: "Accent",
    detail: "Buttons, brand mark, hero panel, progress bars and active links.",
  },
  {
    key: "color_background",
    label: "Page background",
    detail: "The canvas behind the workspace and overlays.",
  },
  {
    key: "color_surface",
    label: "Card surface",
    detail: "Cards, panels, inputs, the header and the report sheet.",
  },
  {
    key: "color_text",
    label: "Primary text",
    detail: "Body copy, borders, the derived grey ramp and automatic headings.",
  },
];

const HEADING_DETAIL =
  "Every heading (h1–h6) across the site. Leave it on Auto to follow the primary text colour (and white over the accent panel).";

const GRADE_PRESETS = [
  {
    name: "Monochrome",
    color_accent: "#000000",
    color_background: "#ffffff",
    color_surface: "#ffffff",
    color_text: "#000000",
  },
  {
    name: "Slate",
    color_accent: "#1e293b",
    color_background: "#f4f6f9",
    color_surface: "#ffffff",
    color_text: "#0f172a",
  },
  {
    name: "Midnight",
    color_accent: "#1e3a8a",
    color_background: "#f3f6fc",
    color_surface: "#ffffff",
    color_text: "#0b1533",
  },
  {
    name: "Forest",
    color_accent: "#14532d",
    color_background: "#f3f7f3",
    color_surface: "#ffffff",
    color_text: "#0f2418",
  },
  {
    name: "Burgundy",
    color_accent: "#5b1220",
    color_background: "#faf5f5",
    color_surface: "#ffffff",
    color_text: "#2a0d12",
  },
  {
    name: "Sand",
    color_accent: "#6b4f1d",
    color_background: "#f8f4ec",
    color_surface: "#fffdf8",
    color_text: "#2b2113",
  },
];

const HEX_COLOR = /^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;
const ALL_COPY_FIELDS = CONTENT_GROUPS.flatMap((group) => group.fields);

function initialForm(branding) {
  return { ...BRANDING_DEFAULTS, ...(branding || {}), color_heading: branding?.color_heading || "" };
}

function initialContent(content) {
  return { ...CONTENT_DEFAULTS, ...(content || {}) };
}

function GradePreview({ form }) {
  const accent = normalizeHex(form.color_accent, "#000000");
  const background = normalizeHex(form.color_background, "#ffffff");
  const surface = normalizeHex(form.color_surface, "#ffffff");
  const text = normalizeHex(form.color_text, "#000000");
  const headingHex = normalizeOptionalHex(form.color_heading);
  const heading = headingHex || text;
  const heroHeading = headingHex || accentForeground(accent);
  return (
    <div
      className="mt-5 border border-gray-200 p-4 transition-colors"
      style={{ backgroundColor: background }}
    >
      <div className="border p-4" style={{ backgroundColor: surface, borderColor: text }}>
        <div
          className="text-[9px] font-semibold uppercase tracking-[0.18em]"
          style={{ color: text, opacity: 0.55 }}
        >
          Live preview · unsaved
        </div>
        <div className="mt-1 text-2xl font-light tracking-tight" style={{ color: heading }}>
          Measure the posture.
        </div>
        <p className="mt-1 text-[11px] leading-relaxed" style={{ color: text, opacity: 0.65 }}>
          Accent, page background, card surface, text and heading grading applied to the
          interface.
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span
            className="inline-flex items-center px-3 py-2 text-[9px] font-semibold uppercase tracking-[0.16em]"
            style={{ backgroundColor: accent, color: accentForeground(accent) }}
          >
            Primary action
          </span>
          <span
            className="inline-flex items-center border px-3 py-2 text-[9px] font-semibold uppercase tracking-[0.16em]"
            style={{ backgroundColor: surface, borderColor: text, color: text }}
          >
            Secondary
          </span>
        </div>
      </div>
      <div className="mt-3 p-4" style={{ backgroundColor: accent }}>
        <div className="text-lg font-light tracking-tight" style={{ color: heroHeading }}>
          Hero heading over the accent panel
        </div>
      </div>
    </div>
  );
}

export default function Admin() {
  const { user, isAdmin, branding, content, applyBranding, applyContent } = useAuth();
  const [form, setForm] = useState(() => initialForm(branding));
  const [contentForm, setContentForm] = useState(() => initialContent(content));
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [docsBusy, setDocsBusy] = useState(false);
  const [docsError, setDocsError] = useState("");
  const [docsInfo, setDocsInfo] = useState(null);

  useEffect(() => {
    setForm(initialForm(branding));
  }, [branding]);

  useEffect(() => {
    setContentForm(initialContent(content));
  }, [content]);

  if (!isAdmin) {
    return (
      <div className="mx-auto max-w-3xl px-5 py-24 sm:px-8">
        <EmptyState
          eyebrow="Restricted"
          title="Administrator access only"
          action={
            <Link to="/">
              <Button>Back to overview</Button>
            </Link>
          }
        >
          Branding, appearance, website copy, report templates and the API reference are
          reserved for the workspace administrator. Signed in as{" "}
          {user?.email || "a scanner account"}.
        </EmptyState>
      </div>
    );
  }

  function update(key) {
    return (event) => setForm((current) => ({ ...current, [key]: event.target.value }));
  }

  function updateCopy(key) {
    return (event) =>
      setContentForm((current) => ({ ...current, [key]: event.target.value }));
  }

  async function uploadPhoto(key, event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setError("");
    setNotice("");
    setUploading(key);
    try {
      const dataUrl = await compressImageFile(file);
      setForm((current) => ({ ...current, [key]: dataUrl }));
    } catch (err) {
      setError(err?.message || "The photo could not be read.");
    } finally {
      setUploading("");
    }
  }

  function clearPhoto(key) {
    setForm((current) => ({ ...current, [key]: "" }));
  }

  function applyPreset(preset) {
    setForm((current) => ({
      ...current,
      color_accent: preset.color_accent,
      color_background: preset.color_background,
      color_surface: preset.color_surface,
      color_text: preset.color_text,
      // Presets return headings to automatic colouring.
      color_heading: "",
    }));
  }

  function restoreDefaults() {
    setForm(initialForm(BRANDING_DEFAULTS));
    setContentForm(initialContent(CONTENT_DEFAULTS));
    setError("");
    setNotice("");
  }

  async function save(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    for (const field of GRADE_FIELDS) {
      const value = String(form[field.key] ?? "").trim();
      if (!/^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/.test(value)) {
        setError(`${field.label} must be a hex colour such as #1f2937.`);
        return;
      }
    }
    const headingValue = String(form.color_heading ?? "").trim();
    if (headingValue && !HEX_COLOR.test(headingValue)) {
      setError(
        "Heading colour must be a hex colour such as #1f2937, or Auto (left empty)."
      );
      return;
    }
    const overLimit = ALL_COPY_FIELDS.find(
      (field) => String(contentForm[field.key] ?? "").length > field.limit
    );
    if (overLimit) {
      setError(`"${overLimit.label}" must be ${overLimit.limit} characters or fewer.`);
      return;
    }
    setBusy(true);
    try {
      const brandingPayload = await api.updateBranding({
        ...form,
        color_heading: headingValue,
      });
      applyBranding(brandingPayload.branding);
      const contentPayload = await api.updateContent(contentForm);
      applyContent(contentPayload.content);
      setNotice("Branding, photos, colour grading and website copy saved.");
    } catch (err) {
      setError(err?.message || "The changes could not be saved.");
    } finally {
      setBusy(false);
    }
  }

  async function openDocs() {
    setDocsError("");
    setDocsInfo(null);
    setDocsBusy(true);
    // Open synchronously so popup blockers treat it as part of the click, then
    // sever the opener reference before navigating to the issued URL.
    let popup = null;
    try {
      popup = window.open("", "_blank");
    } catch {
      popup = null;
    }
    try {
      const payload = await api.docsToken();
      setDocsInfo(payload);
      if (popup) {
        try {
          popup.opener = null;
        } catch {
          /* cross-origin handle; ignore */
        }
        popup.location.href = payload.url;
      }
    } catch (err) {
      if (popup) popup.close();
      setDocsError(err?.message || "The API reference link could not be issued.");
    } finally {
      setDocsBusy(false);
    }
  }

  const headingRaw = String(form.color_heading ?? "");
  const headingHex = normalizeOptionalHex(headingRaw);
  const headingAuto = headingRaw.trim() === "";
  const headingPickerValue = headingHex || normalizeHex(form.color_text, "#000000");

  return (
    <div className="mx-auto max-w-4xl px-5 pb-20 pt-10 sm:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-gray-200 pb-6">
        <div>
          <div className="eyebrow">Administrator</div>
          <h1 className="display mt-2 text-4xl">Workspace settings</h1>
          <p className="mt-3 max-w-xl text-[12px] leading-relaxed text-gray-600">
            You are the only account that can edit the website copy, heading, background
            photos, colour grading, report templates and open the API reference. Scanner
            accounts can register targets and run scans, nothing more.
          </p>
        </div>
        <span className="tag">Signed in as {user?.email}</span>
      </div>

      <form onSubmit={save} className="mt-8 space-y-10">
        {error ? <Alert onDismiss={() => setError("")}>{error}</Alert> : null}
        {notice ? (
          <Alert tone="notice" onDismiss={() => setNotice("")}>
            {notice}
          </Alert>
        ) : null}

        {GROUPS.map((group) => (
          <section key={group.title}>
            <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-gray-200 pb-3">
              <h2 className="text-[11px] font-semibold uppercase tracking-[0.2em]">
                {group.title}
              </h2>
              <span className="text-[10px] text-gray-500">{group.detail}</span>
            </div>

            <div className="mt-5 space-y-5">
              {group.fields.map((field) => {
                const value = form[field.key] ?? "";
                const over = value.length > field.limit;
                const hint = `${value.length}/${field.limit} characters${
                  field.required ? " · required" : ""
                }${field.hint ? ` · ${field.hint}` : ""}`;
                return (
                  <Field key={field.key} label={field.label} hint={hint}>
                    {field.multiline ? (
                      <textarea
                        className="input min-h-[90px] resize-y"
                        value={value}
                        onChange={update(field.key)}
                        maxLength={field.limit + 40}
                      />
                    ) : (
                      <input
                        className="input"
                        type="text"
                        value={value}
                        onChange={update(field.key)}
                        maxLength={field.limit + 40}
                      />
                    )}
                    {over ? (
                      <span className="mt-1 block text-[11px] font-medium">
                        Too long — trim to {field.limit} characters before saving.
                      </span>
                    ) : null}
                  </Field>
                );
              })}
            </div>
          </section>
        ))}

        <section>
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-gray-200 pb-3">
            <h2 className="text-[11px] font-semibold uppercase tracking-[0.2em]">
              Background photos
            </h2>
            <span className="text-[10px] text-gray-500">
              Upload a photo (resized in your browser) or link to a hosted image.
            </span>
          </div>

          <div className="mt-5 grid gap-5 lg:grid-cols-2">
            {PHOTO_FIELDS.map((field) => {
              const value = String(form[field.key] ?? "");
              const uploaded = value.startsWith("data:");
              const preview = safeImageValue(value);
              const processing = uploading === field.key;
              return (
                <div key={field.key} className="border border-gray-200 bg-white p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="field-label mb-0">{field.label}</span>
                    {uploaded ? (
                      <span className="tag">
                        Uploaded · ≈{Math.max(1, Math.round((value.length * 3) / 4 / 1024))} KB
                      </span>
                    ) : null}
                  </div>
                  <div
                    className="mt-3 flex h-32 items-center justify-center border border-dashed border-gray-300 bg-gray-50 bg-cover bg-center text-[10px] uppercase tracking-[0.14em] text-gray-400"
                    style={photoPreviewStyle(preview)}
                    role="img"
                    aria-label={preview ? `${field.label} preview` : "No photo selected"}
                  >
                    {preview ? null : "No photo selected"}
                  </div>
                  <label className="mt-3 block">
                    <span className="text-[9px] font-semibold uppercase tracking-[0.16em] text-gray-500">
                      Image URL
                    </span>
                    <input
                      className="input mt-1.5"
                      type="url"
                      placeholder={
                        uploaded
                          ? "Uploaded photo — paste a URL to replace it"
                          : "https://example.com/photo.jpg"
                      }
                      value={uploaded ? "" : value}
                      onChange={update(field.key)}
                      maxLength={2000}
                    />
                  </label>
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    <label
                      className={`btn btn-ghost btn-sm cursor-pointer ${
                        uploading ? "pointer-events-none opacity-50" : ""
                      }`}
                    >
                      {processing ? "Processing…" : uploaded ? "Replace upload" : "Upload photo"}
                      <input
                        type="file"
                        accept="image/png,image/jpeg,image/webp,image/gif"
                        className="hidden"
                        onChange={(event) => uploadPhoto(field.key, event)}
                      />
                    </label>
                    {value ? (
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => clearPhoto(field.key)}
                      >
                        Remove
                      </Button>
                    ) : null}
                  </div>
                  <p className="mt-2 text-[10px] leading-relaxed text-gray-500">{field.detail}</p>
                </div>
              );
            })}
          </div>
        </section>

        <section>
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-gray-200 pb-3">
            <h2 className="text-[11px] font-semibold uppercase tracking-[0.2em]">
              Colour grading
            </h2>
            <span className="text-[10px] text-gray-500">
              The neutral grey ramp is derived from the surface and text colours.
            </span>
          </div>

          <div className="mt-5 flex flex-wrap items-center gap-2">
            <span className="text-[9px] font-semibold uppercase tracking-[0.16em] text-gray-500">
              Presets
            </span>
            {GRADE_PRESETS.map((preset) => {
              const active =
                GRADE_FIELDS.every(
                  (field) =>
                    normalizeHex(form[field.key], "") === normalizeHex(preset[field.key], "?")
                ) && !normalizeOptionalHex(form.color_heading);
              return (
                <Button
                  key={preset.name}
                  type="button"
                  variant="ghost"
                  size="sm"
                  className={active ? "border-black" : ""}
                  onClick={() => applyPreset(preset)}
                >
                  <span
                    className="inline-block h-2.5 w-2.5"
                    style={{ backgroundColor: preset.color_accent }}
                    aria-hidden="true"
                  />
                  {preset.name}
                </Button>
              );
            })}
          </div>

          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            {GRADE_FIELDS.map((field) => {
              const raw = String(form[field.key] ?? "");
              const hex = normalizeHex(raw, "#000000");
              return (
                <div
                  key={field.key}
                  className="flex items-start gap-4 border border-gray-200 bg-white px-4 py-3"
                >
                  <input
                    type="color"
                    aria-label={`${field.label} colour picker`}
                    value={hex}
                    onChange={update(field.key)}
                    className="mt-1 h-11 w-12 shrink-0 cursor-pointer border border-gray-300 bg-white p-1"
                  />
                  <div className="min-w-0 flex-1">
                    <span className="field-label mb-0">{field.label}</span>
                    <input
                      type="text"
                      className="input mt-1.5 font-mono text-[12px] uppercase"
                      value={raw}
                      onChange={update(field.key)}
                      maxLength={7}
                      spellCheck={false}
                      aria-label={`${field.label} hex value`}
                    />
                    <p className="mt-1.5 text-[10px] leading-relaxed text-gray-500">
                      {field.detail}
                    </p>
                  </div>
                </div>
              );
            })}

            <div className="flex items-start gap-4 border border-gray-200 bg-white px-4 py-3">
              <input
                type="color"
                aria-label="Heading colour picker"
                value={headingPickerValue}
                onChange={(event) =>
                  setForm((current) => ({ ...current, color_heading: event.target.value }))
                }
                className="mt-1 h-11 w-12 shrink-0 cursor-pointer border border-gray-300 bg-white p-1"
              />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="field-label mb-0">Heading colour</span>
                  <span className="tag">{headingAuto ? "Auto" : headingHex ? "Custom" : "Invalid"}</span>
                </div>
                <div className="mt-1.5 flex items-center gap-2">
                  <input
                    type="text"
                    className="input font-mono text-[12px] uppercase"
                    value={headingRaw}
                    onChange={update("color_heading")}
                    placeholder="Auto"
                    maxLength={16}
                    spellCheck={false}
                    aria-label="Heading colour hex value"
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() =>
                      setForm((current) => ({ ...current, color_heading: "" }))
                    }
                  >
                    Auto
                  </Button>
                </div>
                <p className="mt-1.5 text-[10px] leading-relaxed text-gray-500">
                  {HEADING_DETAIL}
                </p>
              </div>
            </div>
          </div>

          <GradePreview form={form} />
        </section>

        <section>
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-gray-200 pb-3">
            <h2 className="text-[11px] font-semibold uppercase tracking-[0.2em]">
              Website content
            </h2>
            <span className="text-[10px] text-gray-500">
              Every label, heading, sentence and snippet shown across the site. Leave a field
              empty to hide it. Values are rendered as plain text.
            </span>
          </div>
        </section>

        {CONTENT_GROUPS.map((group) => (
          <section key={group.id}>
            <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-gray-200 pb-3">
              <h2 className="text-[11px] font-semibold uppercase tracking-[0.2em]">
                {group.title}
              </h2>
              <span className="text-[10px] text-gray-500">{group.detail}</span>
            </div>

            <div className="mt-5 grid gap-5 lg:grid-cols-2">
              {group.fields.map((field) => {
                const value = String(contentForm[field.key] ?? "");
                const over = value.length > field.limit;
                const changed = value !== field.default;
                return (
                  <Field
                    key={field.key}
                    label={field.label}
                    hint={`${value.length}/${field.limit} characters`}
                  >
                    {field.multiline ? (
                      <textarea
                        className="input min-h-[90px] resize-y"
                        value={value}
                        onChange={updateCopy(field.key)}
                        maxLength={field.limit + 40}
                      />
                    ) : (
                      <input
                        className="input"
                        type="text"
                        value={value}
                        onChange={updateCopy(field.key)}
                        maxLength={field.limit + 40}
                      />
                    )}
                    {over ? (
                      <span className="mt-1 block text-[11px] font-medium">
                        Too long — trim to {field.limit} characters before saving.
                      </span>
                    ) : null}
                    {changed ? (
                      <button
                        type="button"
                        className="mt-1 text-[10px] font-medium uppercase tracking-[0.14em] text-gray-500 underline underline-offset-4 hover:text-black"
                        onClick={() =>
                          setContentForm((current) => ({
                            ...current,
                            [field.key]: field.default,
                          }))
                        }
                      >
                        Restore default
                      </button>
                    ) : null}
                  </Field>
                );
              })}
            </div>
          </section>
        ))}

        <div className="flex flex-wrap items-center gap-3 border-t border-gray-200 pt-6">
          <Button type="submit" loading={busy} disabled={Boolean(uploading)}>
            Save changes
          </Button>
          <Button type="button" variant="ghost" onClick={restoreDefaults}>
            Restore defaults
          </Button>
          <span className="text-[10px] uppercase tracking-[0.14em] text-gray-400">
            Changes apply immediately across the UI, report and alert emails.
          </span>
        </div>
      </form>

      <section className="mt-12 border border-gray-200 px-6 py-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="text-[11px] font-semibold uppercase tracking-[0.2em]">
              API reference
            </h2>
            <p className="mt-2 max-w-xl text-[12px] leading-relaxed text-gray-600">
              The interactive Swagger reference is administrator-only. Opening it issues a
              five-minute, single-purpose link; anyone without that link receives a 404.
            </p>
          </div>
          <Button variant="ghost" loading={docsBusy} onClick={openDocs}>
            Open API reference
          </Button>
        </div>
        {docsError ? (
          <div className="mt-4">
            <Alert onDismiss={() => setDocsError("")}>{docsError}</Alert>
          </div>
        ) : null}
        {docsInfo ? (
          <div className="mt-4 border border-gray-200 bg-gray-50 px-4 py-3 text-[11px] leading-relaxed text-gray-600">
            Link issued — it expires in {Math.round((docsInfo.expires_in || 300) / 60)} minutes.{" "}
            <a
              href={docsInfo.url}
              target="_blank"
              rel="noreferrer"
              className="font-medium text-black underline underline-offset-4"
            >
              Open the reference
            </a>{" "}
            if the new tab did not appear. Swagger “Try it out” still needs a Bearer token or
            API key; create one from the dashboard.
          </div>
        ) : null}
      </section>
    </div>
  );
}
