export function normalizeDocumentList(docs) {
  if (!Array.isArray(docs)) return [];
  return docs.map((d, idx) => {
    if (typeof d === "string") {
      return { id: `doc-${idx}`, name: d, mandatory: true, description: "" };
    }
    return {
      id: d.id || d.doc_id || d.document_name || d.name || `doc-${idx}`,
      name: d.document_name || d.name || d.document || `Document ${idx + 1}`,
      mandatory: d.mandatory !== false,
      description: d.description || d.notes || d.condition || "",
      issuing_authority: d.issuing_authority || "",
    };
  });
}

export function evaluateDocumentSummary(docs = [], statuses = {}) {
  const list = normalizeDocumentList(docs);
  const total = list.length;
  let haveIt = 0;
  let needToObtain = 0;
  let notSure = 0;
  let unmarked = 0;

  for (const doc of list) {
    const st = statuses[doc.id] || statuses[doc.name];
    if (st === "HAVE_IT") haveIt += 1;
    else if (st === "NEED_TO_OBTAIN") needToObtain += 1;
    else if (st === "NOT_SURE") notSure += 1;
    else unmarked += 1;
  }

  return {
    total,
    haveIt,
    needToObtain,
    notSure,
    unmarked,
    percent: total > 0 ? Math.round((haveIt / total) * 100) : 0,
  };
}

export function normalizeUsableCriteria(criteria = []) {
  if (!Array.isArray(criteria)) return [];
  return criteria.map((c, idx) => {
    const id = c.criterion_id || c.id || c.rule_id || `rule-${idx}`;
    return {
      ...c,
      id,
      criterion_id: id,
      text: c.description || c.plain_language || c.question_text || c.text || c.attribute || `Criterion ${idx + 1}`,
      description: c.description || c.plain_language || c.question_text || c.text || c.attribute || `Criterion ${idx + 1}`,
      group: c.group_id || c.rule_group || "default",
      logic: String(c.group_logic || c.logic || "AND").toUpperCase(),
      mandatory: c.mandatory !== false,
      source_reference: c.source_reference || "",
    };
  });
}

export function resolveEligibilityGroups(criteria = [], criteriaGroups = []) {
  const normalizedCriteria = normalizeUsableCriteria(criteria);
  const byId = new Map(normalizedCriteria.map((c) => [c.criterion_id, c]));

  if (Array.isArray(criteriaGroups) && criteriaGroups.length > 0) {
    return criteriaGroups.map((g, idx) => {
      const rawItems = Array.isArray(g?.items)
        ? g.items
        : Array.isArray(g?.criteria)
        ? g.criteria
        : Array.isArray(g?.rules)
        ? g.rules
        : Array.isArray(g?.criterion_ids)
        ? g.criterion_ids.map((cid) => byId.get(cid)).filter(Boolean)
        : [];
      const items = rawItems.length > 0 ? normalizeUsableCriteria(rawItems) : [];
      const logic = String(g?.group_logic || g?.logic || "AND").toUpperCase();
      const groupId = g?.group_id || g?.id || `group-${idx}`;
      return {
        ...g,
        id: groupId,
        group_id: groupId,
        logic,
        group_logic: logic,
        items,
      };
    });
  }

  const byGroup = new Map();
  for (const item of normalizedCriteria) {
    if (!byGroup.has(item.group)) {
      byGroup.set(item.group, {
        id: item.group,
        group_id: item.group,
        logic: item.logic,
        group_logic: item.logic,
        items: [],
      });
    }
    byGroup.get(item.group).items.push(item);
  }
  return Array.from(byGroup.values());
}

export function evaluateEligibilitySummary(criteria = [], checkedMap = {}) {
  const normalized = normalizeUsableCriteria(criteria);
  const total = normalized.length;
  const confirmed = normalized.filter((c) => Boolean(checkedMap[c.id])).length;
  return { total, confirmed, remaining: Math.max(0, total - confirmed) };
}

export function evaluateProfileCompletion(profile = {}) {
  const coreKeys = [
    "age",
    "state",
    "district",
    "annual_family_income",
    "occupation",
    "gender",
    "marital_status",
    "education_level",
    "household_size",
    "disability",
  ];
  const filled = coreKeys.filter((k) => profile[k] !== undefined && profile[k] !== null && profile[k] !== "").length;
  return { total: coreKeys.length, filled, missing: coreKeys.length - filled };
}

export function buildOverallPreparationSummary({ profile, documents, eligibility }) {
  return {
    profile,
    documents,
    eligibility,
    ready: Boolean(documents && documents.total > 0 && documents.needToObtain === 0 && documents.unmarked === 0),
  };
}
