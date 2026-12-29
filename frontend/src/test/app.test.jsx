import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useNavigate } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";

function mockJson(body, ok = true, status = 200) {
  return Promise.resolve({
    ok,
    status,
    json: () => Promise.resolve(body),
  });
}

describe("YOJANASETU Frontend", () => {
  beforeEach(() => {
    window.sessionStorage.clear();
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders redesigned landing page hero, interactive How-it-works cards, and trust principles", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(
      screen.getByRole("heading", { name: /Government schemes, made easier\./i }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Build Your Profile" })).toHaveAttribute("href", "/profile");
    expect(screen.getByRole("link", { name: "Explore Schemes" })).toHaveAttribute("href", "/discover");

    // How-it-works section & exactly 3 linked rectangular cards
    expect(
      screen.getByRole("heading", { name: /Easy steps to discover and prepare for Government Schemes/i }),
    ).toBeInTheDocument();
    const card1 = screen.getByRole("link", { name: /Enter Details/i });
    const card2 = screen.getByRole("link", { name: /Search & Discover/i });
    const card3 = screen.getByRole("link", { name: /Select & Apply/i });
    expect(card1).toHaveAttribute("href", "/profile");
    expect(card2).toHaveAttribute("href", "/discover");
    expect(card3).toHaveAttribute("href", "/discover");

    // Preserved trust principles
    expect(screen.getByText(/No silent eligibility guesses/i)).toBeInTheDocument();
    expect(screen.getByText(/Private by design/i)).toBeInTheDocument();
  });

  it("supports multi-step profile flow, sessionStorage persistence, and validation feedback", async () => {
    const user = userEvent.setup();
    global.fetch.mockImplementationOnce(() =>
      mockJson({
        valid: false,
        normalized_profile: { state: "MH", district: "Bhopal", income_currency: "INR", income_period: "ANNUAL" },
        missing_fields: ["age"],
        unknown_fields: ["age"],
        conflicts: [
          {
            fields: ["state", "district"],
            code: "STATE_DISTRICT_MISMATCH",
            message: "District 'Bhopal' is located in Madhya Pradesh (MP), conflicting with Maharashtra (MH).",
          },
        ],
        validation_errors: [],
        next_action: "Resolve the conflicting state/district information.",
      }),
    );

    render(
      <MemoryRouter initialEntries={["/profile"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await user.type(screen.getByLabelText(/Age/i), "30");
    await user.selectOptions(screen.getByLabelText(/Residential state/i), "MH");
    // Enter a conflicting district via "Other / Not listed" to confirm backend conflict handling still works
    await user.click(screen.getByRole("combobox", { name: /District/i }));
    await user.click(screen.getByRole("option", { name: "Other / Not listed" }));
    await user.type(screen.getByLabelText(/Enter your district name/i), "Bhopal");
    await user.click(screen.getByRole("button", { name: /4 Review & validate/i }));

    await waitFor(() => {
      expect(screen.getByText(/Conflicting information found/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText(/Bhopal/i).length).toBeGreaterThanOrEqual(2);
    expect(screen.getByRole("button", { name: /Discover schemes/i })).toBeDisabled();
    expect(JSON.parse(window.sessionStorage.getItem("yojanasetu_profile_v1")).state).toBe("MH");
  });

  it("loads V5 Scheme Discovery exclusively and renders null-free cards without diagnostics", async () => {
    const user = userEvent.setup();
    window.sessionStorage.setItem(
      "yojanasetu_profile_v1",
      JSON.stringify({ state: "MH" }),
    );
    global.fetch.mockImplementation((url) => {
      if (String(url).includes("search=kisan")) {
        return mockJson({
          schemes: [
            {
              scheme_id: "CEN-0038",
              scheme_name: "PM-KISAN",
              level: "CENTRAL",
              applicable_states: ["ALL"],
              category: "agriculture",
              description: "Direct income support for landholding farmer families.",
              verified: true,
              benefit_count: 1,
            },
          ],
          total: 1,
          page: 1,
          page_size: 12,
          total_pages: 1,
        });
      }
      if (String(url).includes("page=2")) {
        return mockJson({
          schemes: [
            {
              scheme_id: "MH-0001",
              scheme_name: "Maharashtra State Scholarship",
              level: "STATE",
              applicable_states: ["MH"],
              category: "education",
              description: "Higher education tuition support.",
              verified: true,
              benefit_count: 2,
            },
          ],
          total: 13,
          page: 2,
          page_size: 12,
          total_pages: 2,
        });
      }
      return mockJson({
        schemes: [
          {
            scheme_id: "CEN-0038",
            scheme_name: "Pradhan Mantri Kisan Samman Nidhi",
            level: "CENTRAL",
            applicable_states: ["ALL"],
            category: "agriculture",
            description: "Direct income support for farmer families.",
            verified: true,
            benefit_count: 2,
          },
          {
            scheme_id: "CEN-0042",
            scheme_name: "Paramparagat Krishi Vikas Yojana",
            level: "CENTRAL",
            applicable_states: ["ALL"],
            category: "agriculture",
            description: "Organic farming promotion programme.",
            verified: false,
            benefit_count: 0,
          },
        ],
        total: 13,
        page: 1,
        page_size: 12,
        total_pages: 2,
      });
    });

    render(
      <MemoryRouter initialEntries={["/discover"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("Pradhan Mantri Kisan Samman Nidhi")).toBeInTheDocument();
    });

    // Exclusively V5 endpoint with profile state pre-populated
    const firstUrl = String(global.fetch.mock.calls[0][0]);
    expect(firstUrl).toContain("/api/v1/v5/schemes");
    expect(firstUrl).toContain("state=MH");
    expect(firstUrl).not.toContain("/discovery");

    // Card content: verified badge only when verified === true; no NOT_VERIFIED / % / diagnostics
    expect(screen.getByText("CEN-0038")).toBeInTheDocument();
    expect(screen.getByText("2 benefits available")).toBeInTheDocument();
    expect(screen.getByText("Paramparagat Krishi Vikas Yojana")).toBeInTheDocument();
    expect(screen.getAllByText("Verified")).toHaveLength(2); // 1 dropdown option + 1 verified card badge
    expect(screen.queryByText(/NOT_VERIFIED/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/NULL/)).not.toBeInTheDocument();
    expect(screen.queryByText(/N\/A/)).not.toBeInTheDocument();
    expect(screen.queryByText(/%/)).not.toBeInTheDocument();

    // Pagination Next -> page 2
    await user.click(screen.getByRole("button", { name: "Next" }));
    await waitFor(() => {
      expect(screen.getByText("Maharashtra State Scholarship")).toBeInTheDocument();
    });
    expect(screen.getByText("State · Maharashtra")).toBeInTheDocument();

    // All 5 filters pass clean V5 query params
    await user.selectOptions(screen.getByLabelText("Level"), "CENTRAL");
    await user.selectOptions(screen.getByLabelText("Category"), "agriculture");
    await user.selectOptions(screen.getByLabelText("Verification"), "verified");
    await user.type(screen.getByLabelText("Search"), "kisan");

    await waitFor(() => {
      expect(
        global.fetch.mock.calls.some(([u]) => {
          const s = String(u);
          return (
            s.includes("/api/v1/v5/schemes") &&
            s.includes("search=kisan") &&
            s.includes("level=CENTRAL") &&
            s.includes("category=agriculture") &&
            s.includes("verification=verified") &&
            s.includes("page=1")
          );
        }),
      ).toBe(true);
    });

    // Reset filters clears inputs cleanly
    await user.click(screen.getByRole("button", { name: "Reset filters" }));
    expect(screen.getByLabelText("Search")).toHaveValue("");
    expect(screen.getByLabelText("Level")).toHaveValue("");
    expect(screen.getByLabelText("State")).toHaveValue("");
    expect(screen.getByLabelText("Category")).toHaveValue("");
    expect(screen.getByLabelText("Verification")).toHaveValue("");

    // Hide / Show filters toggle works
    await user.click(screen.getByRole("button", { name: "Hide filters" }));
    expect(screen.getByRole("button", { name: "Show filters" })).toHaveAttribute(
      "aria-expanded",
      "false",
    );
  });

  it("shows empty and retryable error states on V5 Scheme Discovery", async () => {
    const user = userEvent.setup();
    global.fetch
      .mockImplementationOnce(() => mockJson({ detail: "boom" }, false, 500))
      .mockImplementationOnce(() =>
        mockJson({ schemes: [], total: 0, page: 1, page_size: 12, total_pages: 0 }),
      );

    render(
      <MemoryRouter initialEntries={["/discover"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("Unable to load schemes")).toBeInTheDocument();
    });
    expect(screen.queryByText(/boom/i)).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Try again/i }));
    await waitFor(() => {
      expect(screen.getByText("No schemes match these filters")).toBeInTheDocument();
    });
  });

  it("renders V5 Scheme Overview with benefits, AND/OR interactive checklist persistence, docs preview, steps, and official links", async () => {
    const user = userEvent.setup();
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/api/v1/v5/schemes/CEN-0006/eligibility")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Post-Matric Scholarship",
          criteria: [
            {
              criterion_id: "c1",
              label: "Domicile",
              criterion_text: "Are you a resident of India?",
              group_id: "grp_and",
              group_operator: "AND",
            },
            {
              criterion_id: "c2",
              label: "Age limit",
              criterion_text: "Are you between 18 and 30 years old?",
              group_id: "grp_and",
              group_operator: "AND",
            },
            {
              criterion_id: "c3",
              label: "Course option A",
              criterion_text: "Are you enrolled in a degree course?",
              group_id: "grp_or",
              group_operator: "OR",
            },
            {
              criterion_id: "c4",
              label: "Course option B",
              criterion_text: "Are you enrolled in a diploma course?",
              group_id: "grp_or",
              group_operator: "OR",
            },
          ],
          criteria_groups: [
            {
              group_id: "grp_and",
              group_label: "Basic requirements",
              group_operator: "AND",
              criterion_ids: ["c1", "c2"],
            },
            {
              group_id: "grp_or",
              group_label: "Course eligibility",
              group_operator: "OR",
              criterion_ids: ["c3", "c4"],
            },
          ],
          eligibility_evaluation_allowed: false,
        });
      }
      if (s.endsWith("/api/v1/v5/schemes/CEN-0006/documents")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Post-Matric Scholarship",
          documents: [
            {
              document_id: "d1",
              document_name: "Income Certificate",
              description: "Issued by Tahsildar office.",
              requirement_type: "MANDATORY",
              issuing_authority: "Revenue Department",
            },
            {
              document_id: "d2",
              document_name: "NULL",
              description: "Not Required",
            },
          ],
        });
      }
      return mockJson({
        scheme_id: "CEN-0006",
        scheme_name: "Post-Matric Scholarship",
        level: "CENTRAL",
        applicable_states: ["ALL"],
        category: "education",
        description: "Financial aid for higher secondary and college students.",
        verified: true,
        scheme_status: "ACTIVE",
        last_verified_date: "2026-12-28",
        benefits: [
          {
            benefit_id: "b1",
            title: "Maintenance allowance",
            description: "Annual allowance paid directly to student.",
            amount: "12000",
            unit: "INR",
            frequency: "Annual",
          },
          {
            benefit_id: "b_empty",
            title: "NULL",
            description: "N/A",
            amount: "",
          },
        ],
        application_steps: [
          {
            step_id: "s2",
            step_order: 2,
            title: "Submit online form",
            instructions: "Complete and submit on NSP.",
            portal_name: "National Scholarship Portal",
            url: "https://scholarships.gov.in",
          },
          {
            step_id: "s1",
            step_order: 1,
            title: "Register account",
            instructions: "Create your applicant account.",
            url: "javascript:alert(1)",
          },
        ],
        official_sources: {
          official_information_url: "https://scholarships.gov.in/info",
          official_guidelines_url: "NULL",
          bad_url: "javascript:alert(2)",
        },
        eligibility_evaluation_allowed: false,
      });
    });

    const { unmount } = render(
      <MemoryRouter initialEntries={["/schemes/CEN-0006"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Post-Matric Scholarship" })).toBeInTheDocument();
    });

    // Only V5 endpoints hit
    for (const [calledUrl] of global.fetch.mock.calls) {
      expect(String(calledUrl)).toContain("/api/v1/v5/schemes/CEN-0006");
    }

    // Benefits (empty/placeholder benefit dropped)
    expect(screen.getByText("Maintenance allowance")).toBeInTheDocument();
    expect(screen.getByText("INR 12000")).toBeInTheDocument();
    expect(screen.getByText("Annual")).toBeInTheDocument();

    // Exact checklist heading & description + initial incomplete message
    expect(screen.getByRole("heading", { name: "Check your eligibility" })).toBeInTheDocument();
    expect(
      screen.getByText("Review the requirements below. Tick each box when you confirm that you meet the requirement."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Review and confirm the remaining requirements to complete your self-assessment."),
    ).toBeInTheDocument();

    // AND/OR interaction: tick only 1 AND item -> still incomplete
    const c1 = screen.getByLabelText(/Are you a resident of India\?/i);
    const c2 = screen.getByLabelText(/Are you between 18 and 30 years old\?/i);
    const c3 = screen.getByLabelText(/Are you enrolled in a degree course\?/i);
    await user.click(c1);
    expect(
      screen.getByText("Review and confirm the remaining requirements to complete your self-assessment."),
    ).toBeInTheDocument();

    // Tick 2nd AND item + 1 of 2 OR items -> complete!
    await user.click(c2);
    await user.click(c3);
    expect(
      screen.getByText(
        "You have confirmed all the listed requirements in your self-assessment. Final eligibility is subject to verification by the relevant government authority.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/%/)).not.toBeInTheDocument();

    // Documents preview drops placeholder row & keeps Track Required Documents route
    expect(screen.getByText("Income Certificate")).toBeInTheDocument();
    expect(screen.getByText("Required")).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /Track Required Documents/i })[0]).toHaveAttribute(
      "href",
      "/schemes/CEN-0006/documents",
    );
    expect(screen.getByRole("link", { name: /Check Readiness Summary/i })).toHaveAttribute(
      "href",
      "/schemes/CEN-0006/readiness",
    );

    // Application steps rendered in step_order (Register account before Submit online form)
    const step1El = screen.getByText("Register account");
    const step2El = screen.getByText("Submit online form");
    expect(step1El.compareDocumentPosition(step2El) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

    // Official sources render safe HTTPS links only
    const infoLink = screen.getByRole("link", { name: /Open link/i });
    expect(infoLink).toHaveAttribute("href", "https://scholarships.gov.in/info");
    expect(infoLink).toHaveAttribute("target", "_blank");
    expect(infoLink).toHaveAttribute("rel", "noopener noreferrer");

    // Zero placeholder/unsafe text leaked
    expect(screen.queryByText("NULL")).not.toBeInTheDocument();
    expect(screen.queryByText("Not Required")).not.toBeInTheDocument();
    expect(screen.queryByText("N/A")).not.toBeInTheDocument();

    // Remount confirms sessionStorage persistence per scheme
    unmount();
    render(
      <MemoryRouter initialEntries={["/schemes/CEN-0006"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByLabelText(/Are you a resident of India\?/i)).toBeChecked();
    });
    expect(screen.getByLabelText(/Are you enrolled in a degree course\?/i)).toBeChecked();

    // Reset checklist clears state and sessionStorage
    await user.click(screen.getByRole("button", { name: "Reset checklist" }));
    expect(screen.getByLabelText(/Are you a resident of India\?/i)).not.toBeChecked();
    expect(
      screen.getByText("Review and confirm the remaining requirements to complete your self-assessment."),
    ).toBeInTheDocument();
  });

  it("handles zero criteria, empty documents, and partial API failure gracefully on V5 Overview", async () => {
    const user = userEvent.setup();
    let eligCallCount = 0;
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/eligibility")) {
        eligCallCount += 1;
        if (eligCallCount === 1) {
          return mockJson({ detail: "server failure" }, false, 500);
        }
        return mockJson({
          scheme_id: "MP-0001",
          scheme_name: "MP Test Scheme",
          criteria: [],
          criteria_groups: [],
          eligibility_evaluation_allowed: false,
        });
      }
      if (s.endsWith("/documents")) {
        return mockJson({
          scheme_id: "MP-0001",
          scheme_name: "MP Test Scheme",
          documents: [],
        });
      }
      return mockJson({
        scheme_id: "MP-0001",
        scheme_name: "MP Test Scheme",
        level: "STATE",
        applicable_states: ["MP"],
        category: "social_welfare",
        description: "State welfare programme.",
        verified: false,
        benefits: [],
        application_steps: [],
        official_sources: {
          official_information_url: "https://mp.gov.in/scheme",
        },
        eligibility_evaluation_allowed: false,
      });
    });

    render(
      <MemoryRouter initialEntries={["/schemes/MP-0001"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    // Overview still renders cleanly even when /eligibility failed
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "MP Test Scheme" })).toBeInTheDocument();
    });
    expect(screen.getByText("State welfare programme.")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toBeInTheDocument();
    // Empty optional sections omitted; Track Required Documents still reachable
    expect(screen.queryByRole("heading", { name: "Benefits" })).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Application instructions" })).not.toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /Track Required Documents/i })[0]).toHaveAttribute(
      "href",
      "/schemes/MP-0001/documents",
    );

    // Retry eligibility -> resolves cleanly to zero-criteria official guidelines guidance
    await user.click(screen.getByRole("button", { name: "Try again" }));
    await waitFor(() => {
      expect(
        screen.getByText("Please review the official scheme guidelines before proceeding."),
      ).toBeInTheDocument();
    });
    expect(screen.getByRole("link", { name: /Official Scheme Information/i })).toHaveAttribute(
      "href",
      "https://mp.gov.in/scheme",
    );
  });

  it("renders V5 Document Tracker with HAVE_IT / NEED_TO_OBTAIN / NOT_SURE, conditional labels, persistence, and cross-scheme isolation", async () => {
    const user = userEvent.setup();
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.includes("/CEN-0038/documents")) {
        return mockJson({
          scheme_id: "CEN-0038",
          scheme_name: "PM-KISAN",
          checklist_title: "Applicant Documents",
          documents: [
            {
              document_id: "CEN-0038-D01",
              document_name: "Aadhaar Card",
              description: "Identity proof",
              requirement_type: "MANDATORY",
              applicable_condition: "Applicable to all applicants.",
              issuing_authority: "UIDAI",
              status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
            },
            {
              document_id: "CEN-0038-D02",
              document_name: "Caste Certificate",
              description: "NULL",
              requirement_type: "CONDITIONAL",
              applicable_condition: "Applies only to SC/ST applicants.",
              status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
            },
            {
              document_id: "CEN-0038-D03",
              document_name: "Land Record",
              requirement_type: "CONDITIONAL",
              status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
            },
            {
              document_id: "CEN-0038-D04",
              document_name: "N/A",
            },
          ],
          status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
        });
      }
      if (s.includes("/CEN-0006/documents")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Post-Matric Scholarship",
          documents: [
            {
              document_id: "CEN-0006-D01",
              document_name: "Income Certificate",
              requirement_type: "MANDATORY",
              status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
            },
          ],
          status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
        });
      }
      return mockJson({
        scheme_id: s.includes("CEN-0006") ? "CEN-0006" : "CEN-0038",
        scheme_name: s.includes("CEN-0006") ? "Post-Matric Scholarship" : "PM-KISAN",
        verified: true,
        official_sources: { official_information_url: "https://pmkisan.gov.in" },
      });
    });

    const first = render(
      <MemoryRouter initialEntries={["/schemes/CEN-0038/documents"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("Aadhaar Card")).toBeInTheDocument();
    });

    // Exclusively V5 endpoints called
    for (const [calledUrl] of global.fetch.mock.calls) {
      expect(String(calledUrl)).toContain("/api/v1/v5/schemes/");
    }

    // Requirement types respected (conditional never marked Required)
    expect(screen.getByText("Required")).toBeInTheDocument();
    expect(screen.getAllByText("If applicable")).toHaveLength(2);
    expect(screen.getByText("Applies only to SC/ST applicants.")).toBeInTheDocument();
    expect(
      screen.getByText(
        "Check the official scheme guidelines to confirm whether this document applies to you.",
      ),
    ).toBeInTheDocument();

    // No placeholders or diagnostic labels leaked
    expect(screen.queryByText("NULL")).not.toBeInTheDocument();
    expect(screen.queryByText("N/A")).not.toBeInTheDocument();
    expect(screen.queryByText(/NOT_RESEARCHED/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/NOT_VERIFIED/i)).not.toBeInTheDocument();

    // Mark all 3 statuses: HAVE_IT, NEED_TO_OBTAIN, NOT_SURE
    const aadhaarGroup = screen.getByRole("group", { name: "Status for Aadhaar Card" });
    const casteGroup = screen.getByRole("group", { name: "Status for Caste Certificate" });
    const landGroup = screen.getByRole("group", { name: "Status for Land Record" });

    await user.click(aadhaarGroup.querySelectorAll("button")[0]); // HAVE_IT
    await user.click(casteGroup.querySelectorAll("button")[1]); // NEED_TO_OBTAIN
    await user.click(landGroup.querySelectorAll("button")[2]); // NOT_SURE

    const saved = JSON.parse(window.sessionStorage.getItem("yojanasetu_doc_statuses_v1"));
    expect(saved["CEN-0038"]).toEqual({
      "CEN-0038-D01": "HAVE_IT",
      "CEN-0038-D02": "NEED_TO_OBTAIN",
      "CEN-0038-D03": "NOT_SURE",
    });

    // Remount (simulate refresh) restores selections
    first.unmount();
    const second = render(
      <MemoryRouter initialEntries={["/schemes/CEN-0038/documents"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText("Aadhaar Card")).toBeInTheDocument();
    });
    expect(
      screen.getByRole("group", { name: "Status for Aadhaar Card" }).querySelectorAll("button")[0],
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("group", { name: "Status for Caste Certificate" }).querySelectorAll("button")[1],
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      screen.getByRole("group", { name: "Status for Land Record" }).querySelectorAll("button")[2],
    ).toHaveAttribute("aria-pressed", "true");
    second.unmount();

    // Switch to another scheme and mark/reset without erasing CEN-0038
    render(
      <MemoryRouter initialEntries={["/schemes/CEN-0006/documents"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText("Income Certificate")).toBeInTheDocument();
    });
    const incBtn = screen
      .getByRole("group", { name: "Status for Income Certificate" })
      .querySelectorAll("button")[0];
    expect(incBtn).toHaveAttribute("aria-pressed", "false");
    await user.click(incBtn);
    await user.click(screen.getByRole("button", { name: "Reset tracker" }));

    const afterReset = JSON.parse(window.sessionStorage.getItem("yojanasetu_doc_statuses_v1"));
    expect(afterReset["CEN-0006"]).toBeUndefined();
    expect(afterReset["CEN-0038"]).toEqual({
      "CEN-0038-D01": "HAVE_IT",
      "CEN-0038-D02": "NEED_TO_OBTAIN",
      "CEN-0038-D03": "NOT_SURE",
    });
  });

  it("synchronizes V5 Readiness Summary with profile, eligibility checklist, and document tracker without verdicts or %", async () => {
    window.sessionStorage.setItem(
      "yojanasetu_profile_v1",
      JSON.stringify({ age: "28", state: "MH", district: "Pune", occupation: "Student" }),
    );
    window.sessionStorage.setItem(
      "yojanasetu_v5_eligibility_v1",
      JSON.stringify({
        "CEN-0006": { c1: true, c2: true, c3: true },
        "CEN-0038": { x1: true },
      }),
    );
    window.sessionStorage.setItem(
      "yojanasetu_doc_statuses_v1",
      JSON.stringify({
        "CEN-0006": {
          d1: "HAVE_IT",
          d2: "NEED_TO_OBTAIN",
          d3: "NOT_SURE",
        },
      }),
    );

    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/api/v1/v5/schemes/CEN-0006/eligibility")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Post-Matric Scholarship",
          criteria: [
            { criterion_id: "c1", criterion_text: "Resident of India", group_id: "g_and", group_operator: "AND" },
            { criterion_id: "c2", criterion_text: "Age 18 to 30", group_id: "g_and", group_operator: "AND" },
            { criterion_id: "c3", criterion_text: "Degree course", group_id: "g_or", group_operator: "OR" },
            { criterion_id: "c4", criterion_text: "Diploma course", group_id: "g_or", group_operator: "OR" },
          ],
          criteria_groups: [
            { group_id: "g_and", group_label: "Core", group_operator: "AND", criterion_ids: ["c1", "c2"] },
            { group_id: "g_or", group_label: "Course", group_operator: "OR", criterion_ids: ["c3", "c4"] },
          ],
        });
      }
      if (s.endsWith("/api/v1/v5/schemes/CEN-0006/documents")) {
        return mockJson({
          scheme_id: "CEN-0006",
          scheme_name: "Post-Matric Scholarship",
          documents: [
            { document_id: "d1", document_name: "Aadhaar Card", requirement_type: "MANDATORY" },
            { document_id: "d2", document_name: "Income Certificate", requirement_type: "MANDATORY" },
            { document_id: "d3", document_name: "Bonafide", requirement_type: "CONDITIONAL" },
            { document_id: "d4", document_name: "Bank Passbook", requirement_type: "MANDATORY" },
          ],
        });
      }
      return mockJson({
        scheme_id: "CEN-0006",
        scheme_name: "Post-Matric Scholarship",
        verified: true,
        official_sources: { official_information_url: "https://scholarships.gov.in" },
      });
    });

    render(
      <MemoryRouter initialEntries={["/schemes/CEN-0006/readiness"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText(/Readiness summary · Post-Matric Scholarship/i)).toBeInTheDocument();
    });

    // Exclusively V5 endpoints called (never old /readiness/check or /eligibility/evaluate)
    for (const [calledUrl] of global.fetch.mock.calls) {
      expect(String(calledUrl)).toContain("/api/v1/v5/schemes/CEN-0006");
      expect(String(calledUrl)).not.toContain("/readiness/check");
      expect(String(calledUrl)).not.toContain("/eligibility/evaluate");
    }

    // Neutral status, zero verdicts, zero %
    expect(screen.getAllByText("Preparation in progress").length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText(/\bEligible\b/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/\bIneligible\b/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/%/)).not.toBeInTheDocument();

    // Profile: 4 / 10
    expect(screen.getByText("4 / 10")).toBeInTheDocument();
    expect(screen.getByText("Basic details complete")).toBeInTheDocument();

    // Eligibility self-check: 3 / 4 confirmed, both groups complete (AND 2/2, OR 1/2)
    expect(screen.getByText("3 / 4")).toBeInTheDocument();
    expect(screen.getByText("Self-check complete")).toBeInTheDocument();
    expect(screen.getAllByText("Complete")).toHaveLength(2);
    expect(screen.getByRole("link", { name: /Open eligibility checklist/i })).toHaveAttribute(
      "href",
      "/schemes/CEN-0006#eligibility-checklist-heading",
    );

    // Documents: ONLY 1 of 4 marked Have it (NOT_SURE strictly excluded from Have it!)
    expect(screen.getByText("1 / 4")).toBeInTheDocument();
    expect(screen.getByText("3 remaining")).toBeInTheDocument();
    const docProgress = screen.getByRole("progressbar", { name: /Documents marked Have it/i });
    expect(docProgress).toHaveAttribute("aria-valuenow", "1");
    expect(docProgress).toHaveAttribute("aria-valuemax", "4");
  });

  it("shows clean empty states on V5 Document Tracker and never marks missing criteria or profile-only as complete on Readiness", async () => {
    // All 10 profile fields completed — must STILL NOT mark overall preparation complete!
    window.sessionStorage.setItem(
      "yojanasetu_profile_v1",
      JSON.stringify({
        age: "25",
        state: "MP",
        district: "Bhopal",
        annual_family_income: "100000",
        household_size: "4",
        occupation: "Farmer",
        gender: "Male",
        marital_status: "Unmarried",
        education_level: "Undergraduate",
        disability_status: "No",
      }),
    );
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/documents")) {
        return mockJson({ scheme_id: "MP-0001", scheme_name: "MP Empty Scheme", documents: [] });
      }
      if (s.endsWith("/eligibility")) {
        return mockJson({ scheme_id: "MP-0001", scheme_name: "MP Empty Scheme", criteria: [], criteria_groups: [] });
      }
      return mockJson({
        scheme_id: "MP-0001",
        scheme_name: "MP Empty Scheme",
        verified: false,
        official_sources: { official_information_url: "https://mp.gov.in/info" },
      });
    });

    const docView = render(
      <MemoryRouter initialEntries={["/schemes/MP-0001/documents"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(
        screen.getByText(
          "No document checklist items are currently listed for this scheme. Please review the official scheme guidelines.",
        ),
      ).toBeInTheDocument();
    });
    expect(screen.getByRole("link", { name: /Official Scheme Information/i })).toHaveAttribute(
      "href",
      "https://mp.gov.in/info",
    );
    docView.unmount();

    render(
      <MemoryRouter initialEntries={["/schemes/MP-0001/readiness"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    await waitFor(() => {
      expect(screen.getByText(/Readiness summary · MP Empty Scheme/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText("Some information still needs confirmation").length).toBeGreaterThanOrEqual(1);
    expect(
      screen.getByText("Please review the official scheme guidelines before proceeding."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "No document checklist items are currently listed for this scheme. Please review the official scheme guidelines.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Document checklist completed/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/100%/)).not.toBeInTheDocument();
    expect(screen.queryByText(/NULL/)).not.toBeInTheDocument();
    expect(screen.queryByText(/NOT_RESEARCHED/i)).not.toBeInTheDocument();
  });

  it("preserves questionnaire state across animated forward/back step transitions", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/profile"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await user.type(screen.getByLabelText(/Age/i), "34");
    await user.selectOptions(screen.getByLabelText(/Residential state/i), "MP");
    const mpDistrict = screen.getByRole("combobox", { name: /District/i });
    await user.click(mpDistrict);
    await user.type(mpDistrict, "Bhopal");
    await user.click(screen.getByRole("option", { name: /Bhopal/i }));
    await user.click(screen.getByRole("button", { name: "Continue" }));

    expect(screen.getByText(/Household & occupation/i)).toBeInTheDocument();
    await user.type(screen.getByLabelText(/Annual family income/i), "180000");
    await user.click(screen.getByRole("button", { name: "Previous" }));

    expect(screen.getByLabelText(/Age/i)).toHaveValue(34);
    expect(screen.getByLabelText(/Residential state/i)).toHaveValue("MP");
  });

  it("toggles mobile navigation menu accessibly without layout crash", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    const toggle = screen.getByRole("button", { name: /Toggle navigation menu/i });
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "false");
  });

  it("renders count-based document progressbar on Readiness only when documents exist and all groups complete", async () => {
    window.sessionStorage.setItem(
      "yojanasetu_profile_v1",
      JSON.stringify({ age: "30", state: "MH", district: "Pune" }),
    );
    window.sessionStorage.setItem(
      "yojanasetu_v5_eligibility_v1",
      JSON.stringify({ "SYN-V5-001": { c1: true } }),
    );
    window.sessionStorage.setItem(
      "yojanasetu_doc_statuses_v1",
      JSON.stringify({ "SYN-V5-001": { d1: "HAVE_IT", d2: "HAVE_IT" } }),
    );
    global.fetch.mockImplementation((url) => {
      const s = String(url);
      if (s.endsWith("/eligibility")) {
        return mockJson({
          scheme_id: "SYN-V5-001",
          scheme_name: "Test V5 Scheme",
          criteria: [{ criterion_id: "c1", criterion_text: "Indian citizen", group_id: "g1", group_operator: "AND" }],
          criteria_groups: [{ group_id: "g1", group_label: "Core", group_operator: "AND", criterion_ids: ["c1"] }],
        });
      }
      if (s.endsWith("/documents")) {
        return mockJson({
          scheme_id: "SYN-V5-001",
          scheme_name: "Test V5 Scheme",
          documents: [
            { document_id: "d1", document_name: "ID Proof", requirement_type: "MANDATORY" },
            { document_id: "d2", document_name: "Address Proof", requirement_type: "MANDATORY" },
          ],
        });
      }
      return mockJson({
        scheme_id: "SYN-V5-001",
        scheme_name: "Test V5 Scheme",
        verified: true,
      });
    });

    render(
      <MemoryRouter initialEntries={["/schemes/SYN-V5-001/readiness"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getAllByText("Document checklist completed").length).toBeGreaterThanOrEqual(1);
    });
    expect(screen.getByRole("progressbar", { name: /Documents marked Have it/i })).toHaveAttribute(
      "aria-valuenow",
      "2",
    );
    expect(screen.queryByText(/\bEligible\b/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/%/)).not.toBeInTheDocument();
  });

  it("mounts a single centralized .route-transition wrapper on initial load without nested .page-enter", () => {
    const { container } = render(
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    const wrappers = container.querySelectorAll(".route-transition");
    expect(wrappers).toHaveLength(1);
    expect(wrappers[0]).toHaveAttribute("data-route-path", "/");
    expect(container.querySelectorAll(".page-enter")).toHaveLength(0);
  });

  it("re-keys .route-transition on route navigation and Back/Forward while preserving scroll on POP", async () => {
    const scrollSpy = vi.spyOn(window, "scrollTo").mockImplementation(() => {});
    const user = userEvent.setup();

    function HistoryControls() {
      const navigate = useNavigate();
      return (
        <div>
          <button type="button" onClick={() => navigate(-1)}>Go back</button>
          <button type="button" onClick={() => navigate(1)}>Go forward</button>
        </div>
      );
    }

    const { container } = render(
      <MemoryRouter initialEntries={["/"]}>
        <HistoryControls />
        <AppRoutes />
      </MemoryRouter>,
    );

    const landingNode = container.querySelector(".route-transition");
    expect(landingNode).toHaveAttribute("data-route-path", "/");
    expect(scrollSpy).not.toHaveBeenCalled();

    // Forward PUSH navigation -> new wrapper + scrollTo(0)
    await user.click(screen.getByRole("link", { name: "Build Your Profile" }));
    const profileNode = container.querySelector(".route-transition");
    expect(profileNode).not.toBe(landingNode);
    expect(profileNode).toHaveAttribute("data-route-path", "/profile");
    expect(scrollSpy).toHaveBeenCalledTimes(1);
    expect(scrollSpy).toHaveBeenCalledWith({ top: 0, behavior: "auto" });

    // Back POP navigation -> new wrapper, scrollTo NOT forced again
    await user.click(screen.getByRole("button", { name: "Go back" }));
    const backLandingNode = container.querySelector(".route-transition");
    expect(backLandingNode).not.toBe(profileNode);
    expect(backLandingNode).toHaveAttribute("data-route-path", "/");
    expect(scrollSpy).toHaveBeenCalledTimes(1);

    // Forward POP navigation -> new wrapper, scrollTo NOT forced again
    await user.click(screen.getByRole("button", { name: "Go forward" }));
    const fwdProfileNode = container.querySelector(".route-transition");
    expect(fwdProfileNode).not.toBe(backLandingNode);
    expect(fwdProfileNode).toHaveAttribute("data-route-path", "/profile");
    expect(scrollSpy).toHaveBeenCalledTimes(1);

    scrollSpy.mockRestore();
  });

  it("does not replay .route-transition or double-animate on local profile & discovery interactions", async () => {
    const user = userEvent.setup();
    global.fetch.mockImplementation(() =>
      mockJson({
        schemes: [],
        total: 0,
        page: 1,
        page_size: 12,
        total_pages: 1,
      }),
    );

    // Profile local state: no step-panel-forward on initial mount, same wrapper across edits/steps
    const { container, unmount } = render(
      <MemoryRouter initialEntries={["/profile"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    const profileWrapper = container.querySelector(".route-transition");
    expect(container.querySelector(".step-panel-forward")).toBeNull();
    expect(container.querySelector(".step-panel-back")).toBeNull();

    await user.type(screen.getByLabelText(/Age/i), "29");
    await user.selectOptions(screen.getByLabelText(/Residential state/i), "MH");
    const mhDistrict = screen.getByRole("combobox", { name: /District/i });
    await user.click(mhDistrict);
    await user.type(mhDistrict, "Pune");
    await user.click(screen.getByRole("option", { name: /Pune/i }));
    expect(container.querySelector(".route-transition")).toBe(profileWrapper);

    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(container.querySelector(".route-transition")).toBe(profileWrapper);
    expect(container.querySelector(".step-panel-forward")).not.toBeNull();

    await user.click(screen.getByRole("button", { name: "Previous" }));
    expect(container.querySelector(".route-transition")).toBe(profileWrapper);
    expect(container.querySelector(".step-panel-back")).not.toBeNull();
    unmount();

    // Discovery local state: same wrapper across filter toggles and input
    window.sessionStorage.clear();
    const discovery = render(
      <MemoryRouter initialEntries={["/discover"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    const discoveryWrapper = discovery.container.querySelector(".route-transition");

    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Hide filters/i })).toBeInTheDocument();
    });
    await user.click(screen.getByRole("button", { name: /Hide filters/i }));
    expect(discovery.container.querySelector(".route-transition")).toBe(discoveryWrapper);

    await user.click(screen.getByRole("button", { name: /Show filters/i }));
    expect(discovery.container.querySelector(".route-transition")).toBe(discoveryWrapper);
  });

  it("keeps the same .route-transition wrapper when toggling V5 Document Tracker statuses", async () => {
    const user = userEvent.setup();
    global.fetch.mockImplementation((url) => {
      if (String(url).endsWith("/documents")) {
        return mockJson({
          scheme_id: "CEN-0038",
          scheme_name: "PM-KISAN",
          documents: [
            {
              document_id: "CEN-0038-D01",
              document_name: "Aadhaar Card",
              requirement_type: "MANDATORY",
              status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
            },
          ],
          status_options: ["HAVE_IT", "NEED_TO_OBTAIN", "NOT_SURE"],
        });
      }
      return mockJson({
        scheme_id: "CEN-0038",
        scheme_name: "PM-KISAN",
        verified: true,
      });
    });

    const { container } = render(
      <MemoryRouter initialEntries={["/schemes/CEN-0038/documents"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    const docWrapper = container.querySelector(".route-transition");
    await waitFor(() => {
      expect(screen.getByText("Aadhaar Card")).toBeInTheDocument();
    });
    await user.click(screen.getByRole("button", { name: "Have it" }));
    expect(container.querySelector(".route-transition")).toBe(docWrapper);
  });

  it("blocks Step 0 navigation when compulsory Basic & Residential fields are missing or invalid", async () => {
    const user = userEvent.setup();
    const { unmount } = render(
      <MemoryRouter initialEntries={["/profile"]}>
        <AppRoutes />
      </MemoryRouter>,
    );

    // Placeholder must not say "optional" and old MH/MP helper text must be gone
    expect(screen.getByRole("option", { name: "Select state or UT" })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: /Select state or UT \(optional\)/i })).not.toBeInTheDocument();
    expect(
      screen.queryByText(/Maharashtra \(MH\) and Madhya Pradesh \(MP\) have state-specific schemes/i),
    ).not.toBeInTheDocument();

    const ageInput = screen.getByLabelText(/Age/i);
    const stateSelect = screen.getByLabelText(/Residential state/i);
    const districtInput = screen.getByRole("combobox", { name: /District/i });

    // District dropdown must be disabled until a state is selected
    expect(districtInput).toBeDisabled();

    // 1. All three empty -> Continue blocked, all 3 errors shown, Age focused
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByText("Please enter your age (0–120 years).")).toBeInTheDocument();
    expect(screen.getByText("Please select your residential state or UT.")).toBeInTheDocument();
    expect(screen.getByText("Please enter your residential district.")).toBeInTheDocument();
    expect(ageInput).toHaveFocus();
    expect(screen.getByText(/Basic & residential details/i)).toBeInTheDocument();

    // Bypass attempt via stepper -> still blocked on Step 0
    await user.click(screen.getByRole("button", { name: /2 Household & income/i }));
    expect(screen.getByText(/Basic & residential details/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /4 Review & validate/i }));
    expect(screen.getByText(/Basic & residential details/i)).toBeInTheDocument();

    // 2. Age entered (clears age error immediately), state & district missing -> blocked, State focused
    await user.type(ageInput, "28");
    expect(screen.queryByText("Please enter your age (0–120 years).")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByText("Please select your residential state or UT.")).toBeInTheDocument();
    expect(screen.getByText("Please enter your residential district.")).toBeInTheDocument();
    expect(stateSelect).toHaveFocus();

    // 3. Invalid ages: -1, 121, 25.5 -> blocked
    for (const badAge of ["-1", "121", "25.5"]) {
      await user.clear(ageInput);
      await user.type(ageInput, badAge);
      await user.click(screen.getByRole("button", { name: "Continue" }));
      expect(screen.getByText("Please enter your age (0–120 years).")).toBeInTheDocument();
      expect(ageInput).toHaveFocus();
      expect(screen.getByText(/Basic & residential details/i)).toBeInTheDocument();
    }

    // State selected enables District dropdown with only that state's districts
    await user.clear(ageInput);
    await user.selectOptions(stateSelect, "MH");
    expect(screen.queryByText("Please select your residential state or UT.")).not.toBeInTheDocument();
    expect(districtInput).not.toBeDisabled();

    await user.click(districtInput);
    expect(screen.getByRole("option", { name: /Pune/i })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: /Bhopal/i })).not.toBeInTheDocument();

    // Pick Pune, then change state to MP -> District must reset!
    await user.click(screen.getByRole("option", { name: /Pune/i }));
    expect(districtInput).toHaveValue("Pune");
    await user.selectOptions(stateSelect, "MP");
    expect(districtInput).toHaveValue("");

    // Missing age & district after state change -> blocked, Age focused
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByText("Please enter your age (0–120 years).")).toBeInTheDocument();
    expect(screen.getByText("Please enter your residential district.")).toBeInTheDocument();
    expect(ageInput).toHaveFocus();

    // Search & filter in MP: Bhopal visible, Pune absent
    await user.type(ageInput, "32");
    await user.click(districtInput);
    await user.type(districtInput, "Bho");
    expect(screen.getByRole("option", { name: /Bhopal/i })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: /Indore/i })).not.toBeInTheDocument();
    await user.click(screen.getByRole("option", { name: /Bhopal/i }));
    expect(districtInput).toHaveValue("Bhopal");

    // "Other / Not listed" requires a non-empty custom district name
    await user.click(districtInput);
    await user.click(screen.getByRole("option", { name: "Other / Not listed" }));
    const customInput = screen.getByLabelText(/Enter your district name/i);
    await user.type(customInput, "   ");
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByText("Please enter your residential district.")).toBeInTheDocument();
    expect(customInput).toHaveFocus();
    expect(screen.getByText(/Basic & residential details/i)).toBeInTheDocument();

    // 4. Enter valid custom district name -> error clears immediately & advances
    await user.clear(customInput);
    await user.type(customInput, "Custom Test District");
    expect(screen.queryByText("Please enter your residential district.")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Continue" }));
    expect(screen.getByText(/Household & occupation/i)).toBeInTheDocument();

    // 5. Simulate page refresh (remount) -> saved answers restored from sessionStorage
    unmount();
    render(
      <MemoryRouter initialEntries={["/profile"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(screen.getByLabelText(/Age/i)).toHaveValue(32);
    expect(screen.getByLabelText(/Residential state/i)).toHaveValue("MP");
    expect(screen.getByRole("combobox", { name: /District/i })).toHaveValue("Other / Not listed");
    expect(screen.getByLabelText(/Enter your district name/i)).toHaveValue("Custom Test District");
  });


});
