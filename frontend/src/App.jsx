import { useEffect, useRef } from "react";
import { BrowserRouter, Route, Routes, useLocation, useNavigationType } from "react-router-dom";
import { ApplicationFooter, ApplicationHeader } from "./components/Layout";
import { EmptyState } from "./components/States";
import { DiscoveryPage } from "./pages/DiscoveryPage";
import { DocumentTrackerPage } from "./pages/DocumentTrackerPage";
import { LandingPage } from "./pages/LandingPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ReadinessPage } from "./pages/ReadinessPage";
import { SchemeDetailPage } from "./pages/SchemeDetailPage";

export function AppRoutes() {
  const location = useLocation();
  const navigationType = useNavigationType();
  const mainRef = useRef(null);
  const prevPathRef = useRef(location.pathname);

  useEffect(() => {
    if (prevPathRef.current === location.pathname) {
      return;
    }
    prevPathRef.current = location.pathname;

    // Preserve native scroll restoration on browser Back/Forward (POP)
    if (navigationType !== "POP" && typeof window.scrollTo === "function") {
      window.scrollTo({ top: 0, behavior: "auto" });
    }
    if (mainRef.current) {
      mainRef.current.focus({ preventScroll: true });
    }
  }, [location.pathname, navigationType]);

  return (
    <div className="app-shell">
      <ApplicationHeader />
      <main id="main-content" ref={mainRef} tabIndex={-1} className="main-content">
        <div key={location.pathname} className="route-transition" data-route-path={location.pathname}>
          <Routes location={location}>
            <Route path="/" element={<LandingPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/discover" element={<DiscoveryPage />} />
            <Route path="/schemes/:schemeId" element={<SchemeDetailPage />} />
            <Route path="/schemes/:schemeId/documents" element={<DocumentTrackerPage />} />
            <Route path="/schemes/:schemeId/readiness" element={<ReadinessPage />} />
            <Route
              path="*"
              element={
                <div className="container-narrow" style={{ paddingTop: 64 }}>
                  <EmptyState
                    title="Page not found"
                    description="The requested page does not exist. Return to the YOJANASETU overview or discover schemes."
                    actionLabel="Go to overview"
                    actionTo="/"
                  />
                </div>
              }
            />
          </Routes>
        </div>
      </main>
      <ApplicationFooter />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
