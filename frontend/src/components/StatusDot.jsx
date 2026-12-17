import { useAuth } from "../lib/auth";

export default function StatusDot({ verified, isLocal = false, showLabel = true }) {
  const { t } = useAuth();
  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap">
      <span
        className={`inline-block h-2 w-2 rounded-full ${
          verified ? "bg-accent" : "border border-black bg-white"
        }`}
        aria-hidden="true"
      />
      {showLabel ? (
        <span className={`text-[10px] uppercase tracking-[0.16em] ${verified ? "font-semibold text-black" : "text-gray-500"}`}>
          {verified ? t("status_verified") : t("status_pending")}
          {isLocal && verified ? <span className="ml-1 font-normal text-gray-400">{t("status_local_suffix")}</span> : null}
        </span>
      ) : null}
    </span>
  );
}
