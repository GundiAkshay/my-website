/** Administrator-controlled appearance: colour grading and background photos.
 *
 * The admin picks five colours (accent, page background, card surface, text and
 * an optional heading colour). applyAppearance() turns them into CSS custom
 * properties on <html>; Tailwind colours, component classes and the chart
 * palette all read those variables, so every screen re-grades without a reload.
 * An empty heading colour means "automatic": headings follow the text colour
 * on the page and the on-accent colour over the accent. Photos are validated
 * here too: only https URLs or base64 raster data URLs ever reach a CSS url().
 */

export const APPEARANCE_DEFAULTS = {
  login_background_url: "",
  app_background_url: "",
  color_accent: "#000000",
  color_background: "#ffffff",
  color_surface: "#ffffff",
  color_text: "#000000",
  color_heading: "",
};

const HEX6 = /^#[0-9a-fA-F]{6}$/;
const HEX3 = /^#[0-9a-fA-F]{3}$/;
const DATA_IMAGE = /^data:image\/(?:png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/]+={0,2}$/;
const IMAGE_URL = /^https?:\/\/[^\s"'()\\<>]+$/;

/** Relative ink weight per grey step, tuned to reproduce Tailwind's neutral ramp. */
const GRAY_STEPS = {
  50: 0.02,
  100: 0.04,
  200: 0.1,
  300: 0.17,
  400: 0.36,
  500: 0.55,
  600: 0.68,
  700: 0.75,
  800: 0.85,
  900: 0.91,
  950: 0.96,
};

export function normalizeHex(value, fallback = "#000000") {
  const raw = String(value ?? "").trim();
  if (HEX6.test(raw)) return raw.toLowerCase();
  if (HEX3.test(raw)) {
    return `#${raw
      .slice(1)
      .split("")
      .map((character) => character + character)
      .join("")}`.toLowerCase();
  }
  return fallback;
}

/** Normalise an optional hex colour; returns "" when empty or invalid. */
export function normalizeOptionalHex(value) {
  const raw = String(value ?? "").trim();
  if (!raw) return "";
  if (HEX6.test(raw)) return raw.toLowerCase();
  if (HEX3.test(raw)) {
    return `#${raw
      .slice(1)
      .split("")
      .map((character) => character + character)
      .join("")}`.toLowerCase();
  }
  return "";
}

export function hexToRgb(hex) {
  const normalized = normalizeHex(hex);
  return [
    parseInt(normalized.slice(1, 3), 16),
    parseInt(normalized.slice(3, 5), 16),
    parseInt(normalized.slice(5, 7), 16),
  ];
}

function rgbString(rgb) {
  return rgb.map((channel) => Math.round(Math.max(0, Math.min(255, channel)))).join(" ");
}

function mix(first, second, weight) {
  return [
    first[0] + (second[0] - first[0]) * weight,
    first[1] + (second[1] - first[1]) * weight,
    first[2] + (second[2] - first[2]) * weight,
  ];
}

function luminance(rgb) {
  const linear = rgb.map((channel) => {
    const value = channel / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
}

/** Readable foreground colour for text sitting on the accent colour. */
export function accentForeground(accentHex) {
  return luminance(hexToRgb(normalizeHex(accentHex, "#000000"))) < 0.42 ? "#ffffff" : "#0a0a0a";
}

/** Only https image URLs and base64 raster data URLs are ever rendered. */
export function safeImageValue(value) {
  const raw = String(value ?? "").trim();
  if (!raw) return "";
  if (raw.startsWith("data:")) {
    return raw.length <= 1_200_000 && DATA_IMAGE.test(raw) ? raw : "";
  }
  return raw.length <= 2000 && IMAGE_URL.test(raw) ? raw : "";
}

function cssUrl(value) {
  return value.replace(/["\\]/g, "\\$&");
}

/** Background-photo style for the sign-in hero panel (overlaid with accent). */
export function heroPhotoStyle(value) {
  const url = safeImageValue(value);
  if (!url) return undefined;
  return {
    backgroundImage: `linear-gradient(rgb(var(--ws-accent-rgb) / 0.72), rgb(var(--ws-accent-rgb) / 0.9)), url("${cssUrl(url)}")`,
    backgroundSize: "cover",
    backgroundPosition: "center",
    backgroundRepeat: "no-repeat",
  };
}

/** Preview tile style for the admin photo picker. */
export function photoPreviewStyle(value) {
  const url = safeImageValue(value);
  if (!url) return undefined;
  return { backgroundImage: `url("${cssUrl(url)}")` };
}

/** Apply the colour grade and workspace backdrop to the document. */
export function applyAppearance(branding = {}) {
  if (typeof document === "undefined") return;
  const root = document.documentElement;
  const accent = hexToRgb(normalizeHex(branding.color_accent, "#000000"));
  const canvas = hexToRgb(normalizeHex(branding.color_background, "#ffffff"));
  const surface = hexToRgb(normalizeHex(branding.color_surface, "#ffffff"));
  const ink = hexToRgb(normalizeHex(branding.color_text, "#000000"));
  const headingHex = normalizeOptionalHex(branding.color_heading);

  const accentDark = luminance(accent) < 0.42;
  const onAccent = accentDark ? [255, 255, 255] : [10, 10, 10];
  const heading = headingHex ? hexToRgb(headingHex) : ink;
  const heroHeading = headingHex ? hexToRgb(headingHex) : onAccent;
  const accentHover = accentDark
    ? mix(accent, [255, 255, 255], 0.16)
    : mix(accent, [0, 0, 0], 0.14);

  const vars = {
    "--ws-accent": `rgb(${rgbString(accent)})`,
    "--ws-accent-rgb": rgbString(accent),
    "--ws-accent-hover": `rgb(${rgbString(accentHover)})`,
    "--ws-accent-hover-rgb": rgbString(accentHover),
    "--ws-on-accent": `rgb(${rgbString(onAccent)})`,
    "--ws-on-accent-rgb": rgbString(onAccent),
    "--ws-canvas": `rgb(${rgbString(canvas)})`,
    "--ws-canvas-rgb": rgbString(canvas),
    "--ws-surface": `rgb(${rgbString(surface)})`,
    "--ws-surface-rgb": rgbString(surface),
    "--ws-ink": `rgb(${rgbString(ink)})`,
    "--ws-ink-rgb": rgbString(ink),
    "--ws-heading": `rgb(${rgbString(heading)})`,
    "--ws-heading-rgb": rgbString(heading),
    "--ws-hero-heading": `rgb(${rgbString(heroHeading)})`,
    "--ws-hero-heading-rgb": rgbString(heroHeading),
  };
  for (const [step, weight] of Object.entries(GRAY_STEPS)) {
    vars[`--ws-gray-${step}-rgb`] = rgbString(mix(surface, ink, weight));
  }
  vars["--ws-line-rgb"] = vars["--ws-gray-200-rgb"];
  vars["--ws-muted-rgb"] = vars["--ws-gray-500-rgb"];
  for (const [name, value] of Object.entries(vars)) {
    root.style.setProperty(name, value);
  }

  const body = document.body;
  if (!body) return;
  const backdrop = safeImageValue(branding.app_background_url);
  if (backdrop) {
    body.style.backgroundImage = `linear-gradient(rgb(var(--ws-canvas-rgb) / 0.86), rgb(var(--ws-canvas-rgb) / 0.86)), url("${cssUrl(backdrop)}")`;
    body.style.backgroundAttachment = "fixed";
    body.style.backgroundSize = "cover";
    body.style.backgroundPosition = "center";
    body.style.backgroundRepeat = "no-repeat";
  } else {
    body.style.backgroundImage = "";
    body.style.backgroundAttachment = "";
    body.style.backgroundSize = "";
    body.style.backgroundPosition = "";
    body.style.backgroundRepeat = "";
  }
}
