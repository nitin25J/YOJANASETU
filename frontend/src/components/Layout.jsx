import { useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { useAppPreferences } from "../context/AppPreferencesContext";
import { BackendStatusIndicator } from "./BackendStatusIndicator";

function BrandGlyph() {
  return (
    <img
      src="/yojanasetu-symbol.png"
      alt="YOJANASETU symbol"
      width="38"
      height="38"
      className="ys-brand-logo-img"
    />
  );
}

function DashboardIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="3" y="3" width="8" height="9" rx="1.8" stroke="currentColor" strokeWidth="1.8" />
      <rect x="13" y="3" width="8" height="5" rx="1.8" stroke="currentColor" strokeWidth="1.8" />
      <rect x="13" y="10" width="8" height="11" rx="1.8" stroke="currentColor" strokeWidth="1.8" />
      <rect x="3" y="14" width="8" height="7" rx="1.8" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

function UserIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="8" r="4" stroke="currentColor" strokeWidth="1.8" />
      <path d="M4.5 20C4.5 16.4 7.8 14 12 14C16.2 14 19.5 16.4 19.5 20" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function SearchIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="11" cy="11" r="6.5" stroke="currentColor" strokeWidth="1.8" />
      <path d="M16 16L20.5 20.5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
  );
}

function SunIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="4" stroke="currentColor" strokeWidth="1.9" />
      <path d="M12 2.5V5M12 19V21.5M4.5 12H2M22 12H19.5M5.3 5.3L7 7M17 17L18.7 18.7M18.7 5.3L17 7M7 17L5.3 18.7" stroke="currentColor" strokeWidth="1.9" strokeLinecap="round" />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11Z" stroke="currentColor" strokeWidth="1.9" strokeLinejoin="round" />
    </svg>
  );
}

export function Navigation({ open, onNavigate }) {
  const { t, language, setLanguage, theme, toggleTheme } = useAppPreferences();
  const location = useLocation();

  const navItems = [
    { to: "/", label: t("nav.overview"), end: true, Icon: DashboardIcon },
    { to: "/profile", label: t("nav.profile"), Icon: UserIcon },
    { to: "/discover", label: t("nav.discover"), Icon: SearchIcon },
  ];

  return (
    <nav className={`site-nav ys-nav-enhanced ${open ? "open" : ""}`} aria-label="Primary navigation">
      <div className="ys-nav-links-group">
        {navItems.map(({ to, label, end, Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) => `nav-link ys-nav-item ${isActive ? "active" : ""}`}
            onClick={onNavigate}
          >
            <Icon />
            <span>{label}</span>
          </NavLink>
        ))}
      </div>

      <div className="ys-header-actions">
        <Link
          to="/human-verification"
          state={{ from: location.pathname }}
          className="btn btn-primary ys-signin-btn"
          onClick={onNavigate}
        >
          {t("nav.signIn")}
        </Link>

        <div className="ys-lang-toggle" role="group" aria-label={t("lang.label")}>
          <button
            type="button"
            className={`ys-lang-btn ${language === "en" ? "active" : ""}`}
            aria-pressed={language === "en"}
            onClick={() => setLanguage("en")}
          >
            {t("lang.en")}
          </button>
          <span className="ys-lang-sep" aria-hidden="true">|</span>
          <button
            type="button"
            className={`ys-lang-btn ${language === "hi" ? "active" : ""}`}
            aria-pressed={language === "hi"}
            onClick={() => setLanguage("hi")}
          >
            {t("lang.hi")}
          </button>
          <span className="ys-lang-sep" aria-hidden="true">|</span>
          <button
            type="button"
            className={`ys-lang-btn ${language === "mr" ? "active" : ""}`}
            aria-pressed={language === "mr"}
            onClick={() => setLanguage("mr")}
          >
            {t("lang.mr")}
          </button>
        </div>

        <button
          type="button"
          className="ys-theme-btn"
          aria-label={theme === "dark" ? t("theme.toLight") : t("theme.toDark")}
          title={theme === "dark" ? t("theme.toLight") : t("theme.toDark")}
          onClick={toggleTheme}
        >
          {theme === "dark" ? <SunIcon /> : <MoonIcon />}
        </button>
      </div>
    </nav>
  );
}

export function ApplicationHeader() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { t } = useAppPreferences();

  return (
    <>
      <header className="app-header">
        <div className="container header-inner ys-header-inner">
          <Link to="/" className="brand-mark" onClick={() => setMenuOpen(false)}>
            <BrandGlyph />
            <span className="brand-text-wrap">
              <span className="brand-title">{t("brandTitle")}</span>
              <span className="brand-subtitle">{t("brandTagline")}</span>
            </span>
          </Link>

          <Navigation open={menuOpen} onNavigate={() => setMenuOpen(false)} />

          <button
            type="button"
            className="mobile-menu-btn"
            aria-label="Toggle navigation menu"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true">
              {menuOpen ? (
                <path d="M5 5L15 15M15 5L5 15" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              ) : (
                <path d="M3 5.5H17M3 10H17M3 14.5H17" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
              )}
            </svg>
          </button>
        </div>
      </header>
      <BackendStatusIndicator />
    </>
  );
}

export function ApplicationFooter() {
  const { t } = useAppPreferences();

  return (
    <footer className="app-footer">
      <div className="container">
        <div className="footer-grid">
          <div>
            <div className="brand-mark" style={{ marginBottom: 12 }}>
              <BrandGlyph />
              <span className="brand-text-wrap">
                <span className="brand-title" style={{ color: "#FFFFFF" }}>
                  {t("brandTitle")}
                </span>
                <span className="brand-subtitle" style={{ color: "#A9E5C1" }}>
                  {t("footerTagline")}
                </span>
              </span>
            </div>
            <p style={{ fontSize: "0.875rem", color: "#D1D5DB", maxWidth: "46ch", lineHeight: 1.65 }}>
              {t("footer.description")}
            </p>
            <p style={{ fontSize: "0.8rem", color: "#86EFAC", marginTop: 12, fontWeight: 600 }}>
              {t("footer.studentNotice")}
            </p>
          </div>

          <div>
            <p className="footer-title">{t("footer.journeyTitle")}</p>
            <ul className="footer-links">
              <li><Link to="/">{t("nav.overview")}</Link></li>
              <li><Link to="/profile">{t("nav.profile")}</Link></li>
              <li><Link to="/discover">{t("nav.discover")}</Link></li>
            </ul>
          </div>

          <div>
            <p className="footer-title">{t("footer.privacyTitle")}</p>
            <ul className="footer-links">
              <li>{t("footer.privacy1")}</li>
              <li>{t("footer.privacy2")}</li>
              <li>{t("footer.privacy3")}</li>
            </ul>
          </div>
        </div>

        <div className="footer-bottom">
          <span>{t("footer.bottomLeft")}</span>
          <span>{t("footer.bottomRight")}</span>
        </div>
      </div>
    </footer>
  );
}
