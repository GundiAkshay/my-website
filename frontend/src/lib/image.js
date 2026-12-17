/** Client-side image shrinking for administrator background photos.
 *
 * The backend stores background photos inside the workspace branding, so an
 * upload is downscaled and re-encoded in the browser until its data URL fits
 * comfortably inside the API payload limits.
 */

const MAX_DATA_URL_CHARS = 1_100_000;
const MAX_FILE_BYTES = 20 * 1024 * 1024;

function loadImage(file) {
  return new Promise((resolve, reject) => {
    const objectUrl = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      URL.revokeObjectURL(objectUrl);
      resolve(image);
    };
    image.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      reject(new Error("That image could not be read. Try a JPEG, PNG or WebP photo."));
    };
    image.src = objectUrl;
  });
}

export async function compressImageFile(file, options = {}) {
  if (!file || !String(file.type || "").startsWith("image/")) {
    throw new Error("Choose an image file (JPEG, PNG, WebP or GIF).");
  }
  if (file.size > MAX_FILE_BYTES) {
    throw new Error(
      "That image is larger than 20 MB. Choose a smaller photo or paste a hosted image URL."
    );
  }
  const maxChars = options.maxChars ?? MAX_DATA_URL_CHARS;
  const image = await loadImage(file);
  const width = image.naturalWidth || image.width;
  const height = image.naturalHeight || image.height;
  if (!width || !height) {
    throw new Error("That image has no readable dimensions.");
  }
  const canvas = document.createElement("canvas");
  const context = canvas.getContext("2d");
  if (!context) {
    throw new Error("This browser cannot prepare images for upload.");
  }
  let maxWidth = options.maxWidth ?? 1920;
  let maxHeight = options.maxHeight ?? 1440;
  let quality = options.quality ?? 0.8;

  for (let attempt = 0; attempt < 10; attempt += 1) {
    const scale = Math.min(1, maxWidth / width, maxHeight / height);
    canvas.width = Math.max(1, Math.round(width * scale));
    canvas.height = Math.max(1, Math.round(height * scale));
    // JPEG has no alpha channel; flatten transparency onto white first.
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    const dataUrl = canvas.toDataURL("image/jpeg", quality);
    if (dataUrl.length <= maxChars) return dataUrl;
    if (quality > 0.5) {
      quality = Math.max(0.5, quality - 0.1);
    } else {
      maxWidth = Math.round(maxWidth * 0.8);
      maxHeight = Math.round(maxHeight * 0.8);
      quality = 0.72;
    }
  }
  throw new Error(
    "That photo is too detailed to store. Choose a smaller image or paste a hosted image URL."
  );
}
