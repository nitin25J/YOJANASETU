export function cleanText(value) {
  if (value === null || value === undefined) return "";
  return String(value).replace(/\s+/g, " ").trim();
}

export function formatGovLevel(level) {
  const v = cleanText(level).toUpperCase();
  if (v === "CENTRAL") return "Central Government";
  if (v === "STATE") return "State Government";
  return v || "Government";
}

export function formatSchemeCategory(cat) {
  return cleanText(cat).replace(/_/g, " ") || "General";
}

export function formatApplicableStates(states) {
  if (!states) return "All India";
  if (Array.isArray(states)) {
    if (states.length === 0) return "Not specified";
    return states.join(", ");
  }
  return cleanText(states);
}

export function formatBenefitAmount(benefitOrAmount, unitArg) {
  if (benefitOrAmount === null || benefitOrAmount === undefined || benefitOrAmount === "") {
    return "";
  }
  if (typeof benefitOrAmount === "object") {
    const amount = benefitOrAmount.amount ?? benefitOrAmount.benefit_amount ?? benefitOrAmount.value;
    if (amount === null || amount === undefined || amount === "") return "";
    const unit = benefitOrAmount.unit ? ` ${benefitOrAmount.unit}` : "";
    return `${amount}${unit}`;
  }
  const unit = unitArg ? ` ${cleanText(unitArg)}` : "";
  return `${benefitOrAmount}${unit}`;
}

export function formatRequirementLabel(flag) {
  if (flag === true || String(flag).toLowerCase() === "mandatory" || String(flag).toLowerCase() === "required") {
    return "Required";
  }
  if (flag === false || String(flag).toLowerCase() === "optional" || String(flag).toLowerCase() === "conditional") {
    return "Conditional / Optional";
  }
  return "Check official guidelines";
}

export function isSafeHttpUrl(url) {
  if (!url) return false;
  try {
    const parsed = new URL(String(url).trim());
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
}

export function extractOfficialSources(input) {
  if (!input) return [];
  const sources = [];
  if (Array.isArray(input)) {
    for (const s of input) {
      if (typeof s === "string" && isSafeHttpUrl(s)) {
        sources.push({ label: "Official Source", url: s });
      } else if (s && typeof s === "object") {
        const url = s.url || s.source_url || s.href;
        if (isSafeHttpUrl(url)) {
          sources.push({ label: cleanText(s.label || s.title || s.name) || "Official Source", url });
        }
      }
    }
    return sources;
  }
  if (typeof input === "object") {
    if (isSafeHttpUrl(input.official_information_url)) {
      sources.push({ label: "Official Information", url: input.official_information_url });
    }
    if (isSafeHttpUrl(input.official_guidelines_url)) {
      sources.push({ label: "Official Guidelines", url: input.official_guidelines_url });
    }
    if (isSafeHttpUrl(input.official_application_url)) {
      sources.push({ label: "Official Application Portal", url: input.official_application_url });
    }
    if (Array.isArray(input.official_sources)) {
      return [...sources, ...extractOfficialSources(input.official_sources)];
    }
  }
  return sources;
}

export function extractSharedDocumentNotes(scheme) {
  if (!scheme) return [];
  if (Array.isArray(scheme.shared_document_notes)) return scheme.shared_document_notes;
  if (scheme.document_notes) return [cleanText(scheme.document_notes)].filter(Boolean);
  return [];
}
