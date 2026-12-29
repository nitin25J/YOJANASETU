/**
 * Real FastAPI client for YOJANASETU.
 * Never fabricates API responses, never calculates eligibility locally,
 * and never holds database credentials.
 */

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status = 0, payload = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.payload = payload;
  }
}

async function request(path, options = {}) {
  const url = `${API_BASE}${path}`;
  let response;
  try {
    response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch {
    throw new ApiError(
      "Unable to reach the YOJANASETU backend service. Please verify the API server is running.",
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
    const detail =
      (data && (data.detail || data.message)) ||
      `Request failed with status ${response.status}.`;
    throw new ApiError(detail, response.status, data);
  }
  return data;
}

export const api = {
  health() {
    return request("/health");
  },

  validateProfile(profile) {
    return request("/api/v1/profile/validate", {
      method: "POST",
      body: JSON.stringify(profile),
    });
  },

  listSchemes(params = {}) {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && String(val).trim() !== "") {
        qs.set(key, String(val).trim());
      }
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return request(`/api/v1/schemes${suffix}`);
  },

  getScheme(schemeId) {
    return request(`/api/v1/schemes/${encodeURIComponent(schemeId)}`);
  },

  getRecommendations(profile) {
    return request("/api/v1/schemes/recommendations", {
      method: "POST",
      body: JSON.stringify(profile),
    });
  },

  evaluateEligibility(schemeId, citizenProfile) {
    return request("/api/v1/eligibility/evaluate", {
      method: "POST",
      body: JSON.stringify({
        scheme_id: schemeId,
        citizen_profile: citizenProfile,
      }),
    });
  },

  getFollowUps(schemeId, citizenProfile, additionalAnswers = {}) {
    return request("/api/v1/eligibility/follow-ups", {
      method: "POST",
      body: JSON.stringify({
        scheme_id: schemeId,
        citizen_profile: citizenProfile,
        additional_answers: additionalAnswers,
      }),
    });
  },

  getSchemeDocuments(schemeId) {
    return request(`/api/v1/schemes/${encodeURIComponent(schemeId)}/documents`);
  },

  checkReadiness(schemeId, citizenProfile, documentStatuses = {}, followupAnswers = {}) {
    return request("/api/v1/readiness/check", {
      method: "POST",
      body: JSON.stringify({
        scheme_id: schemeId,
        citizen_profile: citizenProfile,
        document_statuses: documentStatuses,
        followup_answers: followupAnswers,
      }),
    });
  },
};
