import { useState } from "react";
import { Link, NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/", label: "Overview", end: true },
  { to: "/profile", label: "Citizen Profile" },
  { to: "/discover", label: "Discover Schemes" },
];

function BrandGlyph() {
  return (
    <svg width="32" height="32" viewBox="0 0 32 32" fill="none" aria-hidden="true">
      <rect width="32" height="32" rx="6" fill="#142B3B" />
      <path d="M7 22C9.5 16.5 12.7 13.5 16 13.5C19.3 13.5 22.5 16.5 25 22" stroke="#FFFFFF" strokeWidth="1.9" strokeLinecap="round" />
      <path d="M10.5 22C12 18.7 14 17 16 17C18 17 20 18.7 21.5 22" stroke="#5FC2BC" strokeWidth="1.9" strokeLinecap="round" />
      <circle cx="16" cy="9.5" r="2.2" fill="#5FC2BC" />
    </svg>
  );
}

export function Navigation({ open, onNavigate }) {
  return (
    <nav className={`site-nav ${open ? "open" : ""}`} aria-label="Primary navigation">
      {NAV_ITEMS.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          end={item.end}
          className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
          onClick={onNavigate}
        >
          {item.label}
        </NavLink>
      ))}
    </nav>
  );
}

export function ApplicationHeader() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="app-header">
      <div className="container header-inner">
        <Link to="/" className="brand-mark" onClick={() => setMenuOpen(false)}>
          <BrandGlyph />
          <span className="brand-text-wrap">
            <span className="brand-title">YOJANASETU</span>
            <span className="brand-subtitle">Scheme Discovery &amp; Readiness</span>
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
  );
}

export function ApplicationFooter() {
  return (
    <footer className="app-footer">
      <div className="container">
        <div className="footer-grid">
          <div>
            <div className="brand-mark" style={{ marginBottom: 12 }}>
              <BrandGlyph />
              <span className="brand-text-wrap">
                <span className="brand-title" style={{ color: "#FFFFFF" }}>
                  YOJANASETU
                </span>
                <span className="brand-subtitle" style={{ color: "#A8BCC6" }}>
                  Public Scheme Guidance
                </span>
              </span>
            </div>
            <p style={{ fontSize: "0.875rem", color: "#B8C8D1", maxWidth: "46ch", lineHeight: 1.6 }}>
              Plain-language public scheme discovery built around official sources and clear,
              honest information about what is verified and what is still missing.
            </p>
          </div>

          <div>
            <p className="footer-title">Citizen Journey</p>
            <ul className="footer-links">
              <li><Link to="/">Overview</Link></li>
              <li><Link to="/profile">Build Citizen Profile</Link></li>
              <li><Link to="/discover">Discover Schemes</Link></li>
            </ul>
          </div>

          <div>
            <p className="footer-title">Data &amp; Privacy Principles</p>
            <ul className="footer-links">
              <li>Answers stay in this browser tab only</li>
              <li>No Aadhaar, bank, or document uploads</li>
              <li>Central &amp; State government schemes</li>
            </ul>
          </div>
        </div>

        <div className="footer-bottom">
          <span>
            Guidance interface for citizens. Always confirm final requirements on official government portals.
          </span>
          <span>Source-backed guidance · AI never decides eligibility</span>
        </div>
      </div>
    </footer>
  );
}
