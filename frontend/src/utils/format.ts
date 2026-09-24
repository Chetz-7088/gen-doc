export function repoDisplayName(url: string): string {
  const cleaned = url.replace(/\.git$/, "").replace(/\/+$/, "");

  const match = cleaned.match(/([^/:]+)\/([^/]+)$/);

  if (match) {
    return `${match[1]}/${match[2]}`;
  }

  return cleaned;
}

export function repoHost(url: string): string {
  try {
    return new URL(url).hostname;
  } catch {
    return "";
  }
}

export function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function fileName(path: string): string {
  return path.split("/").pop() || path;
}

export function shortId(id: string): string {
  return id.slice(-6).toUpperCase();
}