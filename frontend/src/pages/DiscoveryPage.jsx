import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { FormField, SecondaryButton, SelectField } from "../components/Controls";
import { Disclaimer, SectionHeader } from "../components/Display";
import { EmptyState, ErrorState } from "../components/States";
import { INDIAN_STATES, SCHEME_CATEGORIES, getStateName } from "../lib/constants";
import {
  cleanText,
  formatGovLevel,
  formatSchemeCategory,
} from "../lib/displayUtils";
import { loadProfile } from "../lib/storage";
import { v5Api } from "../lib/v5Api";

const PAGE_SIZE = 10;

const OCCUPATION_CATEGORY_PRIORITY = {
  student: ["education", "research", "award"],
  farmer: ["agriculture"],
  "self-employed": ["entrepreneurship", "employment"],
  entrepreneur: ["entrepreneurship", "employment"],
  business: ["entrepreneurship", "employment"],
  "daily wage worker": ["employment", "social_welfare", "housing"],
  unemployed: ["employment", "social_welfare", "entrepreneurship"],
  retired: ["social_welfare", "health", "housing"],
  salaried: ["health", "housing", "social_welfare"],
};

function getProfileRelevanceScore(scheme, profile) {
  if (!profile) return 0;
  let score = 0;
  const occ = cleanText(profile.occupation).toLowerCase();
  const cat = cleanText(scheme?.category).toLowerCase();
  const name = cleanText(scheme?.scheme_name).toLowerCase();
  const desc = cleanText(scheme?.description).toLowerCase();
  const text = `${name} ${desc}`;

  const preferredCats = OCCUPATION_CATEGORY_PRIORITY[occ] || [];
  const catIdx = preferredCats.indexOf(cat);
  if (catIdx >= 0) score += 100 - catIdx * 15;

  const isScholarshipOrEdu =
    cat === "education" ||
    /scholarship|fellowship|student|tuition|hostel|stipend/.test(name);
  const isAgriBusinessOrFarm =
    cat === "agriculture" ||
    /agri-clinics|agrisure|kisan|krishi|farmer|crop|farm fund|agri-entrepreneur/.test(name);

  if (occ === "student") {
    if (isScholarshipOrEdu) score += 60;
    if (isAgriBusinessOrFarm && !isScholarshipOrEdu) score -= 50;
  } else if (occ === "farmer") {
    if (isAgriBusinessOrFarm) score += 50;
  } else if (occ === "self-employed" || occ === "entrepreneur" || occ === "business") {
    if (cat === "entrepreneurship" || /startup|enterprise|business|entrepreneur|loan|mudra/.test(text)) {
      score += 50;
    }
  } else if (occ === "unemployed") {
    if (cat === "employment" || /employment|job|skill|training|rozgar/.test(text)) {
      score += 50;
    }
  }

  const gender = cleanText(profile.gender).toLowerCase();
  if (gender === "female" && (cat === "women_child" || /women|mahila|girl|maternal/.test(text))) {
    score += 40;
  }

  const disability = cleanText(profile.disability_status).toLowerCase();
  if (disability === "yes" && /disab|divyang|pwd|handicap/.test(text)) {
    score += 45;
  }

  const age = Number(profile.age);
  if (!Number.isNaN(age) && age > 0) {
    if (age >= 60 && /senior|pension|old age|elderly|retired/.test(text)) score += 35;
    if (age <= 25 && /youth|student|scholarship|fellowship/.test(text)) score += 20;
  }

  const income = Number(profile.annual_family_income);
  if (!Number.isNaN(income) && income >= 0 && income <= 300000 && /low income|bpl|poor|ews|financial assistance|allowance/.test(text)) {
    score += 15;
  }

  return score;
}

function SmallDocIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 18 18" fill="none" aria-hidden="true">
      <path
        d="M5 2.75H10.75L13.5 5.5V14C13.5 14.69 12.94 15.25 12.25 15.25H5C4.31 15.25 3.75 14.69 3.75 14V4C3.75 3.31 4.31 2.75 5 2.75Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path d="M10.5 2.9V5.7H13.3" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
      <path d="M6.4 9.1H10.9M6.4 11.9H9.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}

function DiscoverySkeletonList() {
  return (
    <div className="discovery-card-stack" aria-busy="true" aria-label="Loading schemes">
      {[0, 1, 2, 3].map((idx) => (
        <div key={idx} className="discovery-card skeleton-card-standalone">
          <div className="skeleton skeleton-line skeleton-line-lg" />
          <div className="skeleton skeleton-line" style={{ width: "38%" }} />
          <div className="skeleton skeleton-line" style={{ width: "86%" }} />
        </div>
      ))}
    </div>
  );
}

function V5SchemeCard({ scheme }) {
  const govLabel = formatGovLevel(scheme.level, scheme.applicable_states);
  const categoryLabel = formatSchemeCategory(scheme.category);
  const description = cleanText(scheme.description);
  const benefitCount = Number(scheme.benefit_count) || 0;
  const isVerified = scheme.verified === true;

  return (
    <article className="discovery-card">
      <div className="discovery-card-main">
        <div className="discovery-card-head">
          <Link to={`/schemes/${scheme.scheme_id}`} className="discovery-card-title">
            {scheme.scheme_name}
          </Link>
          {isVerified && <span className="badge badge-ok">Verified</span>}
        </div>

        <div className="discovery-meta-row">
          <span className="mono text-muted">{scheme.scheme_id}</span>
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
        </div>

        {description && <p className="v5-scheme-desc">{description}</p>}

        {benefitCount > 0 && (
          <p className="discovery-benefit-pill">
            <span className="discovery-benefit-dot" aria-hidden="true" />
            <span>
              {benefitCount === 1
                ? "1 benefit available"
                : `${benefitCount} benefits available`}
            </span>
          </p>
        )}
      </div>

      <div className="discovery-card-actions">
        <Link to={`/schemes/${scheme.scheme_id}`} className="btn btn-primary btn-sm">
          View overview
        </Link>
        <Link
          to={`/schemes/${scheme.scheme_id}/documents`}
          className="discovery-docs-link"
        >
          <SmallDocIcon />
          <span>View documents</span>
        </Link>
      </div>
    </article>
  );
}

export function DiscoveryPage() {
  const [savedProfile] = useState(() => loadProfile() || {});
  const [savedState] = useState(() => cleanText(savedProfile?.state));
  const [hasProfile] = useState(() =>
    Object.values(savedProfile).some((v) => cleanText(v) !== ""),
  );
  const [hasOccupation] = useState(() => cleanText(savedProfile?.occupation) !== "");

  const [filtersOpen, setFiltersOpen] = useState(true);
  const [filters, setFilters] = useState({
    search: "",
    level: "",
    state: savedState,
    category: "",
    verification: "",
  });
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(filters.search);
    }, 180);
    return () => clearTimeout(timer);
  }, [filters.search]);

  const fetchSchemes = useCallback(async (queryParams) => {
    setLoading(true);
    setError("");
    try {
      const result = await v5Api.listSchemes(queryParams);
      setData(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchSchemes({
      search: debouncedSearch,
      level: filters.level,
      state: filters.state,
      category: filters.category,
      verification: filters.verification,
      page: 1,
      page_size: 100,
    });
  }, [
    debouncedSearch,
    filters.level,
    filters.state,
    filters.category,
    filters.verification,
    fetchSchemes,
  ]);

  function updateFilter(key, value) {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  }

  function resetFilters() {
    setFilters({
      search: "",
      level: "",
      state: "",
      category: "",
      verification: "",
    });
    setDebouncedSearch("");
    setPage(1);
  }

  const stateOptions = useMemo(
    () =>
      INDIAN_STATES.map((s) => ({
        value: s.code,
        label: `${s.name} (${s.code})`,
      })),
    [],
  );

  const activeFilterCount = useMemo(() => {
    return [
      filters.search.trim(),
      filters.level,
      filters.state,
      filters.category,
      filters.verification,
    ].filter(Boolean).length;
  }, [filters]);

  const resultContextLabel = useMemo(() => {
    const parts = [];
    if (filters.verification === "verified") parts.push("verified");
    if (filters.verification === "unverified") parts.push("unverified");
    if (filters.level === "CENTRAL") parts.push("Central Government");
    if (filters.level === "STATE") parts.push("State Government");
    if (filters.category) parts.push(formatSchemeCategory(filters.category));
    const tail = [];
    if (filters.state) tail.push(`for ${getStateName(filters.state)}`);
    if (debouncedSearch.trim()) tail.push(`matching "${debouncedSearch.trim()}"`);
    return {
      qualifier: parts.join(" "),
      tail: tail.join(" "),
    };
  }, [filters, debouncedSearch]);

  const allRankedSchemes = useMemo(() => {
    const raw = Array.isArray(data?.schemes) ? data.schemes : [];
    if (!hasProfile) return raw;
    return [...raw].sort(
      (a, b) => getProfileRelevanceScore(b, savedProfile) - getProfileRelevanceScore(a, savedProfile),
    );
  }, [data?.schemes, hasProfile, savedProfile]);

  const total = allRankedSchemes.length || Number(data?.total) || 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const currentPage = Math.min(Math.max(1, page), totalPages);
  const startIdx = (currentPage - 1) * PAGE_SIZE;
  const endIdx = Math.min(startIdx + PAGE_SIZE, total);
  const schemes = allRankedSchemes.slice(startIdx, startIdx + PAGE_SIZE);
  const pageNumbers = Array.from({ length: totalPages }, (_, i) => i + 1);

  return (
    <>
      <div className="page-band discovery-page-band">
        <div className="container">
          <div className="discovery-intro-row">
            <SectionHeader
              as="h1"
              eyebrow="Step 2 of 4 · Scheme Discovery"
              title="Discover Government Schemes"
              description="Find government schemes, explore their benefits and understand the requirements that matter to you."
            />
            <SecondaryButton to="/profile" size="sm">
              {hasProfile ? "Edit profile" : "Add citizen profile"}
            </SecondaryButton>
          </div>
        </div>
      </div>

      <div className="container">
        <div className="surface discovery-filter-panel">
          <div className="discovery-filter-head">
            <div className="discovery-filter-title-wrap">
              <span className="discovery-filter-title">Search &amp; filters</span>
              {activeFilterCount > 0 && (
                <span className="badge badge-teal">
                  {activeFilterCount} active
                </span>
              )}
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <SecondaryButton
                size="sm"
                variant="ghost"
                disabled={activeFilterCount === 0}
                onClick={resetFilters}
              >
                Reset filters
              </SecondaryButton>
              <SecondaryButton
                size="sm"
                variant="secondary"
                aria-expanded={filtersOpen}
                onClick={() => setFiltersOpen((o) => !o)}
              >
                {filtersOpen ? "Hide filters" : "Show filters"}
              </SecondaryButton>
            </div>
          </div>

          <div className={`filter-collapse ${filtersOpen ? "" : "closed"}`}>
            <div className="filter-collapse-inner">
              <div className="filter-bar discovery-filter-grid">
                <div className={filters.search.trim() ? "filter-field-active" : undefined}>
                  <FormField
                    id="search-keyword"
                    label="Search"
                    placeholder="Scheme name, keyword, or ID"
                    value={filters.search}
                    onChange={(v) => updateFilter("search", v)}
                  />
                </div>
                <div className={filters.level ? "filter-field-active" : undefined}>
                  <SelectField
                    id="filter-level"
                    label="Level"
                    value={filters.level}
                    onChange={(v) => updateFilter("level", v)}
                    placeholder="All levels"
                    options={[
                      { value: "CENTRAL", label: "Central Government" },
                      { value: "STATE", label: "State Government" },
                    ]}
                  />
                </div>
                <div className={filters.state ? "filter-field-active" : undefined}>
                  <SelectField
                    id="filter-state"
                    label="State"
                    value={filters.state}
                    onChange={(v) => updateFilter("state", v)}
                    placeholder="All states"
                    options={stateOptions}
                  />
                </div>
                <div className={filters.category ? "filter-field-active" : undefined}>
                  <SelectField
                    id="filter-category"
                    label="Category"
                    value={filters.category}
                    onChange={(v) => updateFilter("category", v)}
                    placeholder="All categories"
                    options={SCHEME_CATEGORIES.map((c) => ({
                      value: c,
                      label: formatSchemeCategory(c),
                    }))}
                  />
                </div>
                <div className={filters.verification ? "filter-field-active" : undefined}>
                  <SelectField
                    id="filter-verif"
                    label="Verification"
                    value={filters.verification}
                    onChange={(v) => updateFilter("verification", v)}
                    placeholder="Any status"
                    options={[
                      { value: "verified", label: "Verified" },
                      { value: "unverified", label: "Unverified" },
                    ]}
                  />
                </div>
              </div>
            </div>
          </div>
        </div>

        {loading && <DiscoverySkeletonList />}

        {!loading && error && (
          <ErrorState
            title="Unable to load schemes"
            message={error}
            onRetry={() =>
              fetchSchemes({
                search: debouncedSearch,
                level: filters.level,
                state: filters.state,
                category: filters.category,
                verification: filters.verification,
                page,
                page_size: PAGE_SIZE,
              })
            }
          />
        )}

        {!loading && !error && schemes.length === 0 && (
          <EmptyState
            title="No schemes match these filters"
            description="Try a different keyword or reset one or more filters to browse more schemes."
            actionLabel="Reset filters"
            onAction={resetFilters}
          />
        )}

        {!loading && !error && schemes.length > 0 && (
          <>
            {hasOccupation && (
              <div
                style={{
                  marginBottom: 14,
                  padding: "12px 16px",
                  borderRadius: 10,
                  background: "var(--color-primary-tint)",
                  border: "1px solid #C6EDD7",
                }}
              >
                <div style={{ fontWeight: 700, fontSize: "0.98rem", color: "var(--color-navy)" }}>
                  Top 10 Schemes for Your Profile
                </div>
                <div style={{ fontSize: "0.84rem", color: "var(--color-text-secondary)", marginTop: 2 }}>
                  These schemes are ranked according to your profile, including your age, income,
                  occupation, education and other relevant details.
                </div>
              </div>
            )}

            <div className="discovery-summary-row">
              <span>
                Showing <strong>{startIdx + 1}–{endIdx}</strong> of <strong>{total}</strong>{" "}
                {resultContextLabel.qualifier ? `${resultContextLabel.qualifier} ` : ""}
                {total === 1 ? "scheme" : "schemes"}
                {resultContextLabel.tail ? ` ${resultContextLabel.tail}` : ""}
              </span>
              {totalPages > 1 && (
                <span>
                  Page <strong>{currentPage}</strong> of <strong>{totalPages}</strong>
                </span>
              )}
            </div>

            <div
              key={`v5-page-${currentPage}`}
              className="discovery-card-stack discovery-cards-animated"
            >
              {schemes.map((scheme) => (
                <V5SchemeCard key={scheme.scheme_id} scheme={scheme} />
              ))}
            </div>

            {totalPages > 1 && (
              <nav className="pagination discovery-pagination" aria-label="Pagination">
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
                  <SecondaryButton
                    size="sm"
                    disabled={currentPage <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    ← Previous
                  </SecondaryButton>
                  {pageNumbers.map((num) => (
                    <button
                      key={num}
                      type="button"
                      aria-current={num === currentPage ? "page" : undefined}
                      onClick={() => setPage(num)}
                      style={{
                        minWidth: 34,
                        height: 34,
                        padding: "0 10px",
                        borderRadius: 8,
                        border: num === currentPage ? "1px solid #168747" : "1px solid var(--color-border)",
                        background: num === currentPage ? "#168747" : "var(--color-surface)",
                        color: num === currentPage ? "#FFFFFF" : "var(--color-text)",
                        fontWeight: 600,
                        fontSize: "0.85rem",
                        cursor: "pointer",
                      }}
                    >
                      {num}
                    </button>
                  ))}
                  <SecondaryButton
                    size="sm"
                    disabled={currentPage >= totalPages}
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  >
                    Next →
                  </SecondaryButton>
                </div>
              </nav>
            )}
          </>
        )}

        <Disclaimer>
          Information shown here is for scheme discovery and preparation. Always confirm current
          eligibility requirements and apply directly through official government portals.
        </Disclaimer>
      </div>
    </>
  );
}
