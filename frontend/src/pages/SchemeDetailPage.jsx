import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { PrimaryButton, SecondaryButton } from "../components/Controls";
import { Disclaimer } from "../components/Display";
import { EligibilityChecklist } from "../components/EligibilityChecklist";
import { ErrorState } from "../components/States";
import {
  cleanText,
  extractOfficialSources,
  extractSharedDocumentNotes,
  formatApplicableStates,
  formatBenefitAmount,
  formatGovLevel,
  formatRequirementLabel,
  formatSchemeCategory,
  isSafeHttpUrl,
} from "../lib/displayUtils";
import { v5Api } from "../lib/v5Api";

function OverviewSkeleton({ schemeId }) {
  return (
    <div className="container" style={{ paddingTop: 40 }} aria-busy="true" aria-label={`Loading overview for ${schemeId}`}>
      <div className="overview-stack">
        <div className="skeleton skeleton-line" style={{ width: "22%" }} />
        <div className="skeleton skeleton-line skeleton-line-lg" style={{ width: "68%" }} />
        <div className="skeleton skeleton-line" style={{ width: "42%" }} />
        <div className="skeleton skeleton-box" style={{ height: 96, marginTop: 20 }} />
        <div className="skeleton skeleton-box" style={{ height: 140 }} />
        <div className="skeleton skeleton-box" style={{ height: 180 }} />
      </div>
    </div>
  );
}

export function SchemeDetailPage() {
  const { schemeId } = useParams();

  const [scheme, setScheme] = useState(null);
  const [schemeLoading, setSchemeLoading] = useState(true);
  const [schemeError, setSchemeError] = useState("");

  const [eligibility, setEligibility] = useState(null);
  const [eligLoading, setEligLoading] = useState(true);
  const [eligError, setEligError] = useState("");

  const [docsData, setDocsData] = useState(null);
  const [docsLoading, setDocsLoading] = useState(true);
  const [docsError, setDocsError] = useState("");

  const loadEligibility = useCallback(async () => {
    setEligLoading(true);
    setEligError("");
    try {
      const res = await v5Api.getEligibility(schemeId);
      setEligibility(res);
    } catch (err) {
      setEligError(err.message);
    } finally {
      setEligLoading(false);
    }
  }, [schemeId]);

  const loadDocuments = useCallback(async () => {
    setDocsLoading(true);
    setDocsError("");
    try {
      const res = await v5Api.getDocuments(schemeId);
      setDocsData(res);
    } catch (err) {
      setDocsError(err.message);
    } finally {
      setDocsLoading(false);
    }
  }, [schemeId]);

  const loadAll = useCallback(async () => {
    setSchemeLoading(true);
    setSchemeError("");
    setEligLoading(true);
    setEligError("");
    setDocsLoading(true);
    setDocsError("");

    const [schemeRes, eligRes, docsRes] = await Promise.allSettled([
      v5Api.getScheme(schemeId),
      v5Api.getEligibility(schemeId),
      v5Api.getDocuments(schemeId),
    ]);

    if (schemeRes.status === "fulfilled") {
      setScheme(schemeRes.value);
    } else {
      setScheme(null);
      setSchemeError(schemeRes.reason?.message || "Unable to load scheme overview.");
    }
    setSchemeLoading(false);

    if (eligRes.status === "fulfilled") {
      setEligibility(eligRes.value);
    } else {
      setEligibility(null);
      setEligError(
        eligRes.reason?.message || "Unable to load eligibility checklist right now.",
      );
    }
    setEligLoading(false);

    if (docsRes.status === "fulfilled") {
      setDocsData(docsRes.value);
    } else {
      setDocsData(null);
      setDocsError(
        docsRes.reason?.message || "Unable to load required documents right now.",
      );
    }
    setDocsLoading(false);
  }, [schemeId]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  // Derived, null-free content lists (always computed before conditional returns)
  const officialSources = useMemo(
    () => extractOfficialSources(scheme?.official_sources),
    [scheme?.official_sources],
  );

  const usableBenefits = useMemo(() => {
    if (!Array.isArray(scheme?.benefits)) return [];
    return scheme.benefits
      .map((b, idx) => {
        if (!b || typeof b !== "object") return null;
        const title = cleanText(b.title) || cleanText(b.benefit_type);
        const description = cleanText(b.description);
        const amountDisplay = formatBenefitAmount(b.amount, b.unit);
        const frequency = cleanText(b.frequency);
        if (!title && !description && !amountDisplay) return null;
        return {
          key: cleanText(b.benefit_id) || `benefit-${idx}`,
          title,
          description,
          amountDisplay,
          frequency,
        };
      })
      .filter(Boolean);
  }, [scheme?.benefits]);

  const usableSteps = useMemo(() => {
    if (!Array.isArray(scheme?.application_steps)) return [];
    const mapped = scheme.application_steps
      .map((s, idx) => {
        if (!s || typeof s !== "object") return null;
        const title = cleanText(s.title);
        const instructions = cleanText(s.instructions);
        const rawUrl = cleanText(s.url);
        const url = isSafeHttpUrl(rawUrl) ? rawUrl : "";
        const portalName = cleanText(s.portal_name);
        if (!title && !instructions && !url) return null;
        const orderNum = Number(s.step_order);
        return {
          key: cleanText(s.step_id) || `step-${idx}`,
          order: Number.isFinite(orderNum) && orderNum > 0 ? orderNum : idx + 1,
          hasExplicitOrder: Number.isFinite(orderNum) && orderNum > 0,
          title,
          instructions,
          url,
          portalName,
          originalIndex: idx,
        };
      })
      .filter(Boolean);

    return mapped.sort((a, b) => {
      if (a.hasExplicitOrder && b.hasExplicitOrder) return a.order - b.order;
      return a.originalIndex - b.originalIndex;
    });
  }, [scheme?.application_steps]);

  const usableDocuments = useMemo(() => {
    if (!Array.isArray(docsData?.documents)) return [];
    return docsData.documents
      .map((d, idx) => {
        if (!d || typeof d !== "object") return null;
        const name = cleanText(d.document_name);
        if (!name) return null;
        return {
          key: cleanText(d.document_id) || `doc-${idx}`,
          name,
          description: cleanText(d.description),
          requirement: formatRequirementLabel(d.requirement_type),
          applicableCondition: cleanText(d.applicable_condition),
          issuingAuthority: cleanText(d.issuing_authority),
        };
      })
      .filter(Boolean);
  }, [docsData?.documents]);

  const sharedDocNotes = useMemo(
    () => extractSharedDocumentNotes(usableDocuments),
    [usableDocuments],
  );

  if (schemeLoading) {
    return <OverviewSkeleton schemeId={schemeId} />;
  }

  if (schemeError || !scheme) {
    return (
      <div className="container" style={{ paddingTop: 48 }}>
        <div className="overview-stack">
          <ErrorState
            title="Could not load scheme overview"
            message={schemeError || "The requested scheme could not be found."}
            onRetry={loadAll}
          />
          <div style={{ marginTop: 16 }}>
            <SecondaryButton to="/discover">Back to scheme discovery</SecondaryButton>
          </div>
        </div>
      </div>
    );
  }

  const govLabel = formatGovLevel(scheme.level, scheme.applicable_states);
  const categoryLabel = formatSchemeCategory(scheme.category);
  const applicableStatesLabel = formatApplicableStates(scheme.applicable_states);
  const description = cleanText(scheme.description);
  const lastVerifiedDate = cleanText(scheme.last_verified_date);
  const isVerified = scheme.verified === true;
  const applyUrlRaw = cleanText(scheme.official_sources?.official_application_url);
  const canShowApplyLink =
    isSafeHttpUrl(applyUrlRaw) &&
    String(scheme.scheme_status || "").toUpperCase() !== "DISCONTINUED" &&
    String(scheme.scheme_status || "").toUpperCase() !== "INACTIVE";

  return (
    <>
      {/* 1–4. Back link, Scheme Name & ID, Level & Category, Description */}
      <div className="page-band">
        <div className="container">
          <div className="overview-stack">
            <div style={{ marginBottom: 14 }}>
              <Link to="/discover" className="field-hint" style={{ fontWeight: 600 }}>
                ← Back to scheme discovery
              </Link>
            </div>

            <div style={{ display: "flex", alignItems: "baseline", gap: 12, flexWrap: "wrap", marginBottom: 10 }}>
              <h1 style={{ fontSize: "clamp(1.7rem, 3.1vw, 2.3rem)" }}>
                {scheme.scheme_name}
              </h1>
              <span className="mono text-muted">{scheme.scheme_id}</span>
            </div>

            <div className="meta-strip">
              {govLabel && (
                <span
                  className={`badge ${
                    String(scheme.level || "").toUpperCase() === "STATE"
                      ? "badge-navy"
                      : "badge-teal"
                  }`}
                >
                  {govLabel}
                </span>
              )}
              {categoryLabel && <span className="badge badge-neutral">{categoryLabel}</span>}
              {applicableStatesLabel &&
                String(scheme.level || "").toUpperCase() !== "STATE" && (
                  <span className="badge badge-neutral">{applicableStatesLabel}</span>
                )}
              {isVerified && <span className="badge badge-ok">Verified</span>}
              {lastVerifiedDate && (
                <span className="field-hint">Last verified: {lastVerifiedDate}</span>
              )}
            </div>

            {description && (
              <p className="text-muted" style={{ maxWidth: "74ch", marginTop: 10, fontSize: "0.98rem" }}>
                {description}
              </p>
            )}
          </div>
        </div>
      </div>

      <div className="container">
        <div className="overview-stack">
          {/* 5. Benefits */}
          {usableBenefits.length > 0 && (
            <section className="detail-section" aria-labelledby="benefits-heading">
              <h2 id="benefits-heading">Benefits</h2>
              <div className="benefit-grid">
                {usableBenefits.map((benefit) => (
                  <article key={benefit.key} className="benefit-card">
                    <div className="benefit-card-head">
                      {benefit.title && (
                        <h3 className="benefit-card-title">{benefit.title}</h3>
                      )}
                      {benefit.frequency && (
                        <span className="badge badge-neutral">{benefit.frequency}</span>
                      )}
                    </div>
                    {benefit.amountDisplay && (
                      <p className="benefit-card-amount">{benefit.amountDisplay}</p>
                    )}
                    {benefit.description && (
                      <p className="benefit-card-desc">{benefit.description}</p>
                    )}
                  </article>
                ))}
              </div>
            </section>
          )}

          {/* 6. Interactive Eligibility Checklist */}
          <EligibilityChecklist
            schemeId={scheme.scheme_id}
            criteria={eligibility?.criteria || []}
            criteriaGroups={eligibility?.criteria_groups || []}
            officialSources={officialSources}
            loading={eligLoading}
            error={eligError}
            onRetry={loadEligibility}
          />

          {/* 7. Required Documents */}
          <section className="detail-section" aria-labelledby="documents-heading">
            <div className="section-heading-row">
              <div>
                <h2 id="documents-heading">Required documents</h2>
                {!docsLoading && !docsError && usableDocuments.length > 0 && (
                  <p className="field-hint" style={{ marginTop: 6 }}>
                    Keep these documents ready when applying. Use the tracker to record what you already have.
                  </p>
                )}
              </div>
              <PrimaryButton to={`/schemes/${scheme.scheme_id}/documents`} size="sm">
                Track Required Documents
              </PrimaryButton>
            </div>

            {docsLoading && (
              <div aria-busy="true">
                <div className="skeleton skeleton-box" />
                <div className="skeleton skeleton-box" />
              </div>
            )}

            {!docsLoading && docsError && (
              <div
                className="notice notice-neutral"
                role="alert"
                style={{ justifyContent: "space-between", alignItems: "center", flexWrap: "wrap" }}
              >
                <span>{docsError}</span>
                <SecondaryButton size="sm" onClick={loadDocuments}>
                  Try again
                </SecondaryButton>
              </div>
            )}

            {!docsLoading && !docsError && usableDocuments.length > 0 && (
              <>
                {(sharedDocNotes.sharedCondition || sharedDocNotes.sharedAuthority) && (
                  <div className="notice notice-neutral" style={{ marginBottom: 16, fontSize: "0.84rem" }}>
                    <div>
                      {sharedDocNotes.sharedCondition && (
                        <p style={{ marginBottom: sharedDocNotes.sharedAuthority ? 6 : 0 }}>
                          <strong>General applicability:</strong> {sharedDocNotes.sharedCondition}
                        </p>
                      )}
                      {sharedDocNotes.sharedAuthority && (
                        <p>
                          <strong>Issuing authority:</strong> {sharedDocNotes.sharedAuthority}
                        </p>
                      )}
                    </div>
                  </div>
                )}
                <div className="doc-preview-list">
                  {usableDocuments.map((doc) => (
                    <div key={doc.key} className="doc-preview-item">
                      <div className="doc-preview-head">
                        <span className="doc-preview-name">{doc.name}</span>
                        {doc.requirement && (
                          <span className={`badge badge-${doc.requirement.tone}`}>
                            {doc.requirement.label}
                          </span>
                        )}
                      </div>
                      {doc.description && <p className="field-hint">{doc.description}</p>}
                      {doc.applicableCondition && !sharedDocNotes.sharedCondition && (
                        <p className="field-hint">
                          <strong>Applies when:</strong> {doc.applicableCondition}
                        </p>
                      )}
                      {doc.issuingAuthority && !sharedDocNotes.sharedAuthority && (
                        <p className="field-hint">
                          <strong>Issuing authority:</strong> {doc.issuingAuthority}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </>
            )}

            {!docsLoading && !docsError && usableDocuments.length === 0 && (
              <p className="field-hint">
                Open the document tracker to review document requirements or confirm with the official scheme portal before applying.
              </p>
            )}
          </section>

          {/* 8. Application Instructions */}
          {usableSteps.length > 0 && (
            <section className="detail-section" aria-labelledby="steps-heading">
              <h2 id="steps-heading">Application instructions</h2>
              <div>
                {usableSteps.map((step) => (
                  <div key={step.key} className="step-item">
                    <div className="step-row-layout">
                      <span className="step-number-pill" aria-hidden="true">
                        {step.order}
                      </span>
                      <div style={{ minWidth: 0 }}>
                        {step.title && (
                          <strong style={{ color: "#142B3B", display: "block", marginBottom: 4 }}>
                            {step.title}
                          </strong>
                        )}
                        {step.instructions && (
                          <p style={{ fontSize: "0.9rem", color: "#202B33" }}>
                            {step.instructions}
                          </p>
                        )}
                        {step.url && (
                          <p className="field-hint" style={{ marginTop: 6 }}>
                            <a href={step.url} target="_blank" rel="noopener noreferrer">
                              {step.portalName || "Open application portal"} ↗
                            </a>
                          </p>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* 9. Official Sources */}
          {officialSources.length > 0 && (
            <section className="detail-section" aria-labelledby="sources-heading">
              <h2 id="sources-heading">Official sources</h2>
              <ul className="source-link-list">
                {officialSources.map((src) => (
                  <li key={src.url} className="source-link-item">
                    <span className="source-link-label">{src.label}</span>
                    <a
                      href={src.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="btn btn-secondary btn-sm"
                    >
                      Open link ↗
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* 10. Navigation Actions */}
          <section className="detail-section" aria-label="Next steps">
            <h2 style={{ marginBottom: 14 }}>Continue preparing</h2>
            <div className="v5-nav-actions">
              <PrimaryButton to={`/schemes/${scheme.scheme_id}/documents`}>
                Track Required Documents
              </PrimaryButton>
              <SecondaryButton to={`/schemes/${scheme.scheme_id}/readiness`}>
                Check Readiness Summary
              </SecondaryButton>
              {canShowApplyLink && (
                <a
                  href={applyUrlRaw}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-secondary"
                >
                  Open official application portal ↗
                </a>
              )}
            </div>
          </section>

          <Disclaimer>
            Final eligibility and document approval are determined solely by the concerned
            government department. Always verify current guidelines on official portals before
            submitting an application.
          </Disclaimer>
        </div>
      </div>
    </>
  );
}
