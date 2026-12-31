import lgdGeography from "@geography";

export const OTHER_DISTRICT_OPTION = "Other / Not listed";

export const GEOGRAPHY_META = {
  dataset_version: lgdGeography.dataset_version,
  snapshot_date: lgdGeography.snapshot_date,
  downloaded_at: lgdGeography.downloaded_at,
  primary_source_url: lgdGeography.primary_source_url,
  total_states_and_uts: lgdGeography.total_states_and_uts,
  total_districts: lgdGeography.total_districts,
};

// Single source of truth derived directly from data/geography/india_lgd_districts.json
export const INDIAN_STATES = lgdGeography.states.map((s) => ({
  code: s.code,
  name: s.name,
  lgd_code: s.lgd_code,
  type: s.type,
}));

const DISTRICTS_BY_STATE = new Map(
  lgdGeography.states.map((s) => [s.code, s.districts]),
);

export function getDistrictsForState(stateCode) {
  if (!stateCode) return [];
  return DISTRICTS_BY_STATE.get(String(stateCode).trim().toUpperCase()) || [];
}

export function isListedDistrict(stateCode, districtName) {
  const target = String(districtName ?? "").trim().toLowerCase();
  if (!target) return false;
  return getDistrictsForState(stateCode).some((d) => d.name.toLowerCase() === target);
}

export function getStateName(code) {
  if (!code) return "";
  const match = INDIAN_STATES.find((s) => s.code === String(code).trim().toUpperCase());
  return match ? match.name : String(code);
}

export const OCCUPATION_OPTIONS = [
  "Farmer",
  "Student",
  "Salaried",
  "Self-employed",
  "Business",
  "Daily wage worker",
  "Construction worker",
  "Artisan",
  "Homemaker",
  "Researcher",
  "Retired",
  "Unemployed",
  "Other / Not listed",
];

export const GENDER_OPTIONS = [
  "Female",
  "Male",
  "Transgender",
  "Other / Not listed",
  "Prefer not to say",
];

export const MARITAL_STATUS_OPTIONS = [
  "Unmarried",
  "Married",
  "Widowed",
  "Divorced",
  "Separated",
  "Other / Not listed",
  "Prefer not to say",
];

export const EDUCATION_OPTIONS = [
  "No formal education",
  "Primary",
  "Secondary",
  "Higher Secondary",
  "Diploma / Vocational",
  "Undergraduate",
  "Postgraduate",
  "Doctorate",
  "Other / Not listed",
];

export const DISABILITY_OPTIONS = ["Yes", "No", "Prefer not to say"];

export const SCHEME_CATEGORIES = [
  "agriculture",
  "award",
  "education",
  "employment",
  "entrepreneurship",
  "health",
  "housing",
  "research",
  "social_welfare",
  "women_child",
];

export const VERIFICATION_LABELS = {
  VERIFIED: { label: "Verified", tone: "ok" },
  PARTIALLY_VERIFIED: { label: "Partially verified", tone: "teal" },
  NEEDS_REVIEW: { label: "Needs review", tone: "amber" },
  SOURCE_UNAVAILABLE: { label: "Source unavailable", tone: "neutral" },
  CONFLICT_FOUND: { label: "Conflict found", tone: "red" },
  UNKNOWN: { label: "Unknown", tone: "neutral" },
  ACTIVE: { label: "Active", tone: "ok" },
  INACTIVE: { label: "Inactive", tone: "red" },
  DISCONTINUED: { label: "Discontinued", tone: "red" },
  NOT_EVALUATED: { label: "Not evaluated", tone: "amber" },
  READY: { label: "Ready (self-reported)", tone: "ok" },
  PARTIAL: { label: "Partial readiness", tone: "amber" },
  UNAVAILABLE: { label: "Unavailable", tone: "neutral" },
  CATALOGUE_ONLY: { label: "Catalogue only", tone: "neutral" },
  UNKNOWN_NULL: { label: "Not yet available", tone: "amber" },
  UNKNOWN_UNRESEARCHED: { label: "Not yet available", tone: "amber" },
  VERIFIED_EMPTY: { label: "Confirmed none", tone: "ok" },
  POPULATED: { label: "Catalogued", tone: "teal" },
  VERIFIED_GRAPH: { label: "Verified order", tone: "ok" },
  INVALID_GRAPH: { label: "Invalid graph", tone: "red" },
};

export function formatCategory(cat) {
  if (!cat) return "";
  return cat
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" & ");
}

export function formatStateCode(code) {
  if (!code) return "Unknown";
  const match = INDIAN_STATES.find((s) => s.code === code);
  return match ? `${match.name} (${match.code})` : code;
}

export function isGenericMySchemeHome(url) {
  if (!url) return false;
  try {
    const u = new URL(url);
    return (
      (u.hostname === "www.myscheme.gov.in" || u.hostname === "myscheme.gov.in") &&
      (u.pathname === "/" || u.pathname === "")
    );
  } catch {
    return false;
  }
}
