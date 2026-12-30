import { useState } from "react";
import { Link } from "react-router-dom";
import { PrimaryButton, SecondaryButton } from "../components/Controls";
import { Disclaimer, SectionHeader } from "../components/Display";
import { HeroDeviceShowcase } from "../components/HeroDeviceShowcase";
import { useAppPreferences } from "../context/AppPreferencesContext";

function ClipboardIcon() {
  return (
    <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <rect x="6" y="6" width="16" height="18" rx="3" stroke="currentColor" strokeWidth="1.9" />
      <path d="M10.5 6V4.8C10.5 4.08 11.08 3.5 11.8 3.5H16.2C16.92 3.5 17.5 4.08 17.5 4.8V6" stroke="currentColor" strokeWidth="1.9" />
      <path d="M10.2 12.2L12.1 14.1L16.2 10.5" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M10.2 18.2H17.8" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  );
}

function SearchIcon() {
  return (
    <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <circle cx="12.8" cy="12.8" r="6.8" stroke="currentColor" strokeWidth="1.9" />
      <path d="M17.8 17.8L22.5 22.5" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" />
      <path d="M10.2 12.8H15.4M12.8 10.2V15.4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" opacity="0.55" />
    </svg>
  );
}

function DocumentCheckIcon() {
  return (
    <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">
      <path d="M8 4.5H16.5L21 9V21.5C21 22.6 20.1 23.5 19 23.5H8C6.9 23.5 6 22.6 6 21.5V6.5C6 5.4 6.9 4.5 8 4.5Z" stroke="currentColor" strokeWidth="1.9" strokeLinejoin="round" />
      <path d="M16.2 4.8V9.2H20.6" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <path d="M9.8 15.8L12.1 18.1L16.8 13.4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function CategoryGlyph({ color = "#168747", path }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d={path} stroke={color} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function StepArrowHorizontal({ gradId }) {
  return (
    <div className="hiw-arrow-h" aria-hidden="true">
      <svg width="48" height="24" viewBox="0 0 56 28" fill="none" preserveAspectRatio="xMidYMid meet">
        <defs>
          <linearGradient id={gradId} x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#168747" stopOpacity="0.2" />
            <stop offset="50%" stopColor="#168747" stopOpacity="0.85" />
            <stop offset="100%" stopColor="#0D7540" stopOpacity="0.4" />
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
          stroke="#168747"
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
          stroke="#168747"
          strokeOpacity="0.55"
          strokeWidth="2"
          strokeLinecap="round"
          strokeDasharray="4 4"
        />
        <path
          d="M6.5 21L12 27L17.5 21"
          stroke="#168747"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

export function LandingPage() {
  const [activeTab, setActiveTab] = useState("categories");
  const [openFaq, setOpenFaq] = useState(0);
  const { t } = useAppPreferences();

  const BROWSE_TABS = [
    { id: "categories", label: t("browse.tabCategories") },
    { id: "states", label: t("browse.tabStates") },
    { id: "ministries", label: t("browse.tabMinistries") },
  ];

  const BROWSE_DATA = {
    categories: [
      { title: t("browse.cat1Title"), desc: t("browse.cat1Desc"), to: "/discover?category=Agriculture", color: "#168747", path: "M12 20V10M12 10C12 6.5 15 4 19 4C19 8 16.5 10 12 10ZM12 13C12 9.5 9 7 5 7C5 11 7.5 13 12 13Z" },
      { title: t("browse.cat2Title"), desc: t("browse.cat2Desc"), to: "/discover?category=Education", color: "#3976B8", path: "M3 9L12 4L21 9L12 14L3 9ZM6 11V16C6 17.7 8.7 19 12 19C15.3 19 18 17.7 18 16V11" },
      { title: t("browse.cat3Title"), desc: t("browse.cat3Desc"), to: "/discover?category=Health", color: "#168747", path: "M12 21C12 21 4 15.8 4 9.5C4 6.5 6.4 4.5 9 4.5C10.6 4.5 11.5 5.4 12 6.3C12.5 5.4 13.4 4.5 15 4.5C17.6 4.5 20 6.5 20 9.5C20 15.8 12 21 12 21Z" },
      { title: t("browse.cat4Title"), desc: t("browse.cat4Desc"), to: "/discover?category=Social+Welfare", color: "#F58220", path: "M16 11C17.7 11 19 9.7 19 8C19 6.3 17.7 5 16 5M8 11C9.7 11 11 9.7 11 8C11 6.3 9.7 5 8 5C6.3 5 5 6.3 5 8C5 9.7 6.3 11 8 11ZM3 19C3 16.2 5.2 14 8 14C10.8 14 13 16.2 13 19M15 14C18.3 14 21 16.2 21 19" },
      { title: t("browse.cat5Title"), desc: t("browse.cat5Desc"), to: "/discover?category=Business", color: "#3976B8", path: "M4 7H20V19H4V7ZM9 7V5C9 4.4 9.4 4 10 4H14C14.6 4 15 4.4 15 5V7M4 12H20" },
      { title: t("browse.cat6Title"), desc: t("browse.cat6Desc"), to: "/discover?category=Housing", color: "#168747", path: "M4 11L12 4L20 11M6 10V20H18V10M10 20V14H14V20" },
      { title: t("browse.cat7Title"), desc: t("browse.cat7Desc"), to: "/discover?category=Women", color: "#F58220", path: "M12 12C14.2 12 16 10.2 16 8C16 5.8 14.2 4 12 4C9.8 4 8 5.8 8 8C8 10.2 9.8 12 12 12ZM5 20C5 16.7 8.1 14 12 14C15.9 14 19 16.7 19 20" },
      { title: t("browse.cat8Title"), desc: t("browse.cat8Desc"), to: "/discover?category=Banking", color: "#3976B8", path: "M3 10L12 5L21 10H3ZM5 10V18M9.5 10V18M14.5 10V18M19 10V18M3 18H21" },
    ],
    states: [
      { title: t("browse.st1Title"), desc: t("browse.st1Desc"), to: "/discover?state=MH", color: "#168747", path: "M12 21C12 21 19 14.6 19 9.5C19 5.6 15.9 2.5 12 2.5C8.1 2.5 5 5.6 5 9.5C5 14.6 12 21 12 21ZM12 12C13.4 12 14.5 10.9 14.5 9.5C14.5 8.1 13.4 7 12 7C10.6 7 9.5 8.1 9.5 9.5C9.5 10.9 10.6 12 12 12Z" },
      { title: t("browse.st2Title"), desc: t("browse.st2Desc"), to: "/discover?state=MP", color: "#F58220", path: "M12 21C12 21 19 14.6 19 9.5C19 5.6 15.9 2.5 12 2.5C8.1 2.5 5 5.6 5 9.5C5 14.6 12 21 12 21ZM12 12C13.4 12 14.5 10.9 14.5 9.5C14.5 8.1 13.4 7 12 7C10.6 7 9.5 8.1 9.5 9.5C9.5 10.9 10.6 12 12 12Z" },
      { title: t("browse.st3Title"), desc: t("browse.st3Desc"), to: "/discover?level=CENTRAL", color: "#3976B8", path: "M12 21C17 21 21 17 21 12C21 7 17 3 12 3C7 3 3 7 3 12C3 17 7 21 12 21ZM3 12H21M12 3C14.5 6 15.5 9 15.5 12C15.5 15 14.5 18 12 21C9.5 18 8.5 15 8.5 12C8.5 9 9.5 6 12 3Z" },
    ],
    ministries: [
      { title: t("browse.min1Title"), desc: t("browse.min1Desc"), to: "/discover?level=CENTRAL", color: "#168747", path: "M3 10L12 5L21 10H3ZM5 10V18M12 10V18M19 10V18M3 18H21" },
      { title: t("browse.min2Title"), desc: t("browse.min2Desc"), to: "/discover?level=CENTRAL", color: "#3976B8", path: "M12 3L4 7V12C4 16.5 7.4 20.6 12 22C16.6 20.6 20 16.5 20 12V7L12 3Z" },
      { title: t("browse.min3Title"), desc: t("browse.min3Desc"), to: "/discover?level=CENTRAL", color: "#F58220", path: "M4 6H20V16H4V6ZM8 20H16M12 16V20" },
    ],
  };

  const HOW_IT_WORKS_STEPS = [
    { id: "enter-details", stepLabel: t("hiw.s1Tag"), title: t("hiw.s1Title"), description: t("hiw.s1Desc"), actionLabel: t("hiw.s1Action"), to: "/profile", Icon: ClipboardIcon },
    { id: "search-discover", stepLabel: t("hiw.s2Tag"), title: t("hiw.s2Title"), description: t("hiw.s2Desc"), actionLabel: t("hiw.s2Action"), to: "/discover", Icon: SearchIcon },
    { id: "select-prepare", stepLabel: t("hiw.s3Tag"), title: t("hiw.s3Title"), description: t("hiw.s3Desc"), actionLabel: t("hiw.s3Action"), to: "/discover", Icon: DocumentCheckIcon },
  ];

  const TRUST_PRINCIPLES = [
    { num: "01", title: t("trust.p1Title"), description: t("trust.p1Desc") },
    { num: "02", title: t("trust.p2Title"), description: t("trust.p2Desc") },
    { num: "03", title: t("trust.p3Title"), description: t("trust.p3Desc") },
  ];

  const FAQ_ITEMS = [
    { q: t("faq.q1"), a: t("faq.a1") },
    { q: t("faq.q2"), a: t("faq.a2") },
    { q: t("faq.q3"), a: t("faq.a3") },
    { q: t("faq.q4"), a: t("faq.a4") },
    { q: t("faq.q5"), a: t("faq.a5") },
    { q: t("faq.q6"), a: t("faq.a6") },
    { q: t("faq.q7"), a: t("faq.a7") },
    { q: t("faq.q8"), a: t("faq.a8") },
  ];

  return (
    <>
      <section className="ys-hero">
        <div className="ys-hero-bg" aria-hidden="true">
          <div className="ys-ambient-orb ys-hero-orb-1" />
          <div className="ys-ambient-orb ys-hero-orb-2" />
          <div className="ys-dot-grid ys-hero-dots" />
        </div>

        <div className="container ys-hero-grid">
          <div className="ys-hero-copy-col">
            <span className="ys-hero-eyebrow">
              <span className="ys-hero-eyebrow-dot" aria-hidden="true" />
              <span>{t("hero.eyebrow")}</span>
            </span>
            <h1 className="ys-hero-heading">{t("hero.title")}</h1>
            <p className="ys-hero-copy">{t("hero.copy")}</p>
            <div className="hero-actions ys-hero-actions">
              <PrimaryButton to="/profile">
                <span>{t("hero.buildProfile")}</span>
                <span className="ys-cta-arrow" aria-hidden="true">→</span>
              </PrimaryButton>
              <SecondaryButton to="/discover">{t("hero.exploreSchemes")}</SecondaryButton>
            </div>
            <div className="ys-hero-features">
              <span className="ys-hero-feat">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <circle cx="11" cy="11" r="6.5" stroke="currentColor" strokeWidth="1.9" />
                  <path d="M16 16L20.5 20.5" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
                </svg>
                <span>{t("hero.feat1")}</span>
              </span>
              <span className="ys-hero-feat">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <rect x="5" y="4" width="14" height="16" rx="2.5" stroke="currentColor" strokeWidth="1.9" />
                  <path d="M9 4V3M15 4V3M8.5 12.5L11 15L15.5 10" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <span>{t("hero.feat2")}</span>
              </span>
              <span className="ys-hero-feat">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M7 3.5H14.5L18.5 7.5V19.5C18.5 20.3 17.8 21 17 21H7C6.2 21 5.5 20.3 5.5 19.5V5C5.5 4.2 6.2 3.5 7 3.5Z" stroke="currentColor" strokeWidth="1.9" strokeLinejoin="round" />
                  <path d="M9 14L11 16L15 11.5" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                <span>{t("hero.feat3")}</span>
              </span>
            </div>
          </div>

          <HeroDeviceShowcase />
        </div>
      </section>

      <section className="ys-browse-section" aria-labelledby="browse-heading">
        <div className="container">
          <div className="ys-browse-header">
            <div className="ys-browse-tabs" role="tablist" aria-label={t("browse.headingPrefix")}>
              {BROWSE_TABS.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  className={`ys-browse-tab ${activeTab === tab.id ? "active" : ""}`}
                  onClick={() => setActiveTab(tab.id)}
                >
                  {tab.label}
                </button>
              ))}
            </div>
            <h2 id="browse-heading" className="ys-section-heading">
              {t("browse.headingPrefix")}{" "}
              {activeTab === "categories"
                ? t("browse.headingCategories")
                : activeTab === "states"
                ? t("browse.headingStates")
                : t("browse.headingMinistries")}
            </h2>
          </div>

          <div className="ys-browse-grid" role="tabpanel">
            {BROWSE_DATA[activeTab].map((item) => (
              <Link key={item.title} to={item.to} className="ys-browse-card">
                <span className="ys-browse-icon">
                  <CategoryGlyph color={item.color} path={item.path} />
                </span>
                <span className="ys-browse-card-title">{item.title}</span>
                <span className="ys-browse-card-desc">{item.desc}</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="ys-hiw-section" aria-labelledby="how-it-works-heading">
        <div className="ys-hiw-bg" aria-hidden="true">
          <div className="ys-dot-grid ys-hiw-dots-tl" />
          <div className="ys-dot-grid ys-hiw-dots-br" />
        </div>

        <div className="container ys-hiw-container">
          <div className="ys-hiw-header">
            <span className="eyebrow">{t("hiw.eyebrow")}</span>
            <h2 id="how-it-works-heading" className="ys-hiw-heading">{t("hiw.heading")}</h2>
            <p className="ys-hiw-subcopy">{t("hiw.subcopy")}</p>
          </div>

          <div className="ys-hiw-grid">
            {HOW_IT_WORKS_STEPS.map((step, index) => {
              const Icon = step.Icon;
              return (
                <div key={step.id} className="ys-hiw-slot">
                  <Link to={step.to} className={`hiw-card hiw-card-${index + 1}`}>
                    <span className="hiw-card-surface">
                      <span className="hiw-card-top">
                        <span className="hiw-icon-wrap"><Icon /></span>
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

      <section className="ys-trust-section">
        <div className="container">
          <SectionHeader
            eyebrow={t("trust.eyebrow")}
            title={t("trust.heading")}
            description={t("trust.desc")}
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
              <h3>{t("trust.coverageTitle")}</h3>
              <p>{t("trust.coverageDesc")}</p>
            </div>
            <div>
              <h3>{t("trust.sourcesTitle")}</h3>
              <p>{t("trust.sourcesDesc")}</p>
            </div>
          </div>

          <Disclaimer>{t("trust.disclaimer")}</Disclaimer>
        </div>
      </section>

      <section className="ys-about-section" aria-labelledby="about-heading">
        <div className="container ys-about-grid">
          <div>
            <span className="eyebrow">{t("about.eyebrow")}</span>
            <h2 id="about-heading" className="ys-about-heading">{t("about.heading")}</h2>
            <p className="ys-about-copy">{t("about.copy")}</p>
            <PrimaryButton to="/discover">{t("about.cta")}</PrimaryButton>
          </div>

          <div className="ys-about-visual" aria-hidden="true">
            <div className="ys-journey-card">
              <div className="ys-journey-step">
                <span className="ys-journey-num">1</span>
                <div>
                  <strong>{t("about.j1Title")}</strong>
                  <span>{t("about.j1Desc")}</span>
                </div>
              </div>
              <div className="ys-journey-line" />
              <div className="ys-journey-step">
                <span className="ys-journey-num blue">2</span>
                <div>
                  <strong>{t("about.j2Title")}</strong>
                  <span>{t("about.j2Desc")}</span>
                </div>
              </div>
              <div className="ys-journey-line" />
              <div className="ys-journey-step">
                <span className="ys-journey-num orange">3</span>
                <div>
                  <strong>{t("about.j3Title")}</strong>
                  <span>{t("about.j3Desc")}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="ys-faq-section" aria-labelledby="faq-heading">
        <div className="container ys-faq-grid">
          <div className="ys-faq-left">
            <span className="eyebrow">{t("faq.eyebrow")}</span>
            <h2 id="faq-heading" className="ys-faq-heading">{t("faq.heading")}</h2>
            <div className="ys-faq-illustration" aria-hidden="true">
              <img
                src="/faq-illustration.png"
                alt="Frequently Asked Questions illustration"
                className="ys-faq-illustration-img"
              />
            </div>
          </div>

          <div className="ys-faq-list">
            {FAQ_ITEMS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <div key={item.q} className={`ys-faq-item ${isOpen ? "open" : ""}`}>
                  <button
                    type="button"
                    className="ys-faq-q"
                    aria-expanded={isOpen}
                    onClick={() => setOpenFaq(isOpen ? -1 : idx)}
                  >
                    <span>{item.q}</span>
                    <span className="ys-faq-chevron" aria-hidden="true">{isOpen ? "−" : "+"}</span>
                  </button>
                  {isOpen && (
                    <div className="ys-faq-a">
                      <p>{item.a}</p>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </section>
    </>
  );
}
