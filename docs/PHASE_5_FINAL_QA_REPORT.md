# YOJANASETU V5 — Phase 5 Final System QA & Stabilization Report

**Date:** 2026-12-29  
**Scope:** End-to-end functional QA, 83-scheme live API sweep, null-free display audit, headless Google Chrome visual & responsive QA, targeted defect fixes, and final test/build verification.  
**Data & Safety Constraints Preserved:** Zero modifications to Supabase V5 records/schema, V4.1 tables, original Excel workbooks, or eligibility evaluation safeguards (`eligibility_evaluation_allowed = false` across all 83 schemes).

---

## 1. Scheme Discovery Test Results

Live Vite proxy (`http://127.0.0.1:5173/api/v1/v5/schemes`) matrix executed cleanly with **0 failures** and **0 legacy V4.1 calls**:

| Check | Expected / Query | Total | Returned | Status |
|---|---|---|---|---|
| Full catalogue | `page_size=100` | 83 | 83 | PASS |
| Search by name | `search=kisan` | 5 | 5 | PASS |
| Search by ID | `search=CEN-0038` | 1 | 1 | PASS |
| Search by description | `search=soil` | 2 | 2 | PASS |
| Central level filter | `level=CENTRAL` | 54 | 20 (page 1) | PASS |
| State level filter | `level=STATE` | 29 | 20 (page 1) | PASS |
| State filter (MH / MP / GJ) | `state=MH` / `MP` / `GJ` | 73 / 64 / 54 | 20 each (page 1) | PASS |
| Category filters | `agriculture` / `education` | 24 / 24 | 20 each (page 1) | PASS |
| Verification filter | `verified` / `unverified` | 82 / 1 | 20 / 1 | PASS |
| Combined multi-filter | `level=STATE&state=MH&category=education&verification=verified` | 7 | 7 | PASS |
| Empty search | `search=zzzz_no_such_scheme_xyz` | 0 | 0 | PASS |
| Pagination (`page_size=12`) | Page 1 / Page 7 | 83 / 83 | 12 / 11 | PASS |

Verified category distribution (83 total): `agriculture: 24`, `education: 24`, `social_welfare: 10`, `entrepreneurship: 7`, `employment: 5`, `health: 5`, `award: 3`, `women_child: 3`, `research: 1`, `housing: 1`.

Vitest + live Chrome also confirmed: filter changes reset pagination to page 1, **Reset filters** clears all 5 controls synchronously, **Hide/Show filters** toggles cleanly, loading skeletons render, empty search shows reset action, and API errors show a retry button without leaking backend diagnostics.

---

## 2. All 83 Scheme Detail Routes Tested

Programmatically swept **every canonical master scheme ID (`83/83`)** across all three V5 endpoints (**249 scheme/eligibility/document calls** + **17 Discovery filter calls** + **3 unknown-scheme 404 calls** = **269 total live calls**):

- **Total unique schemes:** 83 (`CEN-0001`–`CEN-0054`, `MH-0001`–`MH-0019`, `MP-0001`–`MP-0010`)
- **HTTP/endpoint failures:** **0**
- **Eligibility evaluation safeguards violated:** **0** (`eligibility_evaluation_allowed === false` everywhere)
- **Bad/unsafe URLs (`official_sources` & `application_steps`):** **0**
- **Duplicate `criterion_id` or group references:** **0**
- **Duplicate `document_id`:** **0**
- **Aggregate verified content counts:**
  - `benefits`: **182**
  - `criteria`: **560** (across 75 schemes)
  - `documents`: **549** (across 76 schemes)
  - `application_steps`: **249**
- **Edge-case schemes identified & verified:**
  - **Unverified (`verified: false`):** `CEN-0042` (1 scheme — no `"Verified"` badge shown; no `NOT_VERIFIED` label leaked)
  - **Multi-OR groups (2 OR groups):** `CEN-0006` (10 criteria), `CEN-0009` (8 criteria), `CEN-0021` (4 criteria)
  - **Single-OR group (1 OR group):** `CEN-0007` (9 criteria), `MH-0008` (6 criteria)
  - **Largest criteria lists:** `CEN-0024` (17), `MH-0012` (15), `MH-0010` (15), `CEN-0029` (14), `CEN-0022` (14)
  - **Largest document lists:** `CEN-0053` (58), `CEN-0024` (37), `CEN-0026` (27), `CEN-0029` (17), `CEN-0046` (12)
  - **Zero usable criteria (8):** `CEN-0030`, `CEN-0032`, `MH-0018`, `MP-0001`, `MP-0004`, `MP-0005`, `MP-0006`, `MP-0007`
  - **Zero mapped documents (7):** `MH-0017`, `MH-0018`, `MP-0001`, `MP-0004`, `MP-0005`, `MP-0006`, `MP-0007`
- **Unknown scheme ID (`DOES-NOT-EXIST-999`):** Returned `404` on detail, `/eligibility`, and `/documents`, and rendered the clean friendly error state in Chrome.

---

## 3. Eligibility Checklist Results

- Verified independent checkbox rendering, `AND` (confirm all) and `OR` (confirm at least one) completion rules, duplicate-free rendering, immediate progress updates, **Reset checklist**, per-scheme `sessionStorage` isolation (`yojanasetu_v5_eligibility_v1`), persistence across real browser reload (`CEN-0006`: 2 of 10 checked, 2 of 4 groups complete persisted cleanly after `Page.reload()`), and synchronization with Readiness Summary (`"2 confirmed"`).
- Zero `Eligible` / `Ineligible` verdicts, zero eligibility percentages, and zero auto-satisfaction of missing criteria.
- Zero-criteria schemes (`MP-0001`) cleanly display *"Please review the official scheme guidelines before proceeding."* with available official links.

---

## 4. Document Tracker Results

- Verified individual checklist rendering (`CEN-0024` with 37 documents, `CEN-0002` with 8 documents, `CEN-0006` with 9 documents).
- Verified `HAVE_IT`, `NEED_TO_OBTAIN`, `NOT_SURE`, toggle-off behavior, per-scheme **Reset tracker**, persistence across real browser reload (`3` pressed states restored on `CEN-0024`), cross-scheme isolation (`CEN-0038` vs `CEN-0006`), and synchronization with Readiness Summary.
- Conditional items display **If applicable** (never auto-marked **Required**).
- Empty schemes (`MP-0001`) display the exact clean state: *"No document checklist items are currently listed for this scheme. Please review the official scheme guidelines."*

---

## 5. Readiness Summary Results

- Verified all 4 separated sections (**Overall Preparation**, **Profile**, **Eligibility Self-Check**, **Document Preparation**).
- Verified `CEN-0024` live summary (`0 / 10` Profile, `0 / 17` Eligibility Self-Check, `1 / 37` Document Preparation — `Have it: 1`, `Need to obtain: 1`, `Not sure: 1`, `Not yet marked: 34`, `Remaining document actions: 36`).
- Verified safeguards: `NOT_SURE` is strictly excluded from `Have it`; missing criteria/documents never count as satisfied or 100% ready; answering all 10 profile questions alone never marks overall preparation complete; zero official verdicts or misleading `%` scores appear.
- Verified links back to `/schemes/{schemeId}#eligibility-checklist-heading` and `/schemes/{schemeId}/documents`.

---

## 6. Null-Free Display Audit Results

- **269 live API responses scanned:** `0` JSON `null` values, `0` empty strings, `0` placeholder literals (`NULL`, `None`, `undefined`, `N/A`, `Not Required`, `NOT_VERIFIED`, `NOT_RESEARCHED`, `UNKNOWN_UNRESEARCHED`), `0` forbidden internal/boilerplate keys (`is_suspected_boilerplate`, `match_status`, `source_row_number`, etc.), `0` raw DB error traces.
- **12 live Chrome DOM checks scanned:** `0` leaked tokens, `0` empty links, `0` empty cards, `0` blank headings.
- **Source-code static scan:** Zero V4.1 imports (`lib/api`) in any V5 page/component (`DiscoveryPage`, `SchemeDetailPage`, `DocumentTrackerPage`, `ReadinessPage`, `EligibilityChecklist`, `v5Api`, `v5Readiness`). Only `ProfilePage.jsx` imports `lib/api.js` (strictly for stateless `POST /api/v1/profile/validate`).

*Note on `has_percent: true` flag on `CEN-0006`:* Confirmed to be real published government policy text inside a criterion (e.g., `"50% marks"`, `"60% of their course content"`), **not** an eligibility percentage.

---

## 7. Routing & Navigation Test Results

- Verified full user journeys via Vitest and headless Chrome:
  - Overview → Profile → Discovery → Scheme Overview
  - Discovery → Scheme Overview → Eligibility Checklist → Readiness Summary
  - Scheme Overview → Document Tracker → Readiness Summary
- Direct URL refreshes verified on `/discover`, `/schemes/{id}`, `/schemes/{id}/documents`, and `/schemes/{id}/readiness`.
- Browser `history.back()` / `history.forward()` verified cleanly (`/discover` ↔ `/schemes/CEN-0002`).
- Unknown scheme ID (`/schemes/DOES-NOT-EXIST-999`) displays a clean error/not-found experience.
- Single centralized `.route-transition` wrapper preserved (zero double-animations).

---

## 8. Visual QA & Screenshots (Headless Google Chrome CDP)

Performed real rendered inspection using installed **Google Chrome (`--headless=new` via CDP)** across Desktop (`1440×900`), Tablet (`768×1024`), and Mobile (`390×844`) viewports.

- **Console errors:** `0`
- **Uncaught page exceptions:** `0`
- **Unexpected HTTP errors (≥ 400):** `0` (after adding inline SVG favicon)
- **Horizontal overflow:** `false` on all 12 checked views (`1425 <= 1440`, `753 <= 768`, `390 <= 390`)
- **Empty links / empty cards / blank headings:** `0` across all 12 views

Representative screenshots captured & visually inspected:
- [desktop_discovery.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/desktop_discovery.png) (Desktop Discovery)
- [tablet_discovery.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/tablet_discovery.png) (Tablet Discovery)
- [mobile_discovery.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/mobile_discovery.png) (Mobile Discovery)
- [desktop_overview_central.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/desktop_overview_central.png) (Central — `CEN-0002` Kisan Credit Card)
- [mobile_overview_central.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/mobile_overview_central.png) (Mobile Central Overview)
- [desktop_overview_state.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/desktop_overview_state.png) (State — `MH-0001`)
- [desktop_overview_or_checklist.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/desktop_overview_or_checklist.png) (Multi-OR Checklist persisted after reload — `CEN-0006`)
- [mobile_documents.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/mobile_documents.png) (Mobile Document Tracker, 37 docs — `CEN-0024`)
- [desktop_readiness.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/desktop_readiness.png) (Desktop Readiness Summary — `CEN-0024`)
- [desktop_empty_overview.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/desktop_empty_overview.png) (Empty criteria/docs Overview — `MP-0001`)
- [desktop_empty_documents.png](file:///C:/Users/Nitin%20Sharma/.gemini/antigravity/brain/4966e3e7-72e5-4008-a8db-23416a509781/scratch/qa_screenshots/desktop_empty_documents.png) (Empty Document Tracker — `MP-0001`)

---

## 9. Issues Discovered & Fixes Applied

| Issue | Severity | Fix Applied |
|---|---|---|
| `GET /favicon.ico` returned HTTP `404` on every page load | Low | Added inline navy/teal SVG favicon to [index.html](file:///d:/PROGRAMING%20FILE/YOJANASETU/frontend/index.html); re-verified `http_errors: []`. |
| Identical scheme-level `applicable_condition` & `issuing_authority` repeated beneath every document row | Medium (UX clarity) | Added `extractSharedDocumentNotes()` in [displayUtils.js](file:///d:/PROGRAMING%20FILE/YOJANASETU/frontend/src/lib/displayUtils.js) and updated [SchemeDetailPage.jsx](file:///d:/PROGRAMING%20FILE/YOJANASETU/frontend/src/pages/SchemeDetailPage.jsx) & [DocumentTrackerPage.jsx](file:///d:/PROGRAMING%20FILE/YOJANASETU/frontend/src/pages/DocumentTrackerPage.jsx) to show shared notes once above the list (per-item display preserved if values differ). |
| Mobile (`390px`) `"Search & filters"` label wrapped to two lines beside action buttons | Low (Visual polish) | Added `flexWrap: "wrap"` and `whiteSpace: "nowrap"` to filter header in [DiscoveryPage.jsx](file:///d:/PROGRAMING%20FILE/YOJANASETU/frontend/src/pages/DiscoveryPage.jsx). |
| Desktop Readiness status badge wrapped below header subtitle | Low (Visual polish) | Wrapped `<SectionHeader>` in `flex: "1 1 320px"` container in [ReadinessPage.jsx](file:///d:/PROGRAMING%20FILE/YOJANASETU/frontend/src/pages/ReadinessPage.jsx) so the badge aligns top-right cleanly on desktop. |

---

## 10. Frontend Test Results

- Command: `npm.cmd test` (`vitest run`)
- **Result:** **17 passed, 0 failed** (`8.74s`, 1 test file).

---

## 11. Backend Test Results

- Command: `pytest -v`
- **Result:** **108 passed, 0 failed** (`3.95s`, 2 pre-existing benign Starlette deprecation warnings for `httpx` and `HTTP_422_UNPROCESSABLE_ENTITY`).

---

## 12. Production Build Result

- Command: `npm.cmd run build` (`vite v6.4.6`)
- **Result:** **Passed in 2.58s** (`61 modules transformed`; `dist/index.html` `1.50 kB`, CSS `31.12 kB`, JS `376.67 kB`).

---

## 13. Remaining Limitations & Source-Data Caveats (Unmodified per Rules)

1. **Source workbook notes preserved verbatim:** `MH-0001` description contains the source note `"Source benefit and document text is wrong; verify."` and `CEN-0014` description notes discontinuation from Kharif 2016 despite master status `Active` — preserved untouched because V5 source Excel files and DB records are read-only in this phase.
2. **Unmapped optional V5 records:** 8 schemes have no usable eligibility criteria after boilerplate exclusion, 7 schemes have no mapped document row, and 1 scheme (`CEN-0042`) is `verified: false`. All render honest citizen-facing guidance with no broken cards.
3. **Document dependency graphs:** The V5 dataset does not provide verified prerequisite dependency graphs, so no dependency chains are fabricated or displayed.
4. **Profile validation route:** `ProfilePage.jsx` continues to call stateless `POST /api/v1/profile/validate`; all scheme, eligibility, document, and readiness flows use V5 APIs exclusively.
5. **Remote Supabase latency under burst traffic:** Concurrent sequential 249-request sweeps hit a transient 15s read timeout once (resolved cleanly on retry with 25s timeout); normal interactive browsing remained responsive with zero errors.
6. **Screenshot note:** `desktop_documents.png` captured during the quick-loading transition window; `mobile_documents.png` and `desktop_readiness.png` verify the full loaded 37-document `CEN-0024` tracker and readiness summary visually.
