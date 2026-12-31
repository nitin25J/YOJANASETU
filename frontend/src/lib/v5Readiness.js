/**
 * Shared pure helpers for YOJANASETU V5 Eligibility Self-Check,
 * Document Preparation, and Readiness Summary calculations.
 *
 * Safeguards:
 * - Self-confirmations are NEVER treated as official government eligibility verdicts.
 * - Missing criteria or missing documents are NEVER counted as satisfied or 100% ready.
 * - NOT_SURE documents are NEVER counted as HAVE_IT.
 * - Profile completion alone NEVER marks overall preparation complete.
 * - Never emits approval probabilities or fabricated requirements/dependencies.
 */

import { OTHER_DISTRICT_OPTION } from "./constants";
import { cleanText } from "./displayUtils";

const CORE_REQUIRED_FIELDS = [
  { key: "age", label: "Age" },
  { key: "state", label: "Residential state / UT" },
  { key: "district", label: "District" },
];

const CORE_OPTIONAL_FIELDS = [
  { key: "annual_family_income", label: "Annual family income" },
  { key: "household_size", label: "Household size" },
  { key: "occupation", label: "Occupation" },
  { key: "gender", label: "Gender" },
  { key: "marital_status", label: "Marital status" },
  { key: "education_level", label: "Education level" },
  { key: "disability_status", label: "Disability status" },
];

function getEffectiveDistrictValue(rawProfile) {
  const dist = cleanText(rawProfile?.district);
  if (!dist) return "";
  if (dist === OTHER_DISTRICT_OPTION) {
    return cleanText(rawProfile?.district_other);
  }
  return dist;
}

export function evaluateProfileCompletion(rawProfile) {
  const profile = rawProfile && typeof rawProfile === "object" ? rawProfile : {};
  const missingRequired = [];
  const missingOptional = [];
  let answeredCount = 0;

  for (const field of CORE_REQUIRED_FIELDS) {
    const val =
      field.key === "district"
        ? getEffectiveDistrictValue(profile)
        : cleanText(profile[field.key]);
    if (val) {
      answeredCount += 1;
    } else {
      missingRequired.push(field.label);
    }
  }

  for (const field of CORE_OPTIONAL_FIELDS) {
    if (cleanText(profile[field.key])) {
      answeredCount += 1;
    } else {
      missingOptional.push(field.label);
    }
  }

  return {
    totalCoreFields: CORE_REQUIRED_FIELDS.length + CORE_OPTIONAL_FIELDS.length,
    answeredCount,
    requiredComplete: missingRequired.length === 0,
    missingRequired,
    missingOptional,
  };
}

export function normalizeUsableCriteria(rawCriteria) {
  return (Array.isArray(rawCriteria) ? rawCriteria : []).filter(
    (c) => c && cleanText(c.criterion_id) && cleanText(c.criterion_text),
  );
}

export function resolveEligibilityGroups(rawCriteria, rawGroups) {
  const usableCriteria = normalizeUsableCriteria(rawCriteria);
  if (usableCriteria.length === 0) return [];

  const criterionById = new Map();
  for (const c of usableCriteria) {
    criterionById.set(c.criterion_id, c);
  }

  const built = [];
  const assigned = new Set();

  if (Array.isArray(rawGroups)) {
    for (const g of rawGroups) {
      if (!g || typeof g !== "object") continue;
      const items = (g.criterion_ids || [])
        .map((cid) => criterionById.get(cid))
        .filter(Boolean);
      if (items.length === 0) continue;
      items.forEach((it) => assigned.add(it.criterion_id));
      built.push({
        group_id: g.group_id,
        group_label: cleanText(g.group_label) || "Requirements",
        group_operator:
          String(g.group_operator || "AND").toUpperCase() === "OR" ? "OR" : "AND",
        items,
      });
    }
  }

  const leftovers = usableCriteria.filter((c) => !assigned.has(c.criterion_id));
  if (leftovers.length > 0) {
    built.push({
      group_id: "requirements",
      group_label: "Requirements",
      group_operator: "AND",
      items: leftovers,
    });
  }

  return built;
}

export function evaluateEligibilitySummary(rawCriteria, rawGroups, checkedMap) {
  const usableCriteria = normalizeUsableCriteria(rawCriteria);
  const safeChecked = checkedMap && typeof checkedMap === "object" ? checkedMap : {};
  const resolvedGroups = resolveEligibilityGroups(usableCriteria, rawGroups);

  const hasCriteria = usableCriteria.length > 0;
  const confirmedCount = usableCriteria.filter((c) =>
    Boolean(safeChecked[c.criterion_id]),
  ).length;
  const remainingCount = usableCriteria.length - confirmedCount;

  const groups = resolvedGroups.map((g) => {
    const groupConfirmed = g.items.filter((it) =>
      Boolean(safeChecked[it.criterion_id]),
    ).length;
    const complete =
      g.group_operator === "OR"
        ? groupConfirmed >= 1
        : groupConfirmed === g.items.length;
    return {
      group_id: g.group_id,
      group_label: g.group_label,
      group_operator: g.group_operator,
      total: g.items.length,
      confirmed: groupConfirmed,
      complete,
    };
  });

  const completedGroupsCount = groups.filter((g) => g.complete).length;

  return {
    hasCriteria,
    totalCriteria: usableCriteria.length,
    confirmedCount,
    remainingCount,
    groups,
    completedGroupsCount,
    totalGroupsCount: groups.length,
    // Missing criteria are NEVER marked satisfied
    allGroupsComplete:
      hasCriteria && groups.length > 0 && completedGroupsCount === groups.length,
  };
}

export function normalizeDocumentList(rawDocuments) {
  if (!Array.isArray(rawDocuments)) return [];
  return rawDocuments
    .map((d, idx) => {
      if (!d || typeof d !== "object") return null;
      const name = cleanText(d.document_name);
      if (!name) return null;
      const docId = cleanText(d.document_id) || `doc-${idx + 1}`;
      return {
        document_id: docId,
        document_name: name,
        description: cleanText(d.description),
        requirement_type: cleanText(d.requirement_type).toUpperCase(),
        applicable_condition: cleanText(d.applicable_condition),
        issuing_authority: cleanText(d.issuing_authority),
      };
    })
    .filter(Boolean);
}

export function evaluateDocumentSummary(rawDocuments, statusMap) {
  const docs = normalizeDocumentList(rawDocuments);
  const safeStatuses = statusMap && typeof statusMap === "object" ? statusMap : {};

  let haveIt = 0;
  let needToObtain = 0;
  let notSure = 0;
  let unmarked = 0;

  for (const doc of docs) {
    const val = safeStatuses[doc.document_id];
    if (val === "HAVE_IT") {
      haveIt += 1;
    } else if (val === "NEED_TO_OBTAIN") {
      needToObtain += 1;
    } else if (val === "NOT_SURE") {
      // Strictly never counted as available / HAVE_IT
      notSure += 1;
    } else {
      unmarked += 1;
    }
  }

  const total = docs.length;
  const hasDocuments = total > 0;
  const markedCount = haveIt + needToObtain + notSure;
  const remainingActions = needToObtain + notSure + unmarked;

  return {
    hasDocuments,
    total,
    haveIt,
    needToObtain,
    notSure,
    unmarked,
    markedCount,
    remainingActions,
    allMarked: hasDocuments && unmarked === 0,
    allMarkedHaveIt: hasDocuments && haveIt === total,
  };
}

export function buildOverallPreparationSummary({
  profile,
  eligibility,
  documents,
  eligError = "",
  docsError = "",
}) {
  const dataIncomplete =
    Boolean(eligError) ||
    Boolean(docsError) ||
    !eligibility.hasCriteria ||
    !documents.hasDocuments;

  if (
    documents.allMarkedHaveIt &&
    eligibility.allGroupsComplete &&
    profile.requiredComplete &&
    !eligError &&
    !docsError
  ) {
    return {
      tone: "ok",
      headline: "Document checklist completed",
      description:
        "You have completed your profile basics, self-confirmed all listed requirements, and marked all listed documents as available. Final eligibility and approval are determined solely by the relevant government authority.",
      nextStep:
        "Review official scheme guidelines and submit your application through the official government portal.",
    };
  }

  if (documents.allMarkedHaveIt && !docsError) {
    return {
      tone: "teal",
      headline: "Document checklist completed",
      description:
        "All listed documents are marked Have it. Some profile details or eligibility requirements still need confirmation before applying.",
      nextStep: !eligibility.hasCriteria
        ? "Review the official scheme guidelines to confirm eligibility criteria."
        : !eligibility.allGroupsComplete
          ? "Complete the remaining items in your eligibility self-check."
          : "Complete the required basic details in your citizen profile.",
    };
  }

  if (dataIncomplete) {
    return {
      tone: "amber",
      headline: "Some information still needs confirmation",
      description:
        "One or more checklist sections are unavailable or not yet listed for this scheme. Confirm requirements directly through official scheme guidelines.",
      nextStep: documents.remainingActions > 0
        ? "Update the remaining items in your document tracker and review official guidelines."
        : eligibility.hasCriteria && !eligibility.allGroupsComplete
          ? "Finish reviewing the remaining eligibility self-check items."
          : "Review the official scheme guidelines before proceeding.",
    };
  }

  return {
    tone: "neutral",
    headline: "Preparation in progress",
    description:
      "Continue reviewing your profile details, eligibility self-check, and required documents to track your application preparation.",
    nextStep: !profile.requiredComplete
      ? `Complete your required profile details (${profile.missingRequired.join(", ")}).`
      : !eligibility.allGroupsComplete
        ? "Review and confirm the remaining items in your eligibility self-check."
        : documents.needToObtain > 0
          ? `Obtain the ${documents.needToObtain} document${documents.needToObtain === 1 ? "" : "s"} marked Need to obtain.`
          : documents.notSure > 0
            ? `Verify the ${documents.notSure} document${documents.notSure === 1 ? "" : "s"} marked Not sure.`
            : "Mark the status of each remaining document in the tracker.",
  };
}
