import { useAppPreferences } from "../context/AppPreferencesContext";

/**
 * HeroDeviceShowcase
 * ------------------
 * Pure HTML/CSS/SVG animated Laptop + Mobile dashboard mockup.
 * Device frames remain stationary; inner screen viewports auto-scroll
 * independently and switch languages instantaneously via useAppPreferences().
 */
export function HeroDeviceShowcase() {
  const { t } = useAppPreferences();

  return (
    <div className="ys-device-stage" aria-hidden="true">
      <div className="ys-stage-glow" />
      <div className="ys-stage-ring ys-stage-ring-orange" />
      <div className="ys-stage-ring ys-stage-ring-blue" />

      {/* LAPTOP MOCKUP */}
      <div className="ys-laptop-wrap">
        <div className="ys-laptop-lid">
          <div className="ys-laptop-cam" />
          <div className="ys-laptop-screen">
            <div className="ys-mini-nav">
              <div className="ys-mini-brand">
                <span className="ys-mini-logo-box" />
                <span>{t("brandTitle")}</span>
              </div>
              <div className="ys-mini-nav-links">
                <span className="active">{t("showcase.navOverview")}</span>
                <span>{t("showcase.navProfile")}</span>
                <span>{t("showcase.navSchemes")}</span>
              </div>
            </div>

            <div className="ys-laptop-viewport">
              <div className="ys-laptop-scroll-track">
                <div className="ys-mini-dash">
                  <div className="ys-mini-dash-head">
                    <div className="ys-mini-dash-title">{t("showcase.laptopTitle")}</div>
                    <div className="ys-mini-dash-search ys-search-pulse">
                      <svg width="11" height="11" viewBox="0 0 20 20" fill="none">
                        <circle cx="9" cy="9" r="6" stroke="#168747" strokeWidth="2" />
                        <path d="M13.5 13.5L17.5 17.5" stroke="#168747" strokeWidth="2" strokeLinecap="round" />
                      </svg>
                      <span>{t("showcase.searchPlaceholder")}</span>
                    </div>
                    <div className="ys-mini-filter-row">
                      <span className="ys-mini-pill active">{t("showcase.filterAll")}</span>
                      <span className="ys-mini-pill">{t("showcase.filterCentral")}</span>
                      <span className="ys-mini-pill">{t("showcase.filterState")}</span>
                      <span className="ys-mini-pill orange">{t("showcase.filterAgriculture")}</span>
                    </div>
                  </div>

                  <div className="ys-mini-grid">
                    <div className="ys-mini-cards">
                      <div className="ys-mini-scheme-card ys-card-highlight-1">
                        <div className="ys-mini-scheme-tag">{t("showcase.filterCentral")}</div>
                        <div className="ys-mini-scheme-name">Kisan Credit Card</div>
                        <div className="ys-mini-scheme-sub">{t("showcase.card1Sub")}</div>
                      </div>
                      <div className="ys-mini-scheme-card ys-card-highlight-2">
                        <div className="ys-mini-scheme-tag blue">{t("showcase.filterCentral")}</div>
                        <div className="ys-mini-scheme-name">PM-Kisan Maandhan Yojana</div>
                        <div className="ys-mini-scheme-sub">{t("showcase.card2Sub")}</div>
                      </div>
                      <div className="ys-mini-scheme-card">
                        <div className="ys-mini-scheme-tag orange">{t("showcase.filterCentral")}</div>
                        <div className="ys-mini-scheme-name">National Agriculture Insurance Scheme</div>
                        <div className="ys-mini-scheme-sub">{t("showcase.card3Sub")}</div>
                      </div>
                    </div>

                    <div className="ys-mini-side">
                      <div className="ys-mini-side-title">{t("showcase.eligTitle")}</div>
                      <div className="ys-mini-check-row done"><span>✓</span> {t("showcase.check1")}</div>
                      <div className="ys-mini-check-row done"><span>✓</span> {t("showcase.check2")}</div>
                      <div className="ys-mini-check-row"><span>○</span> {t("showcase.check3")}</div>
                      <div className="ys-mini-progress-wrap">
                        <div className="ys-mini-progress-label">
                          <span>{t("showcase.docPrep")}</span>
                          <span>{t("showcase.inProgress")}</span>
                        </div>
                        <div className="ys-mini-progress-track">
                          <div className="ys-mini-progress-fill ys-bar-breathe" />
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="ys-mini-lower-section">
                    <div className="ys-mini-side-title">{t("showcase.additionalInfo")}</div>
                    <div className="ys-mini-info-grid">
                      <div className="ys-mini-info-box">
                        <span className="ys-mini-info-label">{t("showcase.docsLabel")}</span>
                        <strong>{t("showcase.docsTitle")}</strong>
                        <span>{t("showcase.docsDesc")}</span>
                      </div>
                      <div className="ys-mini-info-box">
                        <span className="ys-mini-info-label">{t("showcase.appModeLabel")}</span>
                        <strong>{t("showcase.appModeTitle")}</strong>
                        <span>{t("showcase.appModeDesc")}</span>
                      </div>
                    </div>
                    <div className="ys-mini-readiness-bar">
                      <div>
                        <span className="ys-mini-info-label">{t("showcase.appReadiness")}</span>
                        <div className="ys-mini-scheme-sub">{t("showcase.appReadinessSub")}</div>
                      </div>
                      <span className="ys-mini-pill active">{t("showcase.reviewGuide")}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div className="ys-laptop-base">
          <div className="ys-laptop-notch" />
        </div>
      </div>

      {/* SMARTPHONE MOCKUP */}
      <div className="ys-phone-wrap">
        <div className="ys-phone-frame">
          <div className="ys-phone-speaker" />
          <div className="ys-phone-screen">
            <div className="ys-phone-header">
              <span className="ys-phone-title">{t("showcase.phoneTitle")}</span>
              <span className="ys-phone-dot" />
            </div>

            <div className="ys-phone-viewport">
              <div className="ys-phone-scroll-track">
                <div className="ys-phone-card">
                  <div className="ys-phone-card-label">{t("showcase.profileCompletion")}</div>
                  <div className="ys-phone-bar">
                    <div className="ys-phone-bar-fill ys-bar-breathe-phone" />
                  </div>
                  <div className="ys-phone-card-sub">{t("showcase.profileOrganisedSub")}</div>
                </div>

                <div className="ys-phone-section-label">{t("showcase.recommended")}</div>
                <div className="ys-phone-scheme">
                  <span className="ys-phone-scheme-dot green" />
                  <span>Kisan Credit Card</span>
                </div>
                <div className="ys-phone-scheme">
                  <span className="ys-phone-scheme-dot blue" />
                  <span>PM-Kisan Maandhan Yojana</span>
                </div>

                <div className="ys-phone-section-label">{t("showcase.eligTitle")}</div>
                <div className="ys-phone-checklist">
                  <div><span className="ok">✓</span> {t("showcase.check1")}</div>
                  <div><span className="ok">✓</span> {t("showcase.stateFilterReady")}</div>
                  <div><span className="wait">○</span> {t("showcase.incomeReview")}</div>
                </div>

                <div className="ys-phone-section-label">{t("showcase.docReadiness")}</div>
                <div className="ys-phone-card ys-phone-card-soft">
                  <div className="ys-phone-card-label">{t("showcase.appPreparation")}</div>
                  <div className="ys-phone-checklist">
                    <div><span className="ok">✓</span> {t("showcase.docList")}</div>
                    <div><span className="ok">✓</span> {t("showcase.officialLink")}</div>
                    <div><span className="wait">○</span> {t("showcase.selfCheckPending")}</div>
                  </div>
                </div>
              </div>
            </div>

            <div className="ys-phone-nav">
              <span className="active">⌂</span>
              <span>◎</span>
              <span>▤</span>
              <span>✓</span>
            </div>
          </div>
        </div>
      </div>

      {/* Floating Badges */}
      <div className="ys-hero-badge ys-badge-1">
        <span className="ys-badge-dot green" />
        <span>{t("showcase.badge1")}</span>
      </div>
      <div className="ys-hero-badge ys-badge-2">
        <span className="ys-badge-dot orange" />
        <span>{t("showcase.badge2")}</span>
      </div>
      <div className="ys-hero-badge ys-badge-3">
        <span className="ys-badge-dot blue" />
        <span>{t("showcase.badge3")}</span>
      </div>
      <div className="ys-hero-badge ys-badge-4">
        <span className="ys-badge-dot green" />
        <span>{t("showcase.badge4")}</span>
      </div>
    </div>
  );
}
