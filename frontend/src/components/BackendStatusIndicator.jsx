import { useCallback, useEffect, useRef, useState } from "react";
import { useAppPreferences } from "../context/AppPreferencesContext";
import { apiUrl } from "../lib/apiConfig";

const POLL_INTERVAL_MS = 45000;
const REQUEST_TIMEOUT_MS = 10000;

function formatTime(date) {
  if (!date) return "—";
  try {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch {
    return "—";
  }
}

export function BackendStatusIndicator() {
  const { t } = useAppPreferences();
  const [status, setStatus] = useState("starting"); // "starting" | "connected" | "offline"
  const [open, setOpen] = useState(false);
  const [lastCheck, setLastCheck] = useState(null);
  const [lastSuccess, setLastSuccess] = useState(null);
  const wrapRef = useRef(null);
  const abortRef = useRef(null);

  const checkHealth = useCallback(async () => {
    if (abortRef.current) abortRef.current.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    try {
      const res = await fetch(apiUrl("/health"), {
        method: "GET",
        signal: controller.signal,
        headers: { Accept: "application/json" },
      });
      const now = new Date();
      setLastCheck(now);

      if (res.ok) {
        const data = await res.json().catch(() => ({}));
        if (data && (data.status === "ok" || data.status === "healthy")) {
          setLastSuccess(now);
          setStatus("connected");
          return;
        }
      }
      setStatus(res.status === 503 ? "starting" : "offline");
    } catch {
      setLastCheck(new Date());
      setStatus("offline");
    } finally {
      clearTimeout(timeoutId);
    }
  }, []);

  useEffect(() => {
    checkHealth();
    const id = setInterval(checkHealth, POLL_INTERVAL_MS);
    return () => {
      clearInterval(id);
      if (abortRef.current) abortRef.current.abort();
    };
  }, [checkHealth]);

  useEffect(() => {
    function handleOutside(e) {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false);
    }
    if (open) document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, [open]);

  const label =
    status === "connected"
      ? t("backendStatus.live")
      : status === "starting"
      ? t("backendStatus.starting")
      : t("backendStatus.offline");

  const supportMsg =
    status === "connected"
      ? t("backendStatus.tooltipLive")
      : status === "starting"
      ? t("backendStatus.noticeStarting")
      : t("backendStatus.noticeOffline");

  const apiStateText =
    status === "connected"
      ? t("backendStatus.stateConnected")
      : status === "starting"
      ? t("backendStatus.stateStarting")
      : t("backendStatus.stateOffline");

  return (
    <div className={`ys-status-strip ys-strip-${status}`} ref={wrapRef} role="status">
      <div className="container ys-status-strip-inner">
        <button
          type="button"
          className="ys-strip-trigger"
          aria-expanded={open}
          aria-haspopup="dialog"
          onClick={() => setOpen((prev) => !prev)}
        >
          <span className={`ys-status-dot ys-dot-${status}`} aria-hidden="true" />
          <strong className="ys-strip-badge">{label}</strong>
          <span className="ys-strip-msg">{supportMsg}</span>
          {status !== "connected" && (
            <span className="ys-strip-msg">{t("backendStatus.retryHint")}</span>
          )}
        </button>

        {open && (
          <div className="ys-status-popover ys-strip-popover" role="dialog" aria-label={t("backendStatus.panelTitle")}>
            <div className="ys-status-popover-head">{t("backendStatus.panelTitle")}</div>
            <div className="ys-status-row">
              <span>{t("backendStatus.apiLabel")}</span>
              <strong className={`ys-status-text-${status}`}>{apiStateText}</strong>
            </div>
            <div className="ys-status-row">
              <span>{t("backendStatus.lastSuccess")}</span>
              <span>{formatTime(lastSuccess)}</span>
            </div>
            <div className="ys-status-row">
              <span>{t("backendStatus.lastCheck")}</span>
              <span>{formatTime(lastCheck)}</span>
            </div>
            <div className="ys-status-row">
              <span>{t("backendStatus.connectionLabel")}</span>
              <span>{status === "connected" ? t("backendStatus.healthy") : t("backendStatus.unavailable")}</span>
            </div>
            <button type="button" className="btn btn-secondary ys-status-retry" onClick={checkHealth}>
              {t("backendStatus.retry")}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
