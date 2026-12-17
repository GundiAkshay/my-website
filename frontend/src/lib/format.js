export const SEVERITY_ORDER = { critical: 5, high: 4, medium: 3, low: 2, info: 1 };

export const SEVERITY_LABEL = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
  info: "Info",
};

/** Severity is communicated with weight and rules only — never colour. */
export function severityWeight(severity) {
  switch (severity) {
    case "critical":
      return "font-bold";
    case "high":
      return "font-semibold";
    case "medium":
      return "font-medium";
    case "low":
      return "font-normal";
    default:
      return "font-normal text-gray-500";
  }
}

export function severityBar(severity) {
  switch (severity) {
    case "critical":
      return "border-l-4 border-black";
    case "high":
      return "border-l-2 border-black";
    case "medium":
      return "border-l border-gray-500";
    default:
      return "border-l border-gray-300";
  }
}

export function sortBySeverity(findings) {
  return [...findings].sort(
    (a, b) =>
      (SEVERITY_ORDER[b.severity] || 0) - (SEVERITY_ORDER[a.severity] || 0) ||
      (b.weight || 0) - (a.weight || 0)
  );
}

export function formatDate(value, { withTime = true } = {}) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  const options = { year: "numeric", month: "short", day: "2-digit" };
  if (withTime) {
    options.hour = "2-digit";
    options.minute = "2-digit";
  }
  return date.toLocaleString(undefined, options);
}

export function formatDay(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleDateString(undefined, { month: "short", day: "2-digit" });
}

export function timeAgo(value) {
  if (!value) return "never";
  const date = new Date(value);
  const seconds = Math.floor((Date.now() - date.getTime()) / 1000);
  if (Number.isNaN(seconds)) return "never";
  if (seconds < 45) return "just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;
  return formatDate(value, { withTime: false });
}

export function hostnameOf(url) {
  try {
    return new URL(url).hostname;
  } catch {
    return url;
  }
}

/** Prefer the browser-facing address of a target over its scan address. */
export function displayHostname(site) {
  if (!site) return "";
  return hostnameOf(site.display_url || site.url || site.hostname);
}

export function scoreWord(score) {
  if (score === null || score === undefined) return "Not scanned";
  if (score >= 90) return "Strong";
  if (score >= 80) return "Acceptable";
  if (score >= 70) return "Needs work";
  if (score >= 60) return "Weak";
  return "Critical";
}

export function scoreDelta(latest, previous) {
  if (latest === null || latest === undefined || previous === null || previous === undefined) {
    return null;
  }
  return latest - previous;
}
