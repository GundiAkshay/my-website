import { useState } from "react";
import { CodeBlock, CopyButton } from "./ui";
import { useAuth } from "../lib/auth";
import { SEVERITY_LABEL, severityBar, severityWeight } from "../lib/format";

export default function FindingItem({ finding, defaultOpen = false, index }) {
  const { t } = useAuth();
  const [open, setOpen] = useState(defaultOpen);
  const [server, setServer] = useState("nginx");

  if (!finding) return null;
  const fix = server === "nginx" ? finding.fix_nginx : finding.fix_apache;

  return (
    <article className={`report-block border border-gray-200 bg-white ${severityBar(finding.severity)}`}>
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-start gap-4 px-4 py-4 text-left transition-colors hover:bg-gray-50 sm:px-5"
        aria-expanded={open}
      >
        <span className="mt-0.5 w-6 shrink-0 font-mono text-[10px] tabular-nums text-gray-400">
          {typeof index === "number" ? String(index + 1).padStart(2, "0") : ""}
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span className={`text-[13px] leading-snug text-black ${severityWeight(finding.severity)}`}>
              {finding.title}
            </span>
            <span className="text-[9px] font-semibold uppercase tracking-[0.16em] text-gray-500">
              {SEVERITY_LABEL[finding.severity] || finding.severity}
            </span>
          </span>
          <span className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] uppercase tracking-[0.12em] text-gray-400">
            <span>{finding.category}</span>
            <span aria-hidden="true">/</span>
            <span className="font-mono normal-case tracking-normal">{finding.check_id}</span>
            <span aria-hidden="true">/</span>
            <span>−{finding.weight} pts</span>
          </span>
        </span>
        <span className="mt-0.5 shrink-0 font-mono text-[11px] text-gray-400" aria-hidden="true">
          {open ? "−" : "+"}
        </span>
      </button>

      {open ? (
        <div className="border-t border-gray-200 px-4 pb-5 pt-4 sm:px-5">
          <p className="max-w-3xl text-[12px] leading-relaxed text-gray-700">{finding.description}</p>

          {finding.evidence ? (
            <div className="mt-4">
              <div className="mb-1.5 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">
                {t("finding_observed")}
              </div>
              <p className="break-words border border-gray-200 bg-gray-50 px-3 py-2 font-mono text-[11px] leading-relaxed text-gray-800">
                {finding.evidence}
              </p>
            </div>
          ) : null}

          <div className="mt-5 flex items-center gap-1 border-b border-gray-200">
            {["nginx", "apache"].map((name) => (
              <button
                key={name}
                type="button"
                onClick={() => setServer(name)}
                className={`-mb-px border-b px-3 pb-2 pt-1 text-[9px] font-semibold uppercase tracking-[0.18em] transition-colors ${
                  server === name
                    ? "border-black text-black"
                    : "border-transparent text-gray-400 hover:text-black"
                }`}
              >
                {name === "nginx" ? t("finding_nginx_tab") : t("finding_apache_tab")}
              </button>
            ))}
          </div>

          <div className="mt-3">
            {fix ? (
              <CodeBlock
                label={t("finding_remediation_label", { server })}
                code={fix}
                actions={<CopyButton value={fix} label={t("finding_copy_fix")} />}
              />
            ) : (
              <p className="border border-gray-200 bg-gray-50 px-3 py-2 text-[11px] text-gray-500">
                {t("finding_no_fix")}
              </p>
            )}
          </div>
        </div>
      ) : null}
    </article>
  );
}
