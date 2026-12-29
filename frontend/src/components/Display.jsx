import { Link } from "react-router-dom";
import { VERIFICATION_LABELS, formatCategory } from "../lib/constants";

export function StatusBadge({ status, label, tone }) {
  const mapped = VERIFICATION_LABELS[status] || { label: status || "Unknown", tone: "neutral" };
  const finalTone = tone || mapped.tone;
  const finalLabel = label || mapped.label;
  return <span className={`badge badge-${finalTone}`}>{finalLabel}</span>;
}

export function SectionHeader({ eyebrow, title, description, as = "h2" }) {
  const Heading = as;
  return (
    <div className="section-header">
      {eyebrow && <span className="eyebrow">{eyebrow}</span>}
      <Heading>{title}</Heading>
      {description && <p>{description}</p>}
    </div>
  );
}

export function Divider() {
  return <hr className="divider" />;
}

export function VerificationNotice({ tone = "amber", title, children }) {
  return (
    <div className={`notice notice-${tone}`} role="note">
      <svg width="18" height="18" viewBox="0 0 20 20" fill="none" aria-hidden="true" style={{ flexShrink: 0, marginTop: 2 }}>
        <circle cx="10" cy="10" r="8" stroke="currentColor" strokeWidth="1.6" />
        <path d="M10 6.2V10.5M10 13.6H10.01" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      </svg>
      <div>
        {title && <span className="notice-title">{title}</span>}
        <div>{children}</div>
      </div>
    </div>
  );
}

export function Disclaimer({ children }) {
  return (
    <div className="notice notice-neutral" style={{ marginTop: 16 }}>
      <div style={{ fontSize: "0.82rem", color: "#4C585F" }}>
        <strong style={{ color: "#202B33" }}>Important notice: </strong>
        {children}
      </div>
    </div>
  );
}

const ATTR_LABELS = {
  occupation: "Occupation",
  beneficiary_group: "Beneficiary group",
  scheme_category: "Category",
  gender: "Gender",
  marital_status: "Marital status",
  disability_status: "Disability status",
  education_level: "Education level",
};

const RELEVANCE_TONE = {
  STRONG: "ok",
  POTENTIAL: "teal",
  LIMITED: "neutral",
};

export function SchemeMetadata({ scheme }) {
  const govLabel =
    scheme.government_level === "STATE" && scheme.owner_state_code
      ? `State · ${scheme.owner_state_code}`
      : "Central Government";

  return (
    <div className="meta-strip">
      <span className="mono text-muted">{scheme.scheme_id}</span>
      <StatusBadge status={scheme.government_level} label={govLabel} tone={scheme.government_level === "STATE" ? "navy" : "teal"} />
      {scheme.scheme_category && (
        <span className="badge badge-neutral">{formatCategory(scheme.scheme_category)}</span>
      )}
      <StatusBadge status={scheme.verification_status} />
      {scheme.geographic_applicability_status === "UNKNOWN" && (
        <StatusBadge
          status="UNKNOWN_NULL"
          label="Geographical applicability not verified."
          tone="amber"
        />
      )}
      <span className="badge badge-neutral">v{String(scheme.rule_version || "v1").replace(/^v/i, "")}</span>
    </div>
  );
}

function formatCitizenGap(raw) {
  if (!raw) return "";
  return String(raw)
    .replace(/\s*\(SQL NULL\)/gi, "")
    .replace(/\s+in V4\.1/gi, "")
    .replace(/\bnot researched\b/gi, "not yet available")
    .trim();
}

export function SchemeResult({ scheme, isRecommendation = false }) {
  const relevanceTone = RELEVANCE_TONE[scheme.relevance_tier] || "teal";
  const matchedAttrLabels = (scheme.matched_attributes || []).map(
    (attr) => ATTR_LABELS[attr] || attr,
  );
  const unknownItems = scheme.unknown_details || [];
  const gapItems = (scheme.missing_catalogue_info || []).map(formatCitizenGap).filter(Boolean);

  return (
    <article className="scheme-row">
      <div>
        <Link to={`/schemes/${scheme.scheme_id}`} className="scheme-row-title">
          {scheme.scheme_name}
        </Link>
        <SchemeMetadata scheme={scheme} />

        {isRecommendation && scheme.description && (
          <p className="scheme-reason text-muted" style={{ marginBottom: 6 }}>
            {scheme.description}
          </p>
        )}

        {isRecommendation && scheme.beneficiary_groups?.length > 0 && (
          <p className="scheme-gaps" style={{ marginTop: 2, marginBottom: 6 }}>
            <strong>Target group:</strong> {scheme.beneficiary_groups.join(", ")}
          </p>
        )}

        {isRecommendation && scheme.discovery_reason && (
          <p className="scheme-reason">{scheme.discovery_reason}</p>
        )}

        {!isRecommendation && scheme.implementing_ministry_department && (
          <p className="scheme-reason text-muted">{scheme.implementing_ministry_department}</p>
        )}

        <div className="scheme-gaps" style={{ display: "flex", flexWrap: "wrap", gap: "8px 14px", alignItems: "center" }}>
          {isRecommendation ? (
            <StatusBadge
              status={scheme.relevance_tier || "POTENTIAL"}
              label={scheme.relevance_label || "Potential catalogue relevance"}
              tone={relevanceTone}
            />
          ) : (
            <span>Catalogue only — eligibility not evaluated</span>
          )}
          {matchedAttrLabels.length > 0 && (
            <span>
              <strong>Matched:</strong> {matchedAttrLabels.join(", ")}
            </span>
          )}
          {scheme.last_verified_at && <span>Last checked: {scheme.last_verified_at}</span>}
          {!scheme.rule_evaluation_available && (
            <span style={{ color: "#8C5A18", fontWeight: 500 }}>Eligibility not evaluated</span>
          )}
        </div>

        {isRecommendation && unknownItems.length > 0 && (
          <p className="scheme-gaps">
            <strong>Unknown criteria:</strong> {unknownItems.slice(0, 2).join(" ")}
            {unknownItems.length > 2 ? ` (+${unknownItems.length - 2} more)` : ""}
          </p>
        )}

        {isRecommendation && gapItems.length > 0 && (
          <p className="scheme-gaps">
            <strong>Unavailable info:</strong> {gapItems.slice(0, 3).join(" · ")}
            {gapItems.length > 3 ? ` (+${gapItems.length - 3} more)` : ""}
          </p>
        )}
      </div>

      <div className="scheme-row-actions">
        <Link to={`/schemes/${scheme.scheme_id}`} className="btn btn-secondary btn-sm">
          View details
        </Link>
        <Link to={`/schemes/${scheme.scheme_id}/documents`} className="btn btn-ghost btn-sm">
          Documents
        </Link>
      </div>
    </article>
  );
}

export function DocumentChecklistItem({ item, selectedStatus, onSelectStatus }) {
  const options = [
    { key: "HAVE_IT", label: "Have it", activeClass: "selected-have" },
    { key: "NEED_TO_OBTAIN", label: "Need to obtain", activeClass: "selected-need" },
    { key: "NOT_SURE", label: "Not sure", activeClass: "selected-unsure" },
  ];

  return (
    <div className="doc-row">
      <div>
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 8, marginBottom: 4 }}>
          <strong style={{ color: "#142B3B", fontSize: "0.95rem" }}>{item.document_name}</strong>
          <span className="mono text-muted">{item.document_id}</span>
          <StatusBadge
            status={item.requirement_label}
            label={
              item.requirement_label === "MANDATORY"
                ? "Mandatory"
                : item.requirement_label === "OPTIONAL_CONDITIONAL"
                  ? "Conditional / optional"
                  : "Requirement unknown"
            }
            tone={item.requirement_label === "MANDATORY" ? "navy" : "neutral"}
          />
          <StatusBadge status={item.verification_status} />
        </div>

        {item.condition && (
          <p className="field-hint" style={{ marginTop: 4 }}>
            <strong>Condition:</strong> {item.condition}
          </p>
        )}
        {item.notes && <p className="field-hint">{item.notes}</p>}
        {item.issuing_authority && (
          <p className="field-hint">
            <strong>Issuing authority:</strong> {item.issuing_authority}
          </p>
        )}
        {item.source_reference?.source_url && (
          <p className="field-hint" style={{ marginTop: 4 }}>
            Source:{" "}
            <a href={item.source_reference.source_url} target="_blank" rel="noopener noreferrer">
              {item.source_reference.source_title || item.source_reference.source_url}
            </a>
          </p>
        )}
      </div>

      <div className="doc-toggle-group" role="group" aria-label={`Status for ${item.document_name}`}>
        {options.map((opt) => (
          <button
            key={opt.key}
            type="button"
            className={`doc-toggle-btn ${selectedStatus === opt.key ? opt.activeClass : ""}`}
            aria-pressed={selectedStatus === opt.key}
            onClick={() => onSelectStatus(item.document_id, opt.key)}
          >
            {opt.label}
          </button>
        ))}
      </div>
    </div>
  );
}
