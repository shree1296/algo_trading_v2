import { Suspense, lazy, type ComponentType } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import { AppShell } from "./layouts/AppShell/AppShell";
import { NAVIGATION_MODULES } from "./layouts/AppShell/Navigation/modules";
import { DashboardProvider } from "./shared/providers/DashboardProvider";

// ── Lazy-loaded pages ────────────────────────────────────────

const TradingCockpit = lazy(() => import("./trading_cockpit/TradingCockpit"));
const Dashboard = lazy(() => import("./pages/Dashboard/DashboardPage"));
const MarketIntelligencePage = lazy(() => import("./market_intelligence/MarketIntelligencePage"));
const OpportunitiesPage = lazy(() => import("./opportunities/OpportunitiesPage"));
const OptionAnalyticsPage = lazy(() => import("./option_analytics/OptionAnalyticsPage"));
const PortfolioPage = lazy(() => import("./portfolio/PortfolioPage"));
const AILearningPage = lazy(() => import("./ai_learning/AILearningPage"));
const BacktestingPage = lazy(() => import("./backtesting/BacktestingPage"));
const MonitoringPage = lazy(() => import("./monitoring/MonitoringPage"));
const SettingsPage = lazy(() => import("./settings/SettingsPage"));

// ── Module-to-component mapping ──────────────────────────────

const MODULE_COMPONENTS: Record<string, ComponentType> = {
  dashboard: Dashboard,
  cockpit: TradingCockpit,
  market: MarketIntelligencePage,
  opportunities: OpportunitiesPage,
  options: OptionAnalyticsPage,
  portfolio: PortfolioPage,
  learning: AILearningPage,
  backtesting: BacktestingPage,
  monitoring: MonitoringPage,
  settings: SettingsPage,
};

// ── Legacy redirects ─────────────────────────────────────────

const LEGACY_REDIRECTS: Record<string, string> = {
  "/market-intelligence": "/market",
  "/option-analytics": "/options",
  "/ai-learning": "/learning",
  "/dashboard-v2": "/",
  "/market-monitor": "/",
  "/history": "/",
};

/**
 * App — root component.
 *
 * Architecture:
 *
*   <Router>
 *     <Suspense>
 *       <Routes>
 *         <Route element={<AppShell />}>   AppShell renders sidebar, header, footer, Outlet
 *           / ........... Dashboard (default landing)
 *           /trading-cockpit ... TradingCockpit
 *           /market ..... MarketIntelligencePage
 *           /options .... OptionAnalyticsPage
 *           ...
 *         </Route>
 *         Legacy redirects (old → new paths)
 *         Fallback: unknown → /
 *       </Routes>
 *     </Suspense>
 *   </Router>
 */
const LOADING_FALLBACK = (
  <div
    style={{
      height: "100vh",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      fontSize: 10,
      fontWeight: 700,
      textTransform: "uppercase",
      letterSpacing: "0.08em",
      color: "#64748B",
      fontFamily: "'JetBrains Mono', monospace",
      background: "#050A14",
    }}
  >
    Starting terminal services...
  </div>
);

function App() {
  return (
    <DashboardProvider>
      <Router>
        <Suspense fallback={LOADING_FALLBACK}>
          <Routes>
            {/* AppShell layout route — renders sidebar, header, footer, and <Outlet /> */}
            <Route element={<AppShell />}>
              {NAVIGATION_MODULES.map((mod) => {
                const Component = MODULE_COMPONENTS[mod.id];
                if (!Component || mod.disabled) return null;
                return <Route key={mod.id} path={mod.path} element={<Component />} />;
              })}
            </Route>

            {/* Legacy redirects */}
            {Object.entries(LEGACY_REDIRECTS).map(([oldPath, newPath]) => (
              <Route key={oldPath} path={oldPath} element={<Navigate to={newPath} replace />} />
            ))}

            {/* Fallback */}
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </Router>
    </DashboardProvider>
  );
}

export default App;
