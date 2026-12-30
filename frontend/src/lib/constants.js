import geography from "@geography";

export const VERIFICATION_LABELS = {
  VERIFIED_MATCH: { label: "Verified match", tone: "positive" },
  VERIFIED: { label: "Verified", tone: "positive" },
  PARTIALLY_VERIFIED: { label: "Partially verified", tone: "warning" },
  NEEDS_REVIEW: { label: "Needs review", tone: "warning" },
  CATALOGUE_ONLY: { label: "Catalogue only", tone: "neutral" },
  SOURCE_UNAVAILABLE: { label: "Source unavailable", tone: "neutral" },
  NOT_FOUND_ON_MYSCHEME: { label: "Not found on myScheme", tone: "warning" },
  AMBIGUOUS_MATCH: { label: "Ambiguous match", tone: "warning" },
  CONFLICT_FOUND: { label: "Conflict found", tone: "negative" },
  ACTIVE: { label: "Active", tone: "positive" },
  INACTIVE: { label: "Inactive", tone: "negative" },
  UNKNOWN: { label: "Unknown", tone: "neutral" },
};

const LGD_STATES = Array.isArray(geography?.states) ? geography.states : [];

export const INDIAN_STATES = LGD_STATES.map((s) => ({
  code: s.code,
  name: s.name,
  type: s.type,
}));

export const SCHEME_CATEGORIES = [
  "Agriculture, Rural & Environment",
  "Banking, Financial Services and Insurance",
  "Business & Entrepreneurship",
  "Education & Learning",
  "Health & Wellness",
  "Housing & Shelter",
  "Social Welfare & Empowerment",
  "Skills & Employment",
  "Women and Child",
];

export const GENDER_OPTIONS = [
  { value: "Female", label: "Female" },
  { value: "Male", label: "Male" },
  { value: "Other", label: "Other" },
  { value: "Prefer not to say", label: "Prefer not to say" },
];

export const MARITAL_STATUS_OPTIONS = [
  { value: "Unmarried", label: "Unmarried" },
  { value: "Married", label: "Married" },
  { value: "Widowed", label: "Widowed" },
  { value: "Divorced", label: "Divorced" },
  { value: "Prefer not to say", label: "Prefer not to say" },
];

export const OCCUPATION_OPTIONS = [
  { value: "Student", label: "Student" },
  { value: "Farmer", label: "Farmer" },
  { value: "Salaried", label: "Salaried" },
  { value: "Self-employed", label: "Self-employed" },
  { value: "Daily wage worker", label: "Daily wage worker" },
  { value: "Unemployed", label: "Unemployed" },
  { value: "Retired", label: "Retired" },
  { value: "Other", label: "Other" },
];

export const EDUCATION_OPTIONS = [
  { value: "No formal education", label: "No formal education" },
  { value: "Primary", label: "Primary" },
  { value: "Secondary", label: "Secondary" },
  { value: "Higher Secondary", label: "Higher Secondary" },
  { value: "Undergraduate", label: "Undergraduate" },
  { value: "Postgraduate", label: "Postgraduate" },
  { value: "Doctorate", label: "Doctorate" },
];

export const DISABILITY_OPTIONS = [
  { value: "No", label: "No" },
  { value: "Yes", label: "Yes" },
  { value: "Prefer not to say", label: "Prefer not to say" },
];

export const OTHER_DISTRICT_OPTION = "Other / Not listed";

const DISTRICTS_BY_STATE = Object.fromEntries(
  LGD_STATES.map((s) => [
    s.code,
    Array.isArray(s.districts)
      ? s.districts
          .map((d, idx) =>
            typeof d === "string"
              ? { code: String(idx), name: d }
              : { code: String(d.code ?? idx), name: String(d.name ?? "") },
          )
          .filter((d) => d.name)
          .sort((a, b) => a.name.localeCompare(b.name))
      : [],
  ]),
);

export function getDistrictsForState(stateCode) {
  return DISTRICTS_BY_STATE[stateCode] || [];
}

export function isListedDistrict(stateCode, district) {
  if (!district || district === OTHER_DISTRICT_OPTION) return false;
  const target = String(typeof district === "string" ? district : district.name || "").trim().toLowerCase();
  return (DISTRICTS_BY_STATE[stateCode] || []).some((d) => d.name.toLowerCase() === target);
}

export function getStateName(code) {
  const found = INDIAN_STATES.find((s) => s.code === code);
  return found ? found.name : code || "All India";
}

export function formatStateCode(code) {
  return String(code || "").trim().toUpperCase();
}

export function formatCategory(cat) {
  if (!cat) return "General";
  return String(cat).replace(/_/g, " ").trim();
}
