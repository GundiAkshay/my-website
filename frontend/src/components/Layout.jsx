import { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";

function NavItem({ to, children }) {
  return (
    <NavLink
      to={to}
      end={to === "/"}
      className={({ isActive }) => `navlink ${isActive ? "navlink-active" : ""}`}
    >
      {children}
    </NavLink>
  );
}

export default function Layout({ children }) {
  const { user, logout, appName, branding, version, isAdmin, t } = useAuth();
  const location = useLocation();
  const [mailhogUrl, setMailhogUrl] = useState("");

  useEffect(() => {
    let cancelled = false;
    api
      .systemStatus()
      .then((payload) => {
        if (!cancelled) setMailhogUrl(payload?.mailhog_url || "");
      })
      .catch(() => {
        /* Optional convenience link; hide it when status is unavailable. */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="flex min-h-screen flex-col">
      <header className="print-hidden sticky top-0 z-20 border-b border-gray-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-6 px-5 py-4 sm:px-8">
          <Link to="/" className="group flex items-center gap-3">
            <span className="h-6 w-6 bg-accent" aria-hidden="true" />
            <span className="text-[11px] font-extrabold uppercase tracking-[0.32em] text-black">
              {appName || "WebSentinel"}
            </span>
          </Link>

          {user ? (
            <nav className="hidden items-center gap-8 md:flex" aria-label="Primary">
              <NavItem to="/">{t("nav_dashboard")}</NavItem>
              <NavItem to="/sites/new">{t("nav_add_site")}</NavItem>
              <NavItem to="/lab">{t("nav_lab")}</NavItem>
              {isAdmin ? <NavItem to="/admin">{t("nav_admin")}</NavItem> : null}
            </nav>
          ) : null}

          <div className="flex items-center gap-4">
            {user ? (
              <>
                <span className="hidden max-w-[180px] truncate text-[11px] text-gray-500 sm:block">
                  {user.email}
                </span>
                {isAdmin ? (
                  <span className="tag" title="Workspace administrator">
                    {t("nav_role_admin")}
                  </span>
                ) : (
                  <span className="tag" title="Scanner operator">
                    {t("nav_role_scanner")}
                  </span>
                )}
                <button type="button" onClick={logout} className="navlink">
                  {t("nav_sign_out")}
                </button>
              </>
            ) : (
              <Link to="/login" className="navlink">
                {t("nav_sign_in")}
              </Link>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>

      <footer className="print-hidden border-t border-gray-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-5 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-[10px] uppercase tracking-[0.18em] text-gray-500">
            <span className="font-semibold text-black">{appName || "WebSentinel"} {version ? `v${version}` : ""}</span>
            <span className="hidden h-3 w-px bg-gray-300 sm:block" />
            <span>{branding.footer_note || "Ownership-gated scanning"}</span>
          </div>
          <div className="flex flex-wrap items-center gap-4 text-[10px] uppercase tracking-[0.18em] text-gray-500">
            {isAdmin ? (
              <Link to="/admin" className="hover:text-black">
                {t("nav_admin")}
              </Link>
            ) : null}
            {mailhogUrl ? (
              <a href={mailhogUrl} className="hover:text-black" target="_blank" rel="noreferrer">
                {t("footer_mailhog")}
              </a>
            ) : null}
            <span className="text-gray-400">
              {location.pathname === "/"
                ? t("footer_overview")
                : t("footer_workspace")}
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}
