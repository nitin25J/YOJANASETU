/**
 * Null-free, placeholder-free display helpers for YOJANASETU V5 UI.
 * Never renders null, undefined, NULL, None, N/A, or Not Required as content.
 */

import { formatCategory, getStateName } from "./constants";

const PLACEHOLDER_SET = new Set([
  "",
  "null",
  "undefined",
  "none",
  "n/a",
  "na",
  "not required",
  "not applicable",
  "not_verified",
  "not verified",
  "not_researched",
  "not researched",
  "unknown_unresearched",
  "nil",
  "-",
]);

export function cleanText(value) {
  if (value === null || value === undefined) return "";
  const text = String(value).trim();
  if (PLACEHOLDER_SET.has(text.toLowerCase())) return "";
  return text;
}

export function isUsableText(value) {
  return cleanText(value).length > 0;
}

export function isSafeHttpUrl(url) {
  const cleaned = cleanText(url);
  if (!cleaned) return false;
  try {
    const parsed = new URL(cleaned);
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
}

export function formatGovLevel(level, applicableStates) {
  const norm = cleanText(level).toUpperCase();
  if (norm === "CENTRAL") return "Central Government";
  if (norm === "STATE") {
    const states = Array.isArray(applicableStates)
      ? applicableStates.map(cleanText).filter((s) => s && s.toUpperCase() !== "ALL")
      : [];
    if (states.length === 1) {
      return `State · ${getStateName(states[0])}`;
    }
    return "State Government";
  }
  return "";
}

export function formatApplicableStates(applicableStates) {
  if (!Array.isArray(applicableStates) || applicableStates.length === 0) return "";
  const cleaned = applicableStates.map(cleanText).filter(Boolean);
  if (cleaned.length === 0) return "";
  if (cleaned.some((s) => s.toUpperCase() === "ALL")) return "All India";
  return cleaned.map((code) => getStateName(code)).join(", ");
}

export function formatSchemeCategory(category) {
  const cleaned = cleanText(category);
  if (!cleaned) return "";
  return formatCategory(cleaned);
}

const SOURCE_LABELS = {
  official_information_url: "Official Scheme Information",
  official_guidelines_url: "Official Guidelines",
  official_application_url: "Official Application Portal",
  verification_source_url: "Official Reference Document",
};

export function extractOfficialSources(officialSources) {
  if (!officialSources || typeof officialSources !== "object" || Array.isArray(officialSources)) {
    return [];
  }
  const seen = new Set();
  const links = [];
  for (const [key, rawUrl] of Object.entries(officialSources)) {
    if (!isSafeHttpUrl(rawUrl)) continue;
    const url = cleanText(rawUrl);
    if (seen.has(url)) continue;
    seen.add(url);
    let label = SOURCE_LABELS[key];
    if (!label) {
      try {
        label = `Official Reference (${new URL(url).hostname})`;
      } catch {
        label = "Official Reference";
      }
    }
    links.push({ key, label, url });
  }
  return links;
}

export function formatRequirementLabel(reqType) {
  const norm = cleanText(reqType).toUpperCase();
  if (norm === "MANDATORY") return { label: "Required", tone: "navy" };
  if (norm === "CONDITIONAL") return { label: "If applicable", tone: "teal" };
  if (norm === "OPTIONAL") return { label: "Optional", tone: "neutral" };
  if (norm === "INFO") return { label: "Information", tone: "neutral" };
  return null;
}

export function formatBenefitAmount(amount, unit) {
  const cleanAmt = cleanText(amount);
  if (!cleanAmt) return "";
  const cleanUnit = cleanText(unit);
  return cleanUnit ? `${cleanUnit} ${cleanAmt}` : cleanAmt;
}

/**
 * When multiple documents share the exact same scheme-level `applicableCondition`
 * or `issuingAuthority`, return it once so the UI displays a clean shared note
 * instead of repeating identical paragraphs under every row.
 */
export function extractSharedDocumentNotes(documents) {
  const list = Array.isArray(documents) ? documents : [];
  if (list.length < 2) {
    return { sharedCondition: "", sharedAuthority: "" };
  }
  const conditions = list.map((d) => cleanText(d?.applicableCondition ?? d?.applicable_condition));
  const nonEmptyConds = new Set(conditions.filter(Boolean));
  const sharedCondition =
    nonEmptyConds.size === 1 && conditions.every(Boolean) ? [...nonEmptyConds][0] : "";

  const authorities = list.map((d) => cleanText(d?.issuingAuthority ?? d?.issuing_authority));
  const nonEmptyAuths = new Set(authorities.filter(Boolean));
  const sharedAuthority =
    nonEmptyAuths.size === 1 && authorities.every(Boolean) ? [...nonEmptyAuths][0] : "";

  return { sharedCondition, sharedAuthority };
}
