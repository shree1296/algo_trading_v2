import { Suspense, lazy, type ComponentType } from "react";
import { BrowserRouter as Router, Routes, Route, Navigate } from "react-router-dom";
import { AppShell } from "./layouts/AppShell/AppShell";
import { NAVIGATION_MODULES } from "./layouts/AppShell/Navigation/modules";
import { DashboardProvider } from "./shared/providers/DashboardProvider";

// ── Lazy-loaded pages ────────────────────────────────────────

const Dashboard = lazy(() => import("./pages/Dashboard/DashboardPage"));
const MarketIntelligencePage = lazy(() => import("./market_intelligence/MarketIntelligencePage"));
const PortfolioPage = lazy(() => import("./portfolio/PortfolioPage"));
const AILearningPage = lazy(() => import("./ai_learning/AILearningPage"));
const BacktestingPage = lazy(() => import("./backtesting/BacktestingPage"));

// ── Module-to-component mapping ──────────────────────────────

const MODULE_COMPONENTS: Record<string, ComponentType> = {
  dashboard: Dashboard,
  market: MarketIntelligencePage,
  portfolio: PortfolioPage,
  learning: AILearningPage,
  backtesting: BacktestingPage,
};

/**
 * App — root component.
 *
 * Architecture:
 *
 *   <Router>
 *     <Suspense>
 *       <Routes>
 *         <Route element={<AppShell />}>
 *           / ............ Dashboard (default landing)
 *           /portfolio .... Portfolio
 *           /market ....... Market Intelligence
 *         </Route>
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
            <Route element={<AppShell />}>
              {NAVIGATION_MODULES.map((mod) => {
                const Component = MODULE_COMPONENTS[mod.id];
                if (!Component || mod.disabled) return null;
                return <Route key={mod.id} path={mod.path} element={<Component />} />;
              })}
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      </Router>
    </DashboardProvider>
  );
}

export default App;
