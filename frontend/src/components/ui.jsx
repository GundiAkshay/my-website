import { useState } from "react";
import { useAuth } from "../lib/auth";

export function Spinner({ className = "" }) {
  return (
    <span
      className={`inline-block h-3.5 w-3.5 animate-spin border border-gray-400 border-t-accent ${className}`}
      aria-hidden="true"
    />
  );
}

export function Button({
  children,
  variant = "solid",
  size = "md",
  loading = false,
  className = "",
  type = "button",
  ...props
}) {
  const variants = {
    solid: "btn",
    ghost: "btn btn-ghost",
    quiet: "btn btn-quiet",
  };
  return (
    <button
      type={type}
      className={`${variants[variant] || variants.solid} ${size === "sm" ? "btn-sm" : ""} ${className}`}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading ? <Spinner /> : null}
      {children}
    </button>
  );
}

export function Field({ label, hint, error, children }) {
  return (
    <label className="block">
      {label ? <span className="field-label">{label}</span> : null}
      {children}
      {hint ? <span className="mt-2 block text-[11px] leading-relaxed text-gray-500">{hint}</span> : null}
      {error ? <span className="mt-1 block text-[11px] font-medium">{error}</span> : null}
    </label>
  );
}

export function Alert({ tone = "error", children, onDismiss }) {
  const { t } = useAuth();
  const tones = {
    error: "border-black bg-white",
    notice: "border-gray-300 bg-gray-50",
    dark: "border-accent bg-accent text-on-accent",
  };
  return (
    <div className={`flex items-start justify-between gap-4 border px-4 py-3 ${tones[tone] || tones.error}`}>
      <div className="text-[12px] leading-relaxed">{children}</div>
      {onDismiss ? (
        <button
          type="button"
          onClick={onDismiss}
          className="shrink-0 text-[10px] uppercase tracking-widest opacity-60 hover:opacity-100"
          aria-label={t("ui_dismiss")}
        >
          {t("ui_dismiss")}
        </button>
      ) : null}
    </div>
  );
}

export function CopyButton({ value, label, className = "" }) {
  const { t } = useAuth();
  const [state, setState] = useState("idle");
  const idleLabel = label ?? t("ui_copy_default");

  async function copy() {
    try {
      await navigator.clipboard.writeText(value || "");
      setState("copied");
    } catch {
      setState("failed");
    }
    window.setTimeout(() => setState("idle"), 1600);
  }

  return (
    <button
      type="button"
      onClick={copy}
      className={`border border-gray-300 bg-white px-2 py-1 text-[9px] font-medium uppercase tracking-[0.14em] text-gray-600 transition-colors hover:border-black hover:text-black ${className}`}
    >
      {state === "copied"
        ? t("ui_copy_copied")
        : state === "failed"
        ? t("ui_copy_failed")
        : idleLabel}
    </button>
  );
}

export function CodeBlock({ code, label, actions }) {
  return (
    <div className="min-w-0">
      {(label || actions) && (
        <div className="mb-2 flex items-center justify-between gap-2">
          <span className="text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-500">{label}</span>
          <div className="flex items-center gap-2">{actions}</div>
        </div>
      )}
      <pre className="code">{code}</pre>
    </div>
  );
}

export function EmptyState({ eyebrow, title, children, action }) {
  return (
    <div className="border border-gray-200 bg-white px-8 py-14 text-center">
      {eyebrow ? <div className="eyebrow mb-3">{eyebrow}</div> : null}
      <h2 className="display text-2xl">{title}</h2>
      {children ? <div className="mx-auto mt-3 max-w-lg text-sm leading-relaxed text-gray-600">{children}</div> : null}
      {action ? <div className="mt-6 flex flex-wrap items-center justify-center gap-3">{action}</div> : null}
    </div>
  );
}

export function Stat({ label, value, hint, emphasis = false }) {
  return (
    <div className="border border-gray-200 bg-white px-5 py-4">
      <div className="eyebrow">{label}</div>
      <div className={`mt-2 tabular-nums ${emphasis ? "text-3xl font-semibold" : "text-3xl font-light"} tracking-tight`}>
        {value}
      </div>
      {hint ? <div className="mt-1 text-[11px] text-gray-500">{hint}</div> : null}
    </div>
  );
}
