const PROFILE_KEY = "yojanasetu_profile";
const DOC_PREFIX = "yojanasetu_docs_";
const ELIG_PREFIX = "yojanasetu_elig_";

function safeGet(key, fallback) {
  try {
    const raw = sessionStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function safeSet(key, value) {
  try {
    sessionStorage.setItem(key, JSON.stringify(value));
  } catch {
    // ignore storage errors
  }
}

function safeRemove(key) {
  try {
    sessionStorage.removeItem(key);
  } catch {
    // ignore storage errors
  }
}

export function loadProfile() {
  return safeGet(PROFILE_KEY, {});
}

export function saveProfile(profile) {
  safeSet(PROFILE_KEY, profile || {});
}

export function clearProfile() {
  safeRemove(PROFILE_KEY);
}

export function loadDocumentStatuses(schemeId) {
  return safeGet(`${DOC_PREFIX}${schemeId}`, {});
}

export function saveDocumentStatuses(schemeId, statuses) {
  safeSet(`${DOC_PREFIX}${schemeId}`, statuses || {});
}

export function clearDocumentStatuses(schemeId) {
  safeRemove(`${DOC_PREFIX}${schemeId}`);
}

export function loadEligibilityChecklist(schemeId) {
  return safeGet(`${ELIG_PREFIX}${schemeId}`, {});
}

export function saveEligibilityChecklist(schemeId, checkedMap) {
  safeSet(`${ELIG_PREFIX}${schemeId}`, checkedMap || {});
}

export function clearEligibilityChecklist(schemeId) {
  safeRemove(`${ELIG_PREFIX}${schemeId}`);
}
