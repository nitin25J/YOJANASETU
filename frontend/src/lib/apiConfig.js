/**
 * Centralized API base URL configuration.
 * - In local dev: leave VITE_API_BASE_URL empty so Vite proxy routes /api & /health to http://127.0.0.1:8000.
 * - In production (Vercel): set VITE_API_BASE_URL to your deployed FastAPI backend origin
 *   (e.g. https://your-service.onrender.com) and redeploy.
 */
export const API_BASE_URL = String(import.meta.env.VITE_API_BASE_URL || "")
  .trim()
  .replace(/\/+$/, "");

export function apiUrl(path) {
  const normalizedPath = String(path || "").startsWith("/") ? path : `/${path}`;
  return `${API_BASE_URL}${normalizedPath}`;
}
