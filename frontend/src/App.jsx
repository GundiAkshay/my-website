import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./lib/auth";
import Layout from "./components/Layout";
import { Button, Spinner } from "./components/ui";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import AddSite from "./pages/AddSite";
import SiteDetail from "./pages/SiteDetail";
import Report from "./pages/Report";
import Lab from "./pages/Lab";
import Admin from "./pages/Admin";

function Splash({ label }) {
  const { t } = useAuth();
  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas">
      <div className="flex flex-col items-center gap-4">
        <span className="h-8 w-8 bg-accent" aria-hidden="true" />
        <div className="flex items-center gap-2 text-[10px] uppercase tracking-[0.22em] text-gray-500">
          <Spinner /> {label ?? t("shell_loading")}
        </div>
      </div>
    </div>
  );
}

function Protected({ children }) {
  const { loading, user } = useAuth();
  const location = useLocation();

  if (loading) return <Splash />;
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Layout>{children}</Layout>;
}

function NotFound() {
  const { t } = useAuth();
  return (
    <Layout>
      <div className="mx-auto max-w-3xl px-5 py-24 text-center sm:px-8">
        <div className="eyebrow">{t("not_found_eyebrow")}</div>
        <h1 className="display mt-3 text-4xl sm:text-5xl">{t("not_found_title")}</h1>
        <p className="mx-auto mt-3 max-w-md text-[13px] leading-relaxed text-gray-600">
          {t("not_found_body")}
        </p>
        <div className="mt-7 flex justify-center">
          <Link to="/">
            <Button>{t("not_found_action")}</Button>
          </Link>
        </div>
      </div>
    </Layout>
  );
}

export default function App() {
  const { loading } = useAuth();
  if (loading) return <Splash />;

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <Protected>
            <Dashboard />
          </Protected>
        }
      />
      <Route
        path="/sites/new"
        element={
          <Protected>
            <AddSite />
          </Protected>
        }
      />
      <Route
        path="/sites/:siteId"
        element={
          <Protected>
            <SiteDetail />
          </Protected>
        }
      />
      <Route
        path="/report/:scanId"
        element={
          <Protected>
            <Report />
          </Protected>
        }
      />
      <Route
        path="/lab"
        element={
          <Protected>
            <Lab />
          </Protected>
        }
      />
      <Route
        path="/admin"
        element={
          <Protected>
            <Admin />
          </Protected>
        }
      />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
