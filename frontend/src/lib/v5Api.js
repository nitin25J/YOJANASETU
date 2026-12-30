import { api } from "./api";

export const v5Api = {
  listSchemes: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")
    ).toString();
    return api.get(`/api/v1/v5/schemes${qs ? `?${qs}` : ""}`);
  },
  getScheme: (schemeId) => api.get(`/api/v1/v5/schemes/${encodeURIComponent(schemeId)}`),
  getEligibility: (schemeId) => api.get(`/api/v1/v5/schemes/${encodeURIComponent(schemeId)}/eligibility`),
  getDocuments: (schemeId) => api.get(`/api/v1/v5/schemes/${encodeURIComponent(schemeId)}/documents`),
  getSchemeOverview: (schemeId) => api.get(`/api/v1/v5/schemes/${encodeURIComponent(schemeId)}`),
  getSchemeDocuments: (schemeId) => api.get(`/api/v1/v5/schemes/${encodeURIComponent(schemeId)}/documents`),
  getSchemeReadiness: (schemeId) => api.get(`/api/v1/v5/schemes/${encodeURIComponent(schemeId)}`),
  recommendSchemes: (profile) => api.post("/api/v1/schemes/recommendations", profile),
  evaluateEligibility: (payload) => api.post("/api/v1/eligibility/evaluate", payload),
};
