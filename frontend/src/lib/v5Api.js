/**
 * Dedicated V5 FastAPI client for YOJANASETU Scheme Discovery & Overview.
 * Exclusively queries /api/v1/v5/schemes* (zero V4.1 mixing).
 * Never fabricates responses, never evaluates eligibility, and never leaks
 * backend technical diagnostics to citizens.
 */

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export class V5ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = "V5ApiError";
    this.status = status;
  }
}

async function requestV5(path) {
  const url = `${API_BASE}${path}`;
  let response;
  try {
    response = await fetch(url, {
      headers: { Accept: "application/json" },
    });
  } catch {
    throw new V5ApiError(
      "Unable to load scheme information right now. Please check your connection and try again.",
      0,
    );
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    if (response.status === 404) {
      throw new V5ApiError("The requested scheme could not be found.", 404);
    }
    throw new V5ApiError(
      "Unable to load scheme information right now. Please try again shortly.",
      response.status,
    );
  }
  return data;
}

export const v5Api = {
  listSchemes(params = {}) {
    const qs = new URLSearchParams();
    for (const key of [
      "search",
      "level",
      "state",
      "category",
      "verification",
      "page",
      "page_size",
    ]) {
      const val = params[key];
      if (val !== undefined && val !== null && String(val).trim() !== "") {
        qs.set(key, String(val).trim());
      }
    }
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return requestV5(`/api/v1/v5/schemes${suffix}`);
  },

  getScheme(schemeId) {
    return requestV5(`/api/v1/v5/schemes/${encodeURIComponent(schemeId)}`);
  },

  getEligibility(schemeId) {
    return requestV5(
      `/api/v1/v5/schemes/${encodeURIComponent(schemeId)}/eligibility`,
    );
  },

  getDocuments(schemeId) {
    return requestV5(
      `/api/v1/v5/schemes/${encodeURIComponent(schemeId)}/documents`,
    );
  },
};
