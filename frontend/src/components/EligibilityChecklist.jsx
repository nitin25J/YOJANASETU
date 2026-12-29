import { useEffect, useMemo, useState } from "react";
import { SecondaryButton } from "./Controls";
import { VerificationNotice } from "./Display";
import { cleanText } from "../lib/displayUtils";
import {
  clearEligibilityChecklist,
  loadEligibilityChecklist,
  saveEligibilityChecklist,
} from "../lib/storage";
import {
  normalizeUsableCriteria,
  resolveEligibilityGroups,
} from "../lib/v5Readiness";

/**
 * Interactive citizen self-assessment checklist powered exclusively by V5
 * eligibility criteria. Supports AND groups (confirm all) and OR groups
 * (confirm at least one). Never calculates eligibility verdicts or percentages.
 */
export function EligibilityChecklist({
  schemeId,
  criteria = [],
  criteriaGroups = [],
  officialSources = [],
  loading = false,
  error = "",
  onRetry,
}) {
  const [checkedMap, setCheckedMap] = useState(() => loadEligibilityChecklist(schemeId));

  useEffect(() => {
    setCheckedMap(loadEligibilityChecklist(schemeId));
  }, [schemeId]);

  const usableCriteria = useMemo(
    () => normalizeUsableCriteria(criteria),
    [criteria],
  );

  // Build renderable groups strictly from shared V5 grouping helper
  const resolvedGroups = useMemo(
    () => resolveEligibilityGroups(usableCriteria, criteriaGroups),
    [usableCriteria, criteriaGroups],
  );

  function toggleCriterion(criterionId) {
    setCheckedMap((prev) => {
      const next = { ...prev };
      if (next[criterionId]) {
        delete next[criterionId];
      } else {
        next[criterionId] = true;
      }
      saveEligibilityChecklist(schemeId, next);
      return next;
    });
  }

  function handleReset() {
    clearEligibilityChecklist(schemeId);
    setCheckedMap({});
  }

  if (loading) {
    return (
      <section className="detail-section checklist-section-priority" aria-busy="true">
        <h2>Check your eligibility</h2>
        <div className="skeleton skeleton-line" style={{ width: "65%" }} />
        <div className="skeleton skeleton-box" />
        <div className="skeleton skeleton-box" />
      </section>
    );
  }

  if (error) {
    return (
      <section className="detail-section checklist-section-priority">
        <h2>Check your eligibility</h2>
        <div className="notice notice-neutral" role="alert" style={{ justifyContent: "space-between", alignItems: "center", flexWrap: "wrap" }}>
          <span>{error}</span>
          {onRetry && (
            <SecondaryButton size="sm" onClick={onRetry}>
              Try again
            </SecondaryButton>
          )}
        </div>
      </section>
    );
  }

  // Zero usable criteria -> clean guidance message + available official links (no blank cards)
  if (usableCriteria.length === 0) {
    return (
      <section className="detail-section checklist-section-priority">
        <h2>Check your eligibility</h2>
        <VerificationNotice tone="teal" title="Please review the official scheme guidelines before proceeding.">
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
            <span>Use the official department channels to confirm the latest requirements before applying.</span>
          )}
        </VerificationNotice>
      </section>
    );
  }

  const confirmedCount = usableCriteria.filter((c) => Boolean(checkedMap[c.criterion_id])).length;
  const completedGroupsCount = resolvedGroups.filter((g) =>
    g.group_operator === "OR"
      ? g.items.some((it) => Boolean(checkedMap[it.criterion_id]))
      : g.items.every((it) => Boolean(checkedMap[it.criterion_id])),
  ).length;
  const allGroupsComplete = resolvedGroups.length > 0 && completedGroupsCount === resolvedGroups.length;
  const ratio = usableCriteria.length > 0 ? Math.min(1, confirmedCount / usableCriteria.length) : 0;

  return (
    <section className="detail-section checklist-section-priority" aria-labelledby="eligibility-checklist-heading">
      <div className="section-heading-row">
        <div>
          <h2 id="eligibility-checklist-heading" style={{ margin: 0, padding: 0, border: 0 }}>
            Check your eligibility
          </h2>
          <p className="field-hint" style={{ marginTop: 6 }}>
            Review the requirements below. Tick each box when you confirm that you meet the requirement.
          </p>
        </div>
        {confirmedCount > 0 && (
          <SecondaryButton size="sm" variant="ghost" onClick={handleReset}>
            Reset checklist
          </SecondaryButton>
        )}
      </div>

      {/* Self-confirmation progress (never an eligibility percentage) */}
      <div className="checklist-progress-wrap">
        <div className="checklist-progress-meta">
          <span>
            <strong>{confirmedCount}</strong> of <strong>{usableCriteria.length}</strong> criteria confirmed
          </span>
          <span className="text-muted">
            {completedGroupsCount} of {resolvedGroups.length} group{resolvedGroups.length === 1 ? "" : "s"} complete
          </span>
        </div>
        <div
          className="progress-bar-track"
          role="progressbar"
          aria-label="Self-assessment checklist progress"
          aria-valuenow={confirmedCount}
          aria-valuemin={0}
          aria-valuemax={usableCriteria.length}
        >
          <div
            className={`progress-bar-fill ${allGroupsComplete ? "ok" : ""}`}
            style={{ transform: `scaleX(${ratio})` }}
          />
        </div>
      </div>

      <div style={{ marginBottom: 18 }}>
        <VerificationNotice
          tone={allGroupsComplete ? "ok" : "neutral"}
          title={allGroupsComplete ? "Self-assessment complete" : "Self-assessment in progress"}
        >
          {allGroupsComplete
            ? "You have confirmed all the listed requirements in your self-assessment. Final eligibility is subject to verification by the relevant government authority."
            : "Review and confirm the remaining requirements to complete your self-assessment."}
        </VerificationNotice>
      </div>

      <div className="checklist-groups">
        {resolvedGroups.map((group) => {
          const isOr = group.group_operator === "OR";
          const groupDone = isOr
            ? group.items.some((it) => Boolean(checkedMap[it.criterion_id]))
            : group.items.every((it) => Boolean(checkedMap[it.criterion_id]));

          return (
            <div key={group.group_id} className={`checklist-group ${groupDone ? "is-complete" : ""}`}>
              <div className="checklist-group-head">
                <span className="checklist-group-title">{group.group_label}</span>
                <span className={`badge ${groupDone ? "badge-ok" : isOr ? "badge-teal" : "badge-neutral"}`}>
                  {groupDone
                    ? "Confirmed"
                    : isOr
                      ? "Confirm at least one (OR)"
                      : "Confirm all (AND)"}
                </span>
              </div>

              <div className="checklist-items">
                {group.items.map((item) => {
                  const checked = Boolean(checkedMap[item.criterion_id]);
                  const labelText = cleanText(item.label);
                  const inputId = `chk-${schemeId}-${item.criterion_id}`;
                  return (
                    <label
                      key={item.criterion_id}
                      htmlFor={inputId}
                      className={`checklist-item ${checked ? "is-checked" : ""}`}
                    >
                      <input
                        id={inputId}
                        type="checkbox"
                        className="checklist-checkbox"
                        checked={checked}
                        onChange={() => toggleCriterion(item.criterion_id)}
                      />
                      <span className="checklist-item-body">
                        {labelText && labelText !== group.group_label && (
                          <span className="checklist-item-label">{labelText}</span>
                        )}
                        <span className="checklist-item-text">{item.criterion_text}</span>
                      </span>
                    </label>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
