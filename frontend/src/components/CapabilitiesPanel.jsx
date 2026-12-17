import { useAuth } from "../lib/auth";

const SCAN_STEP_KEYS = [
  ["01", "capabilities_step1_title", "capabilities_step1_body"],
  ["02", "capabilities_step2_title", "capabilities_step2_body"],
  ["03", "capabilities_step3_title", "capabilities_step3_body"],
];

const CHECK_KEYS = [1, 2, 3, 4, 5, 6].map((number) => [
  `capabilities_check${number}_name`,
  `capabilities_check${number}_detail`,
]);

const STAT_KEYS = [1, 2, 3].map((number) => [
  `capabilities_stat${number}_value`,
  `capabilities_stat${number}_label`,
]);

export default function CapabilitiesPanel({ showLab = true } = {}) {
  const { appName, t } = useAuth();
  const steps = SCAN_STEP_KEYS.map(([index, titleKey, bodyKey]) => ({
    index,
    title: t(titleKey),
    body:
      index === "02" && !showLab
        ? t("capabilities_step2_body_restricted")
        : t(bodyKey),
  }));
  const checks = CHECK_KEYS.map(([nameKey, detailKey]) => [t(nameKey), t(detailKey)]);
  const stats = STAT_KEYS.map(([valueKey, labelKey]) => [t(valueKey), t(labelKey)]);

  return (
    <section className="bg-accent text-on-accent">
      <div className="mx-auto max-w-6xl px-5 py-12 sm:px-8 sm:py-16">
        <div className="flex flex-col gap-4 border-b border-on-accent/15 pb-8 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <div className="text-[10px] font-medium uppercase tracking-[0.32em] text-on-accent/50">
              {t("capabilities_eyebrow")}
            </div>
            <h2 className="display mt-3 max-w-xl text-3xl text-hero-heading sm:text-4xl">
              {t("capabilities_heading")}
            </h2>
          </div>
          <p className="max-w-sm text-[13px] leading-relaxed text-on-accent/60">
            {t("capabilities_intro", { app: appName || "WebSentinel" })}
          </p>
        </div>

        <div className="mt-10 grid gap-10 lg:grid-cols-3 lg:gap-0 lg:divide-x lg:divide-on-accent/15">
          <div className="lg:pr-10">
            <div className="text-[10px] font-semibold uppercase tracking-[0.24em] text-on-accent/50">
              {t("capabilities_how_title")}
            </div>
            <ol className="mt-6 space-y-6">
              {steps.map((step) => (
                <li key={step.index} className="flex gap-4">
                  <span className="w-7 shrink-0 border-t border-on-accent/40 pt-1 font-mono text-[10px] text-on-accent/50">
                    {step.index}
                  </span>
                  <div>
                    <h3 className="text-[13px] font-semibold tracking-tight text-hero-heading">
                      {step.title}
                    </h3>
                    <p className="mt-1 text-[12px] leading-relaxed text-on-accent/55">{step.body}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>

          <div className="lg:px-10">
            <div className="text-[10px] font-semibold uppercase tracking-[0.24em] text-on-accent/50">
              {t("capabilities_what_title")}
            </div>
            <ul className="mt-6 divide-y divide-on-accent/10">
              {checks.map(([name, detail], index) => (
                <li key={name || index} className="flex items-baseline gap-3 py-3 first:pt-0">
                  <span className="font-mono text-[10px] text-on-accent/40">{String(index + 1).padStart(2, "0")}</span>
                  <div className="flex flex-1 flex-wrap items-baseline justify-between gap-x-4">
                    <span className="text-[12px] font-medium text-on-accent">{name}</span>
                    <span className="text-[11px] text-on-accent/45">{detail}</span>
                  </div>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:pl-10">
            <div className="text-[10px] font-semibold uppercase tracking-[0.24em] text-on-accent/50">
              {t("capabilities_why_title")}
            </div>
            <p className="mt-6 whitespace-pre-line text-[13px] leading-relaxed text-on-accent/65">
              {t("capabilities_why_body")}
            </p>
            <div className="mt-7 grid grid-cols-3 border-t border-on-accent/15">
              {stats.map(([value, label], index) => (
                <div key={STAT_KEYS[index][0]} className="border-r border-on-accent/15 py-4 pr-3 last:border-r-0">
                  <div className="text-2xl font-light tabular-nums text-on-accent">{value}</div>
                  <div className="mt-1 text-[9px] uppercase tracking-[0.16em] text-on-accent/40">{label}</div>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-col gap-3 border-t border-on-accent/15 pt-5 text-[10px] uppercase tracking-[0.18em] text-on-accent/40 sm:flex-row sm:items-center sm:justify-between">
          {showLab ? (
            <>
              <span>{t("capabilities_footer_lab_text")}</span>
              <span className="font-mono normal-case tracking-normal text-on-accent/60">
                {t("capabilities_footer_lab_urls")}
              </span>
            </>
          ) : (
            <>
              <span>{t("capabilities_footer_public_text")}</span>
              <span className="font-mono normal-case tracking-normal text-on-accent/60">
                {t("capabilities_footer_public_note")}
              </span>
            </>
          )}
        </div>
      </div>
    </section>
  );
}
