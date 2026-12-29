import { Link } from "react-router-dom";
import { PrimaryButton, SecondaryButton } from "../components/Controls";
import { Disclaimer, SectionHeader } from "../components/Display";

function ClipboardIcon() {
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <rect x="6" y="6" width="16" height="18" rx="3" stroke="currentColor" strokeWidth="1.9" />
      <path d="M10.5 6V4.8C10.5 4.08 11.08 3.5 11.8 3.5H16.2C16.92 3.5 17.5 4.08 17.5 4.8V6" stroke="currentColor" strokeWidth="1.9" />
      <path d="M10.2 12.2L12.1 14.1L16.2 10.5" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M10.2 18.2H17.8" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  );
}

function SearchIcon() {
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <circle cx="12.8" cy="12.8" r="6.8" stroke="currentColor" strokeWidth="1.9" />
      <path d="M17.8 17.8L22.5 22.5" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" />
      <path d="M10.2 12.8H15.4M12.8 10.2V15.4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" opacity="0.55" />
    </svg>
  );
}

function DocumentCheckIcon() {
  return (
    <svg width="28" height="28" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <path d="M8 4.5H16.5L21 9V21.5C21 22.6 20.1 23.5 19 23.5H8C6.9 23.5 6 22.6 6 21.5V6.5C6 5.4 6.9 4.5 8 4.5Z" stroke="currentColor" strokeWidth="1.9" strokeLinejoin="round" />
      <path d="M16.2 4.8V9.2H20.6" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <path d="M9.8 15.8L12.1 18.1L16.8 13.4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function StepArrowHorizontal({ gradId }) {
  return (
    <div className="hiw-arrow-h" aria-hidden="true">
      <svg width="48" height="24" viewBox="0 0 56 28" fill="none" preserveAspectRatio="xMidYMid meet">
        <defs>
          <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#167C78" stopOpacity="0.18" />
            <stop offset="50%" stopColor="#2BA68A" stopOpacity="0.85" />
            <stop offset="100%" stopColor="#167C78" stopOpacity="0.35" />
          </linearGradient>
        </defs>
        <path
          d="M4 14H48"
          stroke={`url(#${gradId})`}
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeDasharray="6 6"
          className="hiw-arrow-line"
        />
        <path
          d="M41 7.5L49 14L41 20.5"
          stroke="#167C78"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="hiw-arrow-head"
        />
      </svg>
    </div>
  );
}

function StepArrowVertical() {
  return (
    <div className="hiw-arrow-v" aria-hidden="true">
      <svg width="24" height="32" viewBox="0 0 24 32" fill="none">
        <path
          d="M12 3V26"
          stroke="#2BA68A"
          strokeOpacity="0.55"
          strokeWidth="2"
          strokeLinecap="round"
          strokeDasharray="4 4"
        />
        <path
          d="M6.5 21L12 27L17.5 21"
          stroke="#167C78"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

const HOW_IT_WORKS_STEPS = [
  {
    id: "enter-details",
    stepLabel: "Step 01",
    title: "Enter Details",
    description:
      "Start by sharing your basic profile details. This helps YOJANASETU understand your circumstances and discover relevant schemes.",
    actionLabel: "Build your profile",
    to: "/profile",
    Icon: ClipboardIcon,
  },
  {
    id: "search-discover",
    stepLabel: "Step 02",
    title: "Search & Discover",
    description:
      "Explore government schemes and discover options that are relevant to your profile.",
    actionLabel: "Discover schemes",
    to: "/discover",
    Icon: SearchIcon,
  },
  {
    id: "select-apply",
    stepLabel: "Step 03",
    title: "Select & Apply",
    description:
      "Review eligibility requirements, prepare the required documents, and follow the official application instructions.",
    actionLabel: "Explore schemes",
    to: "/discover",
    Icon: DocumentCheckIcon,
  },
];

const TRUST_PRINCIPLES = [
  {
    num: "01",
    title: "No silent eligibility guesses",
    description:
      "Self-check items help you prepare without declaring official verdicts. Final eligibility always rests with the relevant government authority.",
  },
  {
    num: "02",
    title: "Unknown never means none",
    description:
      "Missing document lists and unverified criteria are clearly labelled so incomplete information is never mistaken for approval.",
  },
  {
    num: "03",
    title: "Private by design",
    description:
      "Your profile answers, checklist ticks, and document statuses stay in this browser tab only and are never written to a database.",
  },
];

export function LandingPage() {
  return (
    <>
      {/* ====================================================================
       * 1. PREMIUM HERO SECTION
       * ==================================================================== */}
      <section className="ys-hero">
        <div className="ys-hero-bg" aria-hidden="true">
          <div className="ys-ambient-orb ys-hero-orb-1" />
          <div className="ys-ambient-orb ys-hero-orb-2" />
          <div className="ys-dot-grid ys-hero-dots" />
        </div>

        <div className="container ys-hero-grid">
          <div className="ys-hero-copy-col">
            <span className="eyebrow">YOJANASETU · Scheme Discovery &amp; Readiness</span>
            <h1 className="ys-hero-heading">
              Government schemes, made easier.
            </h1>
            <p className="ys-hero-copy">
              Discover government schemes relevant to your profile, understand their
              requirements, and prepare confidently for your next step.
            </p>
            <div className="hero-actions">
              <PrimaryButton to="/profile">Build Your Profile</PrimaryButton>
              <SecondaryButton to="/discover">Explore Schemes</SecondaryButton>
            </div>
          </div>

          {/* Subtle illustrative UI visual (strictly decorative — zero fake stats) */}
          <div className="ys-hero-visual" aria-hidden="true">
            <div className="ys-hero-visual-glow" />

            <div className="ys-float-card ys-float-search">
              <div className="ys-mini-search-bar">
                <svg width="15" height="15" viewBox="0 0 20 20" fill="none">
                  <circle cx="9" cy="9" r="5.5" stroke="#167C78" strokeWidth="1.9" />
                  <path d="M13.2 13.2L17 17" stroke="#167C78" strokeWidth="1.9" strokeLinecap="round" />
                </svg>
                <span className="ys-mini-bar-line" />
              </div>
              <div className="ys-mini-chips">
                <span className="ys-mini-chip ys-mini-chip-teal">Central</span>
                <span className="ys-mini-chip">State</span>
                <span className="ys-mini-chip">Education</span>
              </div>
            </div>

            <div className="ys-float-card ys-float-main">
              <div className="ys-mini-card-head">
                <span className="ys-mini-dot" />
                <span className="ys-mini-heading">Application Readiness</span>
              </div>
              <ul className="ys-mini-checklist">
                <li>
                  <span className="ys-mini-check">✓</span>
                  <span>Profile details organized</span>
                </li>
                <li>
                  <span className="ys-mini-check">✓</span>
                  <span>Eligibility self-check</span>
                </li>
                <li>
                  <span className="ys-mini-check ys-mini-check-soft" />
                  <span className="ys-mini-muted">Document preparation</span>
                </li>
              </ul>
            </div>

            <div className="ys-float-card ys-float-pill">
              <svg width="16" height="16" viewBox="0 0 20 20" fill="none">
                <path d="M10 2.5L16.5 5.2V9.8C16.5 13.7 13.7 16.9 10 18C6.3 16.9 3.5 13.7 3.5 9.8V5.2L10 2.5Z" stroke="#167C78" strokeWidth="1.7" />
                <path d="M7.3 10.2L9.2 12.1L12.9 8.2" stroke="#167C78" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <span>Official portal guidance</span>
            </div>
          </div>
        </div>
      </section>

      {/* ====================================================================
       * 2. INTERACTIVE HOW-IT-WORKS SECTION
       * ==================================================================== */}
      <section className="ys-hiw-section" aria-labelledby="how-it-works-heading">
        <div className="ys-hiw-bg" aria-hidden="true">
          <div className="ys-dot-grid ys-hiw-dots-tl" />
          <div className="ys-dot-grid ys-hiw-dots-br" />
          <div className="ys-ambient-orb ys-hiw-orb-left" />
          <div className="ys-ambient-orb ys-hiw-orb-right" />
        </div>

        <div className="container ys-hiw-container">
          <div className="ys-hiw-header">
            <span className="eyebrow">HOW IT WORKS</span>
            <h2 id="how-it-works-heading" className="ys-hiw-heading">
              Easy steps to discover and prepare for Government Schemes
            </h2>
            <p className="ys-hiw-subcopy">
              Three simple steps to move from profile creation to scheme discovery and
              application preparation.
            </p>
          </div>

          <div className="ys-hiw-grid">
            {HOW_IT_WORKS_STEPS.map((step, index) => {
              const Icon = step.Icon;
              return (
                <div key={step.id} className="ys-hiw-slot">
                  <Link to={step.to} className={`hiw-card hiw-card-${index + 1}`}>
                    <span className="hiw-card-glow" aria-hidden="true" />
                    <span className="hiw-card-frame" aria-hidden="true">
                      <span className="hiw-card-rotor" />
                    </span>
                    <span className="hiw-card-surface">
                      <span className="hiw-card-top">
                        <span className="hiw-icon-wrap">
                          <Icon />
                        </span>
                        <span className="hiw-step-tag">{step.stepLabel}</span>
                      </span>

                      <span className="hiw-card-title">{step.title}</span>
                      <span className="hiw-card-desc">{step.description}</span>

                      <span className="hiw-card-action">
                        <span>{step.actionLabel}</span>
                        <span className="hiw-action-arrow" aria-hidden="true">→</span>
                      </span>
                    </span>
                  </Link>

                  {index < HOW_IT_WORKS_STEPS.length - 1 && (
                    <>
                      <StepArrowHorizontal gradId={`hiwArrowGrad${index + 1}`} />
                      <StepArrowVertical />
                    </>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ====================================================================
       * 3. TRUST PRINCIPLES & TRANSPARENCY BAND
       * ==================================================================== */}
      <section className="ys-trust-section">
        <div className="container">
          <SectionHeader
            eyebrow="Built for Transparency"
            title="Clear guidance without misleading claims"
            description="Every step keeps scheme discovery, eligibility self-checks, and document preparation distinct—with direct links to official government portals."
          />

          <div className="ys-trust-grid">
            {TRUST_PRINCIPLES.map((item) => (
              <article key={item.num} className="ys-trust-card">
                <span className="badge badge-teal">{item.num}</span>
                <h3>{item.title}</h3>
                <p>{item.description}</p>
              </article>
            ))}
          </div>

          <div className="ys-guidance-strip">
            <div>
              <h3>Central &amp; State coverage</h3>
              <p>
                Browse Central and State government schemes with clear filtering by level,
                state, category, and verification status.
              </p>
            </div>
            <div>
              <h3>Direct official sources</h3>
              <p>
                YOJANASETU provides preparation guidance only. Applications are always
                submitted directly through official government channels.
              </p>
            </div>
          </div>

          <Disclaimer>
            YOJANASETU helps you discover published government welfare schemes and organize
            preparation steps. Automated eligibility decisions are currently turned off until
            scheme criteria are verified. Always confirm current rules and apply directly through
            official government portals.
          </Disclaimer>
        </div>
      </section>
    </>
  );
}
