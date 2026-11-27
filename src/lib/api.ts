const DEFAULT_API_BASE_URL = "http://localhost:8001";

/** Central FastAPI origin. Override with `VITE_API_BASE_URL` in `.env`. */
export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL?.trim() || DEFAULT_API_BASE_URL
).replace(/\/$/, "");

export function apiUrl(path: string): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${API_BASE_URL}${normalizedPath}`;
}
