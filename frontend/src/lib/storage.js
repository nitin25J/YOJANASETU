/**
 * Browser sessionStorage helpers (strictly stateless MVP — no database persistence,
 * no Aadhaar, no bank details, no uploaded documents).
 */

const KEYS = {
  PROFILE: "yojanasetu_profile_v1",
  DOC_STATUSES: "yojanasetu_doc_statuses_v1",
  ELIGIBILITY_CHECKLIST: "yojanasetu_v5_eligibility_v1",
};

export function loadProfile() {
  try {
    const raw = window.sessionStorage.getItem(KEYS.PROFILE);
    return raw ? JSON.parse(raw) : {};
  } catch {
    return {};
  }
}

export function saveProfile(profile) {
  try {
    window.sessionStorage.setItem(KEYS.PROFILE, JSON.stringify(profile));
  } catch {
    // Ignore storage quota errors gracefully
  }
}

export function clearProfile() {
  try {
    window.sessionStorage.removeItem(KEYS.PROFILE);
  } catch {
    // Ignore
  }
}

export function loadDocumentStatuses(schemeId) {
  try {
    const raw = window.sessionStorage.getItem(KEYS.DOC_STATUSES);
    const all = raw ? JSON.parse(raw) : {};
    return all[schemeId] || {};
  } catch {
    return {};
  }
}

export function saveDocumentStatuses(schemeId, statuses) {
  try {
    const raw = window.sessionStorage.getItem(KEYS.DOC_STATUSES);
    const all = raw ? JSON.parse(raw) : {};
    all[schemeId] = statuses;
    window.sessionStorage.setItem(KEYS.DOC_STATUSES, JSON.stringify(all));
  } catch {
    // Ignore
  }
}

export function clearDocumentStatuses(schemeId) {
  try {
    const raw = window.sessionStorage.getItem(KEYS.DOC_STATUSES);
    const all = raw ? JSON.parse(raw) : {};
    delete all[schemeId];
    window.sessionStorage.setItem(KEYS.DOC_STATUSES, JSON.stringify(all));
  } catch {
    // Ignore
  }
}

export function loadEligibilityChecklist(schemeId) {
  try {
    const raw = window.sessionStorage.getItem(KEYS.ELIGIBILITY_CHECKLIST);
    const all = raw ? JSON.parse(raw) : {};
    return all[schemeId] && typeof all[schemeId] === "object" ? all[schemeId] : {};
  } catch {
    return {};
  }
}

export function saveEligibilityChecklist(schemeId, checkedMap) {
  try {
    const raw = window.sessionStorage.getItem(KEYS.ELIGIBILITY_CHECKLIST);
    const all = raw ? JSON.parse(raw) : {};
    all[schemeId] = checkedMap;
    window.sessionStorage.setItem(KEYS.ELIGIBILITY_CHECKLIST, JSON.stringify(all));
  } catch {
    // Ignore
  }
}

export function clearEligibilityChecklist(schemeId) {
  try {
    const raw = window.sessionStorage.getItem(KEYS.ELIGIBILITY_CHECKLIST);
    const all = raw ? JSON.parse(raw) : {};
    delete all[schemeId];
    window.sessionStorage.setItem(KEYS.ELIGIBILITY_CHECKLIST, JSON.stringify(all));
  } catch {
    // Ignore
  }
}
