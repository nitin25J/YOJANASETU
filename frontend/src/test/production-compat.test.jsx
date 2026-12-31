import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AppPreferencesProvider } from "../context/AppPreferencesContext";
import {
  GEOGRAPHY_META,
  VERIFICATION_LABELS,
  formatCategory,
  formatStateCode,
} from "../lib/constants";
import {
  cleanText,
  extractSharedDocumentNotes,
  formatRequirementLabel,
} from "../lib/displayUtils";
import {
  clearDocumentStatuses,
  loadDocumentStatuses,
  loadEligibilityChecklist,
  loadProfile,
  saveDocumentStatuses,
  saveEligibilityChecklist,
  saveProfile,
} from "../lib/storage";
import { V5ApiError, v5Api } from "../lib/v5Api";
import {
  evaluateDocumentSummary,
  evaluateEligibilitySummary,
  evaluateProfileCompletion,
  normalizeDocumentList,
} from "../lib/v5Readiness";

function mockJson(body, ok = true, status = 200) {
  return Promise.resolve({
    ok,
    status,
    json: () => Promise.resolve(body),
  });
}

function renderApp(initialEntries) {
  return render(
    <AppPreferencesProvider>
      <MemoryRouter initialEntries={initialEntries}>
        <AppRoutes />
      </MemoryRouter>
    </AppPreferencesProvider>,
  );
}

const NINE_DOCS = Array.from({ length: 9 }, (_, i) => ({
  document_id: `CEN-0006-D0${i + 1}`,
  document_name: `Supporting Document ${i + 1}`,
  description: `Issued document item ${i + 1}.`,
  requirement_type: i === 0 ? "MANDATORY" : "CONDITIONAL",
  applicable_condition: "Shared State/UT applicability condition.",
  issuing_authority: "Shared issuing authority.",
  status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
}));

describe("Production Compatibility Regression Suite", () => {
  beforeEach(() => {
    window.sessionStorage.clear();
    window.localStorage.clear();
    vi.stubGlobal("fetch", vi.fn(() => mockJson({ status: "ok" })));
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("enforces safeguarded contracts for all six frontend/src/lib modules", async () => {
    // 1. displayUtils placeholder stripping, badge objects, shared notes
    for (const ph of ["", "NULL", "None", "N/A", "Not Required", "NOT_VERIFIED", "NOT_RESEARCHED", "-"]) {
      expect(cleanText(ph)).toBe("");
    }
    expect(formatRequirementLabel("MANDATORY")).toEqual({ label: "Required", tone: "navy" });
    expect(formatRequirementLabel("CONDITIONAL")).toEqual({ label: "If applicable", tone: "teal" });
    expect(formatRequirementLabel("OPTIONAL")).toEqual({ label: "Optional", tone: "neutral" });
    expect(formatRequirementLabel("INFO")).toEqual({ label: "Information", tone: "neutral" });
    expect(formatRequirementLabel("NULL")).toBeNull();
    expect(extractSharedDocumentNotes(NINE_DOCS)).toEqual({
      sharedCondition: "Shared State/UT applicability condition.",
      sharedAuthority: "Shared issuing authority.",
    });

    // 2. normalizeDocumentList preserves canonical document fields and strips placeholders
    const normalized = normalizeDocumentList([
      ...NINE_DOCS.slice(0, 2),
      { document_id: "DROP", document_name: "NULL" },
    ]);
    expect(normalized).toHaveLength(2);
    expect(normalized[0]).toMatchObject({
      document_id: "CEN-0006-D01",
      document_name: "Supporting Document 1",
      requirement_type: "MANDATORY",
      applicable_condition: "Shared State/UT applicability condition.",
      issuing_authority: "Shared issuing authority.",
    });

    // 3. evaluateDocumentSummary returns full contract & excludes NOT_SURE from haveIt
    const docSummary = evaluateDocumentSummary(NINE_DOCS, {
      "CEN-0006-D01": "HAVE_IT",
      "CEN-0006-D02": "NEED_TO_OBTAIN",
      "CEN-0006-D03": "NOT_SURE",
    });
    expect(docSummary).toEqual({
      hasDocuments: true,
      total: 9,
      haveIt: 1,
      needToObtain: 1,
      notSure: 1,
      unmarked: 6,
      markedCount: 3,
      remainingActions: 8,
      allMarked: false,
      allMarkedHaveIt: false,
    });
    expect(evaluateDocumentSummary([], {}).hasDocuments).toBe(false);

    // 4. evaluateProfileCompletion always returns requiredComplete & missingRequired array
    const emptyProfile = evaluateProfileCompletion({});
    expect(emptyProfile.totalCoreFields).toBe(10);
    expect(emptyProfile.answeredCount).toBe(0);
    expect(emptyProfile.requiredComplete).toBe(false);
    expect(emptyProfile.missingRequired).toEqual([
      "Age",
      "Residential state / UT",
      "District",
    ]);
    expect(Array.isArray(emptyProfile.missingOptional)).toBe(true);

    const basicProfile = evaluateProfileCompletion({ age: "22", state: "MH", district: "Pune" });
    expect(basicProfile.requiredComplete).toBe(true);
    expect(basicProfile.missingRequired).toEqual([]);
    expect(basicProfile.answeredCount).toBe(3);

    // 5. evaluateEligibilitySummary accepts 3 args and evaluates AND/OR via group_operator
    const eligSummary = evaluateEligibilitySummary(
      [
        { criterion_id: "c1", criterion_text: "Indian citizen", group_id: "g_and", group_operator: "AND" },
        { criterion_id: "c2", criterion_text: "Income limit", group_id: "g_and", group_operator: "AND" },
        { criterion_id: "c3", criterion_text: "Degree", group_id: "g_or", group_operator: "OR" },
        { criterion_id: "c4", criterion_text: "Diploma", group_id: "g_or", group_operator: "OR" },
      ],
      [
        { group_id: "g_and", group_label: "Core", group_operator: "AND", criterion_ids: ["c1", "c2"] },
        { group_id: "g_or", group_label: "Course", group_operator: "OR", criterion_ids: ["c3", "c4"] },
      ],
      { c1: true, c2: true, c3: true },
    );
    expect(eligSummary.hasCriteria).toBe(true);
    expect(eligSummary.totalCriteria).toBe(4);
    expect(eligSummary.confirmedCount).toBe(3);
    expect(eligSummary.remainingCount).toBe(1);
    expect(eligSummary.completedGroupsCount).toBe(2);
    expect(eligSummary.totalGroupsCount).toBe(2);
    expect(eligSummary.allGroupsComplete).toBe(true);

    // 6. storage.js preserves canonical sessionStorage keys and per-scheme isolation
    saveProfile({ age: "25", state: "MH" });
    expect(JSON.parse(window.sessionStorage.getItem("yojanasetu_profile_v1"))).toEqual({
      age: "25",
      state: "MH",
    });
    expect(loadProfile()).toEqual({ age: "25", state: "MH" });

    saveDocumentStatuses("CEN-0006", { "CEN-0006-D01": "HAVE_IT" });
    saveDocumentStatuses("CEN-0038", { "CEN-0038-D01": "NEED_TO_OBTAIN" });
    expect(JSON.parse(window.sessionStorage.getItem("yojanasetu_doc_statuses_v1"))).toEqual({
      "CEN-0006": { "CEN-0006-D01": "HAVE_IT" },
      "CEN-0038": { "CEN-0038-D01": "NEED_TO_OBTAIN" },
    });
    clearDocumentStatuses("CEN-0006");
    expect(loadDocumentStatuses("CEN-0006")).toEqual({});
    expect(loadDocumentStatuses("CEN-0038")).toEqual({ "CEN-0038-D01": "NEED_TO_OBTAIN" });

    saveEligibilityChecklist("CEN-0006", { c1: true });
    expect(JSON.parse(window.sessionStorage.getItem("yojanasetu_v5_eligibility_v1"))).toEqual({
      "CEN-0006": { c1: true },
    });
    expect(loadEligibilityChecklist("CEN-0006")).toEqual({ c1: true });

    // 7. constants.js metadata and badge tones intact
    expect(GEOGRAPHY_META.total_states_and_uts).toBeGreaterThan(0);
    expect(VERIFICATION_LABELS.VERIFIED.tone).toBe("ok");
    expect(VERIFICATION_LABELS.NEEDS_REVIEW.tone).toBe("amber");
    expect(VERIFICATION_LABELS.CONFLICT_FOUND.tone).toBe("red");
    expect(formatCategory("social_welfare")).toBe("Social & Welfare");
    expect(formatStateCode("MH")).toContain("Maharashtra");

    // 8. v5Api uses exclusively /api/v1/v5/schemes* and sanitizes errors
    global.fetch.mockImplementation((url) => {
      if (String(url).includes("MISSING")) {
        return mockJson({ detail: "internal sql detail" }, false, 404);
      }
      if (String(url).includes("ERR500")) {
        return mockJson({ detail: "psycopg secret stack" }, false, 500);
      }
      return mockJson({ schemes: [] });
    });

    await v5Api.listSchemes({ page: 1, page_size: 100 });
    await v5Api.getScheme("CEN-0006");
    await v5Api.getEligibility("CEN-0006");
    await v5Api.getDocuments("CEN-0006");
    for (const [calledUrl] of global.fetch.mock.calls) {
      expect(String(calledUrl)).toMatch(/^\/api\/v1\/v5\/schemes/);
    }
    await expect(v5Api.getScheme("MISSING")).rejects.toThrow(V5ApiError);
    await expect(v5Api.getScheme("ERR500")).rejects.toThrow(
      "Unable to load scheme information right now. Please try again shortly.",
    );
  });

  it("renders all 9 documents on Document Tracker and tracks statuses (never showing empty notice)", async () => {
    const user = userEvent.setup();
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/health")) return mockJson({ status: "ok" });
      if (s.endsWith("/api/v1/v5/schemes/CEN-0006/documents")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Agricultural Extension",
          checklist_title: "Identity and Supporting Documents",
          documents: NINE_DOCS,
          status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
        });
      }
      return mockJson({
        scheme_id: "CEN-0006",
        scheme_name: "Agricultural Extension",
        verified: true,
      });
    });

    const { container } = renderApp(["/schemes/CEN-0006/documents"]);
    await waitFor(() => {
      expect(container.querySelectorAll(".doc-row")).toHaveLength(9);
    });
    expect(
      screen.queryByText(/No document checklist items are currently listed for this scheme/i),
    ).not.toBeInTheDocument();
    expect(screen.getByText("Supporting Document 1")).toBeInTheDocument();
    expect(screen.getByText("Supporting Document 9")).toBeInTheDocument();
    expect(screen.getByText("Required")).toBeInTheDocument();
    expect(screen.getAllByText("If applicable")).toHaveLength(8);

    // Toggle status persists under canonical sessionStorage key
    const firstGroup = screen.getByRole("group", { name: "Status for Supporting Document 1" });
    await user.click(firstGroup.querySelectorAll("button")[0]);
    const saved = JSON.parse(window.sessionStorage.getItem("yojanasetu_doc_statuses_v1"));
    expect(saved["CEN-0006"]["CEN-0006-D01"]).toBe("HAVE_IT");
  });

  it("shows empty-checklist notice only when API returns zero usable documents", async () => {
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/health")) return mockJson({ status: "ok" });
      if (s.endsWith("/documents")) {
        return mockJson({
          scheme_id: "EMPTY-01",
          scheme_name: "Empty Docs Scheme",
          documents: [{ document_id: "x1", document_name: "NULL" }],
        });
      }
      return mockJson({ scheme_id: "EMPTY-01", scheme_name: "Empty Docs Scheme" });
    });

    renderApp(["/schemes/EMPTY-01/documents"]);
    await waitFor(() => {
      expect(
        screen.getByText(/No document checklist items are currently listed for this scheme/i),
      ).toBeInTheDocument();
    });
  });

  it("renders Readiness Summary safely for an incomplete/empty profile without crashing", async () => {
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/health")) return mockJson({ status: "ok" });
      if (s.endsWith("/eligibility")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Agricultural Extension",
          criteria: [
            { criterion_id: "c1", criterion_text: "Indian farmer", group_id: "core", group_operator: "AND" },
          ],
          criteria_groups: [
            { group_id: "core", group_label: "Core Requirements", group_operator: "AND", criterion_ids: ["c1"] },
          ],
        });
      }
      if (s.endsWith("/documents")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Agricultural Extension",
          documents: NINE_DOCS,
        });
      }
      return mockJson({
        scheme_id: "CEN-0006",
        scheme_name: "Agricultural Extension",
        verified: true,
      });
    });

    renderApp(["/schemes/CEN-0006/readiness"]);
    await waitFor(() => {
      expect(screen.getByText(/Readiness summary · Agricultural Extension/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/Something went wrong/i)).not.toBeInTheDocument();
    expect(screen.getByText("0 / 10")).toBeInTheDocument();
    expect(screen.getByText("0 / 1")).toBeInTheDocument();
    expect(screen.getByText("0 / 9")).toBeInTheDocument();
    expect(screen.getByText("Age, Residential state / UT, District")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Update document statuses" })).toHaveAttribute(
      "href",
      "/schemes/CEN-0006/documents",
    );
    expect(screen.getByRole("link", { name: "Back to scheme overview" })).toHaveAttribute(
      "href",
      "/schemes/CEN-0006",
    );
  });
});
