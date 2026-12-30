import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAppPreferences } from "../context/AppPreferencesContext";

function VerificationBrandLogo() {
  return (
    <img
      src="/yojanasetu-symbol.png"
      alt="YOJANASETU symbol"
      width="44"
      height="44"
      className="ys-brand-logo-img"
    />
  );
}

export function HumanVerificationPage() {
  const [checked, setChecked] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();
  const { t } = useAppPreferences();

  const returnTo =
    location.state && typeof location.state.from === "string" && location.state.from !== "/human-verification"
      ? location.state.from
      : "/";

  function handleContinue() {
    if (!checked) return;
    navigate(returnTo, { replace: true });
  }

  return (
    <section className="ys-verify-section" aria-labelledby="hv-title">
      <div className="container-narrow">
        <div className="ys-verify-card">
          <div className="ys-verify-logo">
            <VerificationBrandLogo />
            <div>
              <div className="ys-verify-brand">{t("brandTitle")}</div>
              <div className="ys-verify-brand-sub">{t("brandTagline")}</div>
            </div>
          </div>

          <h1 id="hv-title" className="ys-verify-heading">
            {t("verification.title")}
          </h1>
          <p className="ys-verify-copy">{t("verification.subtitle")}</p>

          <label className={`ys-verify-box ${checked ? "checked" : ""}`}>
            <input
              type="checkbox"
              checked={checked}
              onChange={(e) => setChecked(e.target.checked)}
            />
            <span className="ys-verify-check-label">{t("verification.checkbox")}</span>
          </label>

          {checked && (
            <div className="ys-verify-success" role="status">
              <span aria-hidden="true">✓</span>
              <span>{t("verification.success")}</span>
            </div>
          )}

          <div className="ys-verify-actions">
            <button
              type="button"
              className="btn btn-primary ys-verify-btn"
              disabled={!checked}
              onClick={handleContinue}
            >
              {t("verification.continue")}
            </button>
          </div>

          <p className="ys-verify-disclaimer">{t("verification.disclaimer")}</p>
        </div>
      </div>
    </section>
  );
}
