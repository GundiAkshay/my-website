import { useState } from "react";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { Alert, Button, CodeBlock, CopyButton } from "./ui";
import StatusDot from "./StatusDot";

export default function VerificationPanel({ siteId, instructions, onVerified, dense = false }) {
  const { t } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  if (!instructions) return null;

  const verified = Boolean(instructions.verified);
  const isLocal = Boolean(instructions.is_local);

  async function verify() {
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const payload = await api.verifySite(siteId, "auto");
      setResult(payload);
      if (payload.verified && onVerified) onVerified(payload);
    } catch (err) {
      setError(err?.message || "Verification could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={dense ? "" : "border border-gray-200 bg-white"}>
      <div className={dense ? "" : "px-5 py-5 sm:px-6"}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="eyebrow">{t("verify_eyebrow")}</div>
            <div className="mt-1.5 flex items-center gap-3">
              <StatusDot verified={verified} isLocal={isLocal} />
              {isLocal ? (
                <span className="text-[10px] uppercase tracking-[0.14em] text-gray-400">
                  {t("verify_local_exempt")}
                </span>
              ) : null}
            </div>
          </div>
          {!verified ? (
            <Button size="sm" onClick={verify} loading={busy} disabled={isLocal}>
              {t("verify_button")}
            </Button>
          ) : null}
        </div>

        {verified ? (
          <p className="mt-3 whitespace-pre-line text-[11px] leading-relaxed text-gray-500">
            {isLocal
              ? t("verify_done_local")
              : t("verify_done", {
                  method: instructions.verification_method || t("verify_method_fallback"),
                })}
          </p>
        ) : (
          <>
            <p className="mt-3 whitespace-pre-line text-[11px] leading-relaxed text-gray-500">
              {t("verify_intro")}
            </p>

            {error ? (
              <div className="mt-4">
                <Alert onDismiss={() => setError("")}>{error}</Alert>
              </div>
            ) : null}

            {result ? (
              <div className="mt-4 space-y-3">
                <Alert tone={result.verified ? "notice" : "error"}>
                  {result.message}
                </Alert>
                {result.checks?.length ? (
                  <ul className="divide-y divide-gray-200 border border-gray-200">
                    {result.checks.map((check) => (
                      <li key={check.method} className="flex items-start gap-3 px-3 py-2 text-[11px]">
                        <span className="mt-1 inline-block h-1.5 w-1.5 shrink-0 rounded-full border border-black" />
                        <span className="min-w-0">
                          <span className="mr-2 font-semibold uppercase tracking-[0.14em] text-gray-500">
                            {check.method}
                          </span>
                          <span className="text-gray-700">{check.message}</span>
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ) : null}

            <div className="mt-5 grid gap-5 lg:grid-cols-2">
              <div className="border border-gray-200 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-[9px] font-semibold uppercase tracking-[0.18em] text-black">
                    {t("verify_dns_title")}
                  </span>
                  <CopyButton value={instructions.dns?.value || ""} label={t("verify_copy_value")} />
                </div>
                <dl className="mt-3 space-y-2 text-[11px]">
                  <div className="flex gap-2">
                    <dt className="w-10 shrink-0 uppercase tracking-[0.12em] text-gray-400">{t("verify_dns_type")}</dt>
                    <dd className="font-mono">{instructions.dns?.type || "TXT"}</dd>
                  </div>
                  <div className="flex gap-2">
                    <dt className="w-10 shrink-0 uppercase tracking-[0.12em] text-gray-400">{t("verify_dns_name")}</dt>
                    <dd className="break-all font-mono">{instructions.dns?.name}</dd>
                  </div>
                  <div className="flex gap-2">
                    <dt className="w-10 shrink-0 uppercase tracking-[0.12em] text-gray-400">{t("verify_dns_value")}</dt>
                    <dd className="break-all font-mono">{instructions.dns?.value}</dd>
                  </div>
                </dl>
                <p className="mt-3 text-[10px] leading-relaxed text-gray-500">{instructions.dns?.note}</p>
              </div>

              <div className="border border-gray-200 p-4">
                <div className="flex items-center justify-between">
                  <span className="text-[9px] font-semibold uppercase tracking-[0.18em] text-black">
                    {t("verify_file_title")}
                  </span>
                  <CopyButton value={instructions.file?.content || ""} label={t("verify_copy_token")} />
                </div>
                <div className="mt-3">
                  <CodeBlock code={instructions.file?.url || ""} label={t("verify_serve_at")} />
                </div>
                <p className="mt-2 whitespace-pre-line text-[10px] leading-relaxed text-gray-500">
                  {t("verify_file_note", {
                    path: instructions.file?.path || "",
                    note: instructions.file?.note || "",
                  })}
                </p>
              </div>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
