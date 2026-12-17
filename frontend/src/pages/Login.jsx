import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { heroPhotoStyle } from "../lib/appearance";
import { useAuth } from "../lib/auth";
import { Alert, Button, Field, Spinner } from "../components/ui";

function Mark({ appName }) {
  return (
    <div className="flex items-center gap-3">
      <span className="h-7 w-7 bg-accent" aria-hidden="true" />
      <span className="text-[10px] font-extrabold uppercase tracking-[0.32em]">
        {appName || "WebSentinel"}
      </span>
    </div>
  );
}

const COPY_KEYS = {
  bootstrap: {
    eyebrow: "login_bootstrap_eyebrow",
    title: "login_bootstrap_title",
    detail: "login_bootstrap_detail",
    submit: "login_bootstrap_submit",
  },
  login: {
    eyebrow: "login_login_eyebrow",
    title: "login_login_title",
    detail: "login_login_detail",
    submit: "login_login_submit",
  },
  register: {
    eyebrow: "login_register_eyebrow",
    title: "login_register_title",
    detail: "login_register_detail",
    submit: "login_register_submit",
  },
};

const FEATURE_KEYS = [1, 2, 3, 4].map((number) => [
  `login_feature_${number}_term`,
  `login_feature_${number}_detail`,
]);

export default function Login() {
  const {
    hasUsers,
    user,
    login,
    bootstrap,
    register,
    appName,
    tagline,
    branding,
    version,
    registrationOpen,
    t,
  } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ fullName: "", email: "", password: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [service, setService] = useState(null);

  useEffect(() => {
    if (user) {
      const target = location.state?.from?.pathname || "/";
      navigate(target, { replace: true });
    }
  }, [user, navigate, location.state]);

  useEffect(() => {
    let cancelled = false;
    api
      .health()
      .then((payload) => {
        if (!cancelled) setService(payload);
      })
      .catch(() => {
        if (!cancelled) setService({ status: "unreachable" });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    setMode(hasUsers ? "login" : "bootstrap");
  }, [hasUsers]);

  function update(field) {
    return (event) => setForm((current) => ({ ...current, [field]: event.target.value }));
  }

  function switchMode(next) {
    setError("");
    setMode(next);
  }

  async function onSubmit(event) {
    event.preventDefault();
    setError("");
    if (mode !== "login" && form.password.length < 10) {
      setError(t("login_password_error"));
      return;
    }
    setBusy(true);
    try {
      if (mode === "bootstrap") {
        await bootstrap({
          email: form.email.trim(),
          password: form.password,
          fullName: form.fullName.trim(),
        });
      } else if (mode === "register") {
        await register({
          email: form.email.trim(),
          password: form.password,
          fullName: form.fullName.trim(),
        });
      } else {
        await login(form.email.trim(), form.password);
      }
      navigate(location.state?.from?.pathname || "/", { replace: true });
    } catch (err) {
      setError(err?.message || "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  }

  const copyKeys = COPY_KEYS[mode] || COPY_KEYS.login;
  const copy = {
    eyebrow: t(copyKeys.eyebrow),
    title: t(copyKeys.title),
    detail: t(copyKeys.detail),
    submit: t(copyKeys.submit),
  };
  const features = FEATURE_KEYS.map(([term, detail]) => [t(term), t(detail)]);
  const bootstrapMode = mode === "bootstrap";
  const newAccount = mode !== "login";
  const heroHeading = branding.hero_heading || "Measure the posture.\nProve the fix.";
  const heroSubheading = branding.hero_subheading || "";

  return (
    <div className="mx-auto grid min-h-[calc(100vh-9rem)] max-w-6xl gap-0 px-5 py-10 sm:px-8 lg:grid-cols-[1.05fr_0.95fr] lg:py-16">
      <section
        className="flex flex-col justify-between border border-gray-200 bg-accent px-8 py-10 text-on-accent sm:px-12 sm:py-14"
        style={heroPhotoStyle(branding.login_background_url)}
      >
        <div>
          <div className="text-[10px] font-medium uppercase tracking-[0.32em] text-on-accent/50">
            {tagline || "Website security posture scanner"}
          </div>
          <h1 className="display mt-6 max-w-md whitespace-pre-line text-4xl leading-[1.03] text-hero-heading sm:text-5xl">
            {heroHeading}
          </h1>
          {heroSubheading ? (
            <p className="mt-6 max-w-sm whitespace-pre-line text-[13px] leading-relaxed text-on-accent/60">
              {heroSubheading}
            </p>
          ) : null}
        </div>

        <dl className="mt-12 grid grid-cols-2 gap-x-8 gap-y-6 border-t border-on-accent/15 pt-8">
          {features.map(([term, detail], index) => (
            <div key={FEATURE_KEYS[index][0]}>
              <dt className="text-[9px] font-semibold uppercase tracking-[0.2em] text-on-accent/50">{term}</dt>
              <dd className="mt-1.5 text-[11px] leading-relaxed text-on-accent/65">{detail}</dd>
            </div>
          ))}
        </dl>

        <div className="mt-12 flex items-center justify-between border-t border-on-accent/15 pt-5 text-[9px] uppercase tracking-[0.2em] text-on-accent/40">
          <span>{appName || "WebSentinel"} {version ? `v${version}` : ""}</span>
          <span className="flex items-center gap-2">
            <span
              className={`inline-block h-1.5 w-1.5 rounded-full ${
                service?.status === "ok" ? "bg-on-accent" : "border border-on-accent/60"
              }`}
              aria-hidden="true"
            />
            {service?.status === "ok"
              ? t("login_api_online")
              : service
              ? t("login_api_unreachable")
              : t("login_api_checking")}
          </span>
        </div>
      </section>

      <section className="flex flex-col justify-center border border-l-0 border-gray-200 bg-white px-8 py-10 sm:px-12 sm:py-14">
        <div className="mx-auto w-full max-w-sm">
          <div className="lg:hidden">
            <Mark appName={appName} />
          </div>
          <div className="eyebrow mt-8 lg:mt-0">{copy.eyebrow}</div>
          <h2 className="display mt-2 text-3xl">{copy.title}</h2>
          <p className="mt-2 text-[12px] leading-relaxed text-gray-500">{copy.detail}</p>

          <form onSubmit={onSubmit} className="mt-8 space-y-5">
            {error ? <Alert onDismiss={() => setError("")}>{error}</Alert> : null}

            {newAccount ? (
              <Field label={t("login_field_full_name")}>
                <input
                  className="input"
                  type="text"
                  autoComplete="name"
                  value={form.fullName}
                  onChange={update("fullName")}
                  placeholder={t("login_field_full_name_placeholder")}
                  maxLength={120}
                />
              </Field>
            ) : null}

            <Field label={t("login_field_email")}>
              <input
                className="input"
                type="email"
                autoComplete="username"
                value={form.email}
                onChange={update("email")}
                placeholder={t("login_field_email_placeholder")}
                required
              />
            </Field>

            <Field
              label={t("login_field_password")}
              hint={newAccount ? t("login_field_password_hint") : undefined}
            >
              <input
                className="input"
                type="password"
                autoComplete={newAccount ? "new-password" : "current-password"}
                value={form.password}
                onChange={update("password")}
                placeholder={
                  newAccount
                    ? t("login_field_password_placeholder_new")
                    : t("login_field_password_placeholder")
                }
                required
              />
            </Field>

            <Button type="submit" loading={busy} className="w-full">
              {copy.submit}
            </Button>
          </form>

          <div className="mt-8 border-t border-gray-200 pt-5 text-[11px] leading-relaxed text-gray-500">
            {bootstrapMode ? (
              <p>
                {t("login_bootstrap_alt")}{" "}
                <button
                  type="button"
                  onClick={() => switchMode("login")}
                  className="font-medium text-black underline underline-offset-4"
                >
                  {t("login_bootstrap_alt_action")}
                </button>
                .
              </p>
            ) : mode === "login" ? (
              <p>
                {registrationOpen ? (
                  <>
                    {t("login_login_alt")}{" "}
                    <button
                      type="button"
                      onClick={() => switchMode("register")}
                      className="font-medium text-black underline underline-offset-4"
                    >
                      {t("login_login_alt_action")}
                    </button>
                    . {t("login_login_alt_note")}
                  </>
                ) : (
                  t("login_registration_closed")
                )}
              </p>
            ) : (
              <p>
                {t("login_register_alt")}{" "}
                <button
                  type="button"
                  onClick={() => switchMode("login")}
                  className="font-medium text-black underline underline-offset-4"
                >
                  {t("login_register_alt_action")}
                </button>
                .
              </p>
            )}
          </div>

          <div className="mt-6 flex items-center justify-between text-[9px] uppercase tracking-[0.18em] text-gray-400">
            <Link to="/" className="hover:text-black">
              {t("login_footer_overview")}
            </Link>
            <span>{appName || "WebSentinel"} {version ? `v${version}` : ""}</span>
          </div>
        </div>
      </section>
    </div>
  );
}
