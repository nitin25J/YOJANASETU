import knowledgeBase from "../data/chatbotKnowledgeBase.json";

function normalize(text) {
  return String(text || "")
    .toLowerCase()
    .replace(/[?!.,;:()[\]{}'"]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

export function matchChatbotAnswer(query, language = "en") {
  const norm = normalize(query);
  if (!norm) return null;

  const lang = language === "hi" || language === "mr" ? language : "en";
  let bestItem = null;
  let bestScore = 0;

  for (const item of knowledgeBase) {
    let score = 0;
    const qText = normalize(item[lang]?.q || item.en.q);
    if (qText === norm) {
      return { id: item.id, category: item.category, q: item[lang].q, a: item[lang].a };
    }
    if (qText.includes(norm) || norm.includes(qText)) {
      score += 5;
    }

    for (const kw of item.keywords || []) {
      const nkw = normalize(kw);
      if (!nkw) continue;
      if (norm.includes(nkw)) {
        score += nkw.includes(" ") ? 4 : 2;
      }
    }

    const tokens = norm.split(" ").filter((t) => t.length >= 3);
    const qTokens = new Set(qText.split(" ").filter((t) => t.length >= 3));
    for (const tok of tokens) {
      if (qTokens.has(tok)) score += 1;
    }

    if (score > bestScore) {
      bestScore = score;
      bestItem = item;
    }
  }

  if (bestItem && bestScore >= 2) {
    const localized = bestItem[lang] || bestItem.en;
    return { id: bestItem.id, category: bestItem.category, q: localized.q, a: localized.a };
  }

  return null;
}

export function getSuggestedQuestions(language = "en") {
  const lang = language === "hi" || language === "mr" ? language : "en";
  const ids = ["about-3", "disc-1", "doc-1"];
  return ids
    .map((id) => knowledgeBase.find((item) => item.id === id))
    .filter(Boolean)
    .map((item) => ({
      id: item.id,
      category: item.category,
      q: (item[lang] || item.en).q,
      a: (item[lang] || item.en).a,
    }));
}

export function getFollowUpSuggestions(matchedId = null, category = null, language = "en", count = 3) {
  const lang = language === "hi" || language === "mr" ? language : "en";
  const results = [];
  const usedIds = new Set(matchedId ? [matchedId] : []);

  // 1. Prefer same-category related questions first
  if (category) {
    for (const item of knowledgeBase) {
      if (item.category === category && !usedIds.has(item.id)) {
        usedIds.add(item.id);
        const loc = item[lang] || item.en;
        results.push({ id: item.id, category: item.category, q: loc.q, a: loc.a });
        if (results.length >= count) return results;
      }
    }
  }

  // 2. Fallback to useful cross-topic questions
  const fallbackIds = ["about-3", "disc-1", "elig-1", "doc-1", "app-1", "info-1"];
  for (const id of fallbackIds) {
    if (usedIds.has(id)) continue;
    const item = knowledgeBase.find((x) => x.id === id);
    if (!item) continue;
    usedIds.add(id);
    const loc = item[lang] || item.en;
    results.push({ id: item.id, category: item.category, q: loc.q, a: loc.a });
    if (results.length >= count) return results;
  }

  return results;
}
