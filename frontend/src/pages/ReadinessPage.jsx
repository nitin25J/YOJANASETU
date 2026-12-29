import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { PrimaryButton, SecondaryButton } from "../components/Controls";
import { Disclaimer, SectionHeader, VerificationNotice } from "../components/Display";
import { ErrorState } from "../components/States";
import {
  cleanText,
  extractOfficialSources,
} from "../lib/displayUtils";
import {
  loadDocumentStatuses,
  loadEligibilityChecklist,
  loadProfile,
} from "../lib/storage";
import { v5Api } from "../lib/v5Api";
import {
  buildOverallPreparationSummary,
  evaluateDocumentSummary,
  evaluateEligibilitySummary,
  evaluateProfileCompletion,
} from "../lib/v5Readiness";

function ReadinessSkeleton({ schemeId }) {
  return (
    <div
      className="container-narrow"
      style={{ paddingTop: 40 }}
      aria-busy="true"
      aria-label={`Loading readiness summary for ${schemeId}`}
    >
      <div className="skeleton skeleton-line" style={{ width: "26%" }} />
      <div className="skeleton skeleton-line skeleton-line-lg" style={{ width: "58%" }} />
      <div className="signal-grid" style={{ marginTop: 20 }}>
        <div className="skeleton skeleton-box" style={{ height: 112 }} />
        <div className="skeleton skeleton-box" style={{ height: 112 }} />
        <div className="skeleton skeleton-box" style={{ height: 112 }} />
      </div>
      <div className="skeleton skeleton-box" style={{ height: 140 }} />
    </div>
  );
}

export function ReadinessPage() {
  const { schemeId } = useParams();

  const [schemeInfo, setSchemeInfo] = useState(null);
  const [schemeError, setSchemeError] = useState("");
  const [schemeLoading, setSchemeLoading] = useState(true);

  const [eligibilityData, setEligibilityData] = useState(null);
  const [eligError, setEligError] = useState("");

  const [docsData, setDocsData] = useState(null);
  const [docsError, setDocsError] = useState("");

  const [profile, setProfile] = useState(() => loadProfile());
  const [checkedCriteria, setCheckedCriteria] = useState(() =>
    loadEligibilityChecklist(schemeId),
  );
  const [docStatuses, setDocStatuses] = useState(() =>
    loadDocumentStatuses(schemeId),
  );

  useEffect(() => {
    setProfile(loadProfile());
    setCheckedCriteria(loadEligibilityChecklist(schemeId));
    setDocStatuses(loadDocumentStatuses(schemeId));
  }, [schemeId]);

  const loadAll = useCallback(async () => {
    setSchemeLoading(true);
    setSchemeError("");
    setEligError("");
    setDocsError("");

    const [schemeRes, eligRes, docsRes] = await Promise.allSettled([
      v5Api.getScheme(schemeId),
      v5Api.getEligibility(schemeId),
      v5Api.getDocuments(schemeId),
    ]);

    if (schemeRes.status === "fulfilled") {
      setSchemeInfo(schemeRes.value);
    } else {
      setSchemeInfo(null);
      setSchemeError(
        schemeRes.reason?.message || "Unable to load scheme information.",
      );
    }

    if (eligRes.status === "fulfilled") {
      setEligibilityData(eligRes.value);
    } else {
      setEligibilityData(null);
      setEligError(
        eligRes.reason?.message || "Unable to load eligibility checklist right now.",
      );
    }

    if (docsRes.status === "fulfilled") {
      setDocsData(docsRes.value);
    } else {
      setDocsData(null);
      setDocsError(
        docsRes.reason?.message || "Unable to load required documents right now.",
      );
    }

    setSchemeLoading(false);
  }, [schemeId]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const retryEligibility = useCallback(async () => {
    setEligError("");
    try {
      const res = await v5Api.getEligibility(schemeId);
      setEligibilityData(res);
    } catch (err) {
      setEligError(err.message);
    }
  }, [schemeId]);

  const retryDocuments = useCallback(async () => {
    setDocsError("");
    try {
      const res = await v5Api.getDocuments(schemeId);
      setDocsData(res);
    } catch (err) {
      setDocsError(err.message);
    }
  }, [schemeId]);

  const profileSummary = useMemo(
    () => evaluateProfileCompletion(profile),
    [profile],
  );

  const eligSummary = useMemo(
    () =>
      evaluateEligibilitySummary(
        eligibilityData?.criteria,
        eligibilityData?.criteria_groups,
        checkedCriteria,
      ),
    [eligibilityData, checkedCriteria],
  );

  const docSummary = useMemo(
    () => evaluateDocumentSummary(docsData?.documents, docStatuses),
    [docsData, docStatuses],
  );

  const overallSummary = useMemo(
    () =>
      buildOverallPreparationSummary({
        profile: profileSummary,
        eligibility: eligSummary,
        documents: docSummary,
        eligError,
        docsError,
      }),
    [profileSummary, eligSummary, docSummary, eligError, docsError],
  );

  const officialSources = useMemo(
    () => extractOfficialSources(schemeInfo?.official_sources),
    [schemeInfo?.official_sources],
  );

  const verifiedDependencies = useMemo(() => {
    const deps = docsData?.dependencies;
    if (!deps || !Array.isArray(deps.recommended_order) || deps.recommended_order.length === 0) {
      return null;
    }
    return deps;
  }, [docsData?.dependencies]);

  if (schemeLoading) {
    return <ReadinessSkeleton schemeId={schemeId} />;
  }

  // Only block the entire page if the master scheme itself failed AND both secondary calls failed
  if (schemeError && eligError && docsError) {
    return (
      <div className="container-narrow" style={{ paddingTop: 48 }}>
        <ErrorState
          title="Could not load readiness summary"
          message={schemeError}
          onRetry={loadAll}
        />
        <div style={{ marginTop: 16 }}>
          <SecondaryButton to={`/schemes/${schemeId}`}>
            Back to scheme overview
          </SecondaryButton>
        </div>
      </div>
    );
  }

  const displayName =
    cleanText(schemeInfo?.scheme_name) ||
    cleanText(eligibilityData?.scheme_name) ||
    cleanText(docsData?.scheme_name) ||
    schemeId;

  const eligRatio =
    eligSummary.totalCriteria > 0
      ? Math.min(1, eligSummary.confirmedCount / eligSummary.totalCriteria)
      : 0;
  const docRatio =
    docSummary.total > 0 ? Math.min(1, docSummary.haveIt / docSummary.total) : 0;

  return (
    <>
      <div className="page-band">
        <div className="container-narrow">
          <div style={{ marginBottom: 10 }}>
            <Link
              to={`/schemes/${schemeId}/documents`}
              className="field-hint"
              style={{ fontWeight: 600 }}
            >
              ← Back to document tracker
            </Link>
          </div>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "flex-start",
              gap: 16,
              flexWrap: "wrap",
            }}
          >
            <div style={{ flex: "1 1 320px", minWidth: 0 }}>
              <SectionHeader
                as="h1"
                eyebrow="Step 4 of 4 · Application Readiness"
                title={`Readiness summary · ${displayName}`}
                description="Review your profile details, eligibility self-check, and document preparation side by side."
              />
            </div>
            <span className={`badge badge-${overallSummary.tone}`} style={{ marginTop: 4 }}>
              {overallSummary.headline}
            </span>
          </div>
          <span className="mono text-muted">{schemeId}</span>
        </div>
      </div>

      <div className="container-narrow">
        {/* Overall Preparation Summary */}
        <div style={{ marginBottom: 24 }}>
          <VerificationNotice
            tone={overallSummary.tone}
            title={overallSummary.headline}
          >
            <p style={{ marginBottom: 6 }}>{overallSummary.description}</p>
            <p>
              <strong>Suggested next step:</strong> {overallSummary.nextStep}
            </p>
          </VerificationNotice>
        </div>

        {/* Three separated preparation signals (no eligibility verdicts, no %) */}
        <div className="signal-grid">
          <div className="signal-box">
            <span className="signal-label">Profile</span>
            <span className="signal-value">
              {profileSummary.answeredCount} / {profileSummary.totalCoreFields}
            </span>
            <span
              className={`badge ${
                profileSummary.requiredComplete ? "badge-teal" : "badge-amber"
              }`}
            >
              {profileSummary.requiredComplete
                ? "Basic details complete"
                : "Basic details incomplete"}
            </span>
          </div>

          <div className="signal-box">
            <span className="signal-label">Eligibility Self-Check</span>
            <span className="signal-value">
              {eligError
                ? "Unavailable"
                : !eligSummary.hasCriteria
                  ? "Review guidelines"
                  : `${eligSummary.confirmedCount} / ${eligSummary.totalCriteria}`}
            </span>
            <span
              className={`badge ${
                eligSummary.allGroupsComplete
                  ? "badge-ok"
                  : eligSummary.hasCriteria
                    ? "badge-neutral"
                    : "badge-amber"
              }`}
            >
              {eligError
                ? "Could not load"
                : !eligSummary.hasCriteria
                  ? "Guidelines only"
                  : eligSummary.allGroupsComplete
                    ? "Self-check complete"
                    : "In progress"}
            </span>
          </div>

          <div className="signal-box">
            <span className="signal-label">Document Preparation</span>
            <span className="signal-value">
              {docsError
                ? "Unavailable"
                : !docSummary.hasDocuments
                  ? "Not listed"
                  : `${docSummary.haveIt} / ${docSummary.total}`}
            </span>
            <span
              className={`badge ${
                docSummary.allMarkedHaveIt
                  ? "badge-ok"
                  : docSummary.hasDocuments
                    ? "badge-neutral"
                    : "badge-amber"
              }`}
            >
              {docsError
                ? "Could not load"
                : !docSummary.hasDocuments
                  ? "Check guidelines"
                  : docSummary.allMarkedHaveIt
                    ? "All marked Have it"
                    : `${docSummary.remainingActions} remaining`}
            </span>
          </div>
        </div>

        {/* Profile Section */}
        <section className="detail-section" aria-labelledby="readiness-profile-heading">
          <div className="section-heading-row">
            <h2 id="readiness-profile-heading">Profile</h2>
            <SecondaryButton to="/profile" size="sm">
              Update profile
            </SecondaryButton>
          </div>
          {profileSummary.requiredComplete ? (
            <p style={{ fontSize: "0.9rem", color: "#202B33" }}>
              Required profile details (age, residential state / UT, and district) are complete.{" "}
              <strong>{profileSummary.answeredCount}</strong> of{" "}
              <strong>{profileSummary.totalCoreFields}</strong> total profile questions answered.
            </p>
          ) : (
            <p style={{ fontSize: "0.9rem", color: "#202B33" }}>
              Still needed: <strong>{profileSummary.missingRequired.join(", ")}</strong>.{" "}
              {profileSummary.answeredCount} of {profileSummary.totalCoreFields} total profile questions answered.
            </p>
          )}
        </section>

        {/* Eligibility Self-Check Section */}
        <section className="detail-section" aria-labelledby="readiness-elig-heading">
          <div className="section-heading-row">
            <h2 id="readiness-elig-heading">Eligibility self-check</h2>
            <SecondaryButton
              to={`/schemes/${schemeId}#eligibility-checklist-heading`}
              size="sm"
            >
              Open eligibility checklist
            </SecondaryButton>
          </div>

          {eligError ? (
            <div
              className="notice notice-neutral"
              role="alert"
              style={{
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
              }}
            >
              <span>{eligError}</span>
              <SecondaryButton size="sm" onClick={retryEligibility}>
                Try again
              </SecondaryButton>
            </div>
          ) : !eligSummary.hasCriteria ? (
            <VerificationNotice
              tone="teal"
              title="Please review the official scheme guidelines before proceeding."
            >
              {officialSources.length > 0 ? (
                <ul className="source-inline-list">
                  {officialSources.map((src) => (
                    <li key={src.url}>
                      <a href={src.url} target="_blank" rel="noopener noreferrer">
                        {src.label} ↗
                      </a>
                    </li>
                  ))}
                </ul>
              ) : (
                <span>
                  No checklist items are currently listed for this scheme. Confirm criteria with the concerned department before applying.
                </span>
              )}
            </VerificationNotice>
          ) : (
            <>
              <p className="field-hint" style={{ marginBottom: 10 }}>
                <strong>{eligSummary.confirmedCount}</strong> confirmed ·{" "}
                <strong>{eligSummary.remainingCount}</strong> remaining ·{" "}
                <strong>{eligSummary.completedGroupsCount}</strong> of{" "}
                <strong>{eligSummary.totalGroupsCount}</strong> group
                {eligSummary.totalGroupsCount === 1 ? "" : "s"} complete (self-confirmation only).
              </p>
              <div
                className="progress-bar-track"
                role="progressbar"
                aria-label="Eligibility self-check confirmed items"
                aria-valuenow={eligSummary.confirmedCount}
                aria-valuemin={0}
                aria-valuemax={eligSummary.totalCriteria}
                style={{ marginBottom: 16 }}
              >
                <div
                  className={`progress-bar-fill ${eligSummary.allGroupsComplete ? "ok" : ""}`}
                  style={{ transform: `scaleX(${eligRatio})` }}
                />
              </div>

              <table className="info-table">
                <tbody>
                  {eligSummary.groups.map((grp) => (
                    <tr key={grp.group_id}>
                      <th>
                        {grp.group_label}{" "}
                        <span className="text-muted" style={{ fontWeight: 400 }}>
                          ({grp.group_operator === "OR" ? "any one" : "all required"})
                        </span>
                      </th>
                      <td>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                          <span>
                            {grp.confirmed} of {grp.total} confirmed
                          </span>
                          <span className={`badge ${grp.complete ? "badge-ok" : "badge-neutral"}`}>
                            {grp.complete ? "Complete" : "Pending"}
                          </span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </section>

        {/* Document Preparation Section */}
        <section className="detail-section" aria-labelledby="readiness-docs-heading">
          <div className="section-heading-row">
            <h2 id="readiness-docs-heading">Document preparation</h2>
            <SecondaryButton to={`/schemes/${schemeId}/documents`} size="sm">
              Update document statuses
            </SecondaryButton>
          </div>

          {docsError ? (
            <div
              className="notice notice-neutral"
              role="alert"
              style={{
                justifyContent: "space-between",
                alignItems: "center",
                flexWrap: "wrap",
              }}
            >
              <span>{docsError}</span>
              <SecondaryButton size="sm" onClick={retryDocuments}>
                Try again
              </SecondaryButton>
            </div>
          ) : !docSummary.hasDocuments ? (
            <VerificationNotice
              tone="teal"
              title="No document checklist items are currently listed for this scheme. Please review the official scheme guidelines."
            >
              <span>
                Check the official scheme guidelines to confirm required documents before submitting an application.
              </span>
            </VerificationNotice>
          ) : (
            <>
              <div
                className="progress-bar-track"
                role="progressbar"
                aria-label="Documents marked Have it"
                aria-valuenow={docSummary.haveIt}
                aria-valuemin={0}
                aria-valuemax={docSummary.total}
                style={{ marginBottom: 16 }}
              >
                <div
                  className={`progress-bar-fill ${docSummary.allMarkedHaveIt ? "ok" : ""}`}
                  style={{ transform: `scaleX(${docRatio})` }}
                />
              </div>

              <table className="info-table">
                <tbody>
                  <tr>
                    <th>Total listed applicable documents</th>
                    <td>{docSummary.total}</td>
                  </tr>
                  <tr>
                    <th>Have it</th>
                    <td>{docSummary.haveIt}</td>
                  </tr>
                  <tr>
                    <th>Need to obtain</th>
                    <td>{docSummary.needToObtain}</td>
                  </tr>
                  <tr>
                    <th>Not sure (not counted as Have it)</th>
                    <td>{docSummary.notSure}</td>
                  </tr>
                  <tr>
                    <th>Not yet marked</th>
                    <td>{docSummary.unmarked}</td>
                  </tr>
                  <tr>
                    <th>Remaining document actions</th>
                    <td><strong>{docSummary.remainingActions}</strong></td>
                  </tr>
                </tbody>
              </table>
            </>
          )}
        </section>

        {/* Verified Dependencies (rendered ONLY when real verified data is supplied) */}
        {verifiedDependencies && (
          <section className="detail-section">
            <h2>Verified document sequence</h2>
            <p style={{ fontSize: "0.9rem", color: "#202B33" }}>
              <span className="mono">
                {verifiedDependencies.recommended_order.join(" → ")}
              </span>
            </p>
          </section>
        )}

        <div className="v5-nav-actions" style={{ marginTop: 8 }}>
          <SecondaryButton to={`/schemes/${schemeId}`}>
            Back to scheme overview
          </SecondaryButton>
          <SecondaryButton to={`/schemes/${schemeId}/documents`}>
            Track Required Documents
          </SecondaryButton>
          <PrimaryButton to="/discover">Explore more schemes</PrimaryButton>
        </div>

        <Disclaimer>
          This summary reflects self-reported preparation progress only. Checking an
          eligibility box or marking a document as Have it does not constitute official
          verification or government approval.
        </Disclaimer>
      </div>
    </>
  );
}
