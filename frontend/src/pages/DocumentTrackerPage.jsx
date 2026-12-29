import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { PrimaryButton, SecondaryButton } from "../components/Controls";
import { Disclaimer, SectionHeader, VerificationNotice } from "../components/Display";
import { ErrorState } from "../components/States";
import {
  cleanText,
  extractOfficialSources,
  extractSharedDocumentNotes,
  formatRequirementLabel,
} from "../lib/displayUtils";
import {
  clearDocumentStatuses,
  loadDocumentStatuses,
  saveDocumentStatuses,
} from "../lib/storage";
import { v5Api } from "../lib/v5Api";
import { evaluateDocumentSummary, normalizeDocumentList } from "../lib/v5Readiness";

const STATUS_OPTIONS = [
  { key: "HAVE_IT", label: "Have it", activeClass: "selected-have" },
  { key: "NEED_TO_OBTAIN", label: "Need to obtain", activeClass: "selected-need" },
  { key: "NOT_SURE", label: "Not sure", activeClass: "selected-unsure" },
];

function DocumentTrackerSkeleton({ schemeId }) {
  return (
    <div
      className="container-narrow"
      style={{ paddingTop: 40 }}
      aria-busy="true"
      aria-label={`Loading document tracker for ${schemeId}`}
    >
      <div className="skeleton skeleton-line" style={{ width: "26%" }} />
      <div className="skeleton skeleton-line skeleton-line-lg" style={{ width: "62%" }} />
      <div className="skeleton skeleton-box" style={{ height: 74, marginTop: 20 }} />
      <div className="skeleton skeleton-box" style={{ height: 74 }} />
      <div className="skeleton skeleton-box" style={{ height: 74 }} />
    </div>
  );
}

function V5DocumentRow({
  item,
  selectedStatus,
  onSelectStatus,
  hideCondition = false,
  hideAuthority = false,
}) {
  const reqBadge = formatRequirementLabel(item.requirement_type);
  const showGenericConditionHint =
    !item.applicable_condition &&
    (!item.requirement_type || item.requirement_type === "CONDITIONAL");

  return (
    <div className="doc-row">
      <div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: 8,
            marginBottom: 4,
          }}
        >
          <strong style={{ color: "#142B3B", fontSize: "0.95rem" }}>
            {item.document_name}
          </strong>
          {reqBadge && (
            <span className={`badge badge-${reqBadge.tone}`}>{reqBadge.label}</span>
          )}
        </div>

        {item.description && (
          <p className="field-hint" style={{ marginTop: 4 }}>
            {item.description}
          </p>
        )}
        {item.applicable_condition && !hideCondition && (
          <p className="field-hint" style={{ marginTop: 4 }}>
            <strong>Applies when:</strong> {item.applicable_condition}
          </p>
        )}
        {showGenericConditionHint && (
          <p className="field-hint" style={{ marginTop: 4 }}>
            Check the official scheme guidelines to confirm whether this document applies to you.
          </p>
        )}
        {item.issuing_authority && !hideAuthority && (
          <p className="field-hint" style={{ marginTop: 4 }}>
            <strong>Issuing authority:</strong> {item.issuing_authority}
          </p>
        )}
      </div>

      <div
        className="doc-toggle-group"
        role="group"
        aria-label={`Status for ${item.document_name}`}
      >
        {STATUS_OPTIONS.map((opt) => {
          const isSelected = selectedStatus === opt.key;
          return (
            <button
              key={opt.key}
              type="button"
              className={`doc-toggle-btn ${isSelected ? opt.activeClass : ""}`}
              aria-pressed={isSelected}
              onClick={() => onSelectStatus(item.document_id, opt.key)}
            >
              {opt.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function DocumentTrackerPage() {
  const { schemeId } = useParams();
  const [data, setData] = useState(null);
  const [schemeInfo, setSchemeInfo] = useState(null);
  const [statuses, setStatuses] = useState(() => loadDocumentStatuses(schemeId));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setStatuses(loadDocumentStatuses(schemeId));
  }, [schemeId]);

  const fetchDocs = useCallback(async () => {
    setLoading(true);
    setError("");

    const [docsRes, schemeRes] = await Promise.allSettled([
      v5Api.getDocuments(schemeId),
      v5Api.getScheme(schemeId),
    ]);

    if (docsRes.status === "fulfilled") {
      setData(docsRes.value);
    } else {
      setData(null);
      setError(
        docsRes.reason?.message || "Unable to load required documents right now.",
      );
    }

    if (schemeRes.status === "fulfilled") {
      setSchemeInfo(schemeRes.value);
    } else {
      setSchemeInfo(null);
    }

    setLoading(false);
  }, [schemeId]);

  useEffect(() => {
    fetchDocs();
  }, [fetchDocs]);

  const usableDocuments = useMemo(
    () => normalizeDocumentList(data?.documents),
    [data?.documents],
  );

  const summary = useMemo(
    () => evaluateDocumentSummary(usableDocuments, statuses),
    [usableDocuments, statuses],
  );

  const sharedDocNotes = useMemo(
    () => extractSharedDocumentNotes(usableDocuments),
    [usableDocuments],
  );

  const officialSources = useMemo(
    () => extractOfficialSources(schemeInfo?.official_sources),
    [schemeInfo?.official_sources],
  );

  const verifiedDependencies = useMemo(() => {
    const deps = data?.dependencies;
    if (!deps || !Array.isArray(deps.recommended_order) || deps.recommended_order.length === 0) {
      return null;
    }
    return deps;
  }, [data?.dependencies]);

  function handleSelect(docId, statusKey) {
    setStatuses((prev) => {
      const next = { ...prev };
      if (next[docId] === statusKey) {
        delete next[docId];
      } else {
        next[docId] = statusKey;
      }
      saveDocumentStatuses(schemeId, next);
      return next;
    });
  }

  function handleClear() {
    clearDocumentStatuses(schemeId);
    setStatuses({});
  }

  if (loading) {
    return <DocumentTrackerSkeleton schemeId={schemeId} />;
  }

  if (error || !data) {
    return (
      <div className="container-narrow" style={{ paddingTop: 48 }}>
        <ErrorState
          title="Could not load documents"
          message={error || "Unable to load the document checklist for this scheme."}
          onRetry={fetchDocs}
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
    cleanText(data.scheme_name) || cleanText(schemeInfo?.scheme_name) || schemeId;
  const checklistTitle = cleanText(data.checklist_title);
  const progressRatio =
    summary.total > 0 ? Math.min(1, summary.markedCount / summary.total) : 0;

  return (
    <>
      <div className="page-band">
        <div className="container-narrow">
          <div style={{ marginBottom: 10 }}>
            <Link
              to={`/schemes/${schemeId}`}
              className="field-hint"
              style={{ fontWeight: 600 }}
            >
              ← Back to {displayName}
            </Link>
          </div>
          <SectionHeader
            as="h1"
            eyebrow="Step 3 of 4 · Document Tracker"
            title={`Documents for ${displayName}`}
            description="Mark each document as Have it, Need to obtain, or Not sure. Your selections stay private in this browser tab only."
          />
          <div className="meta-strip" style={{ marginBottom: 0 }}>
            <span className="mono text-muted">{data.scheme_id || schemeId}</span>
            {schemeInfo?.verified === true && (
              <span className="badge badge-ok">Verified</span>
            )}
          </div>
        </div>
      </div>

      <div className="container-narrow">
        <section className="detail-section" aria-labelledby="doc-checklist-heading">
          <div className="section-heading-row">
            <div>
              <h2 id="doc-checklist-heading">
                {checklistTitle || "Document checklist"}
              </h2>
              {summary.hasDocuments && (
                <p className="field-hint" style={{ marginTop: 6 }}>
                  <strong>{summary.markedCount}</strong> of{" "}
                  <strong>{summary.total}</strong> marked ·{" "}
                  <strong>{summary.haveIt}</strong> Have it ·{" "}
                  <strong>{summary.needToObtain}</strong> Need to obtain ·{" "}
                  <strong>{summary.notSure}</strong> Not sure
                </p>
              )}
            </div>
            {summary.hasDocuments && summary.markedCount > 0 && (
              <SecondaryButton size="sm" variant="ghost" onClick={handleClear}>
                Reset tracker
              </SecondaryButton>
            )}
          </div>

          {!summary.hasDocuments ? (
            <VerificationNotice
              tone="teal"
              title="No document checklist items are currently listed for this scheme. Please review the official scheme guidelines."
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
                  Visit the scheme overview or the concerned department portal for the latest document requirements.
                </span>
              )}
            </VerificationNotice>
          ) : (
            <>
              <div style={{ marginBottom: 18 }}>
                <div
                  className="progress-bar-track"
                  role="progressbar"
                  aria-label="Documents marked progress"
                  aria-valuenow={summary.markedCount}
                  aria-valuemin={0}
                  aria-valuemax={summary.total}
                >
                  <div
                    className={`progress-bar-fill ${summary.allMarkedHaveIt ? "ok" : ""}`}
                    style={{ transform: `scaleX(${progressRatio})` }}
                  />
                </div>
              </div>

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

              <div>
                {usableDocuments.map((doc) => (
                  <V5DocumentRow
                    key={doc.document_id}
                    item={doc}
                    selectedStatus={statuses[doc.document_id]}
                    onSelectStatus={handleSelect}
                    hideCondition={Boolean(sharedDocNotes.sharedCondition)}
                    hideAuthority={Boolean(sharedDocNotes.sharedAuthority)}
                  />
                ))}
              </div>
            </>
          )}
        </section>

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
          <PrimaryButton to={`/schemes/${schemeId}/readiness`}>
            Check Readiness Summary
          </PrimaryButton>
        </div>

        <Disclaimer>
          Marking a document here is for personal preparation tracking only and does not
          verify physical documents or guarantee government approval.
        </Disclaimer>
      </div>
    </>
  );
}
