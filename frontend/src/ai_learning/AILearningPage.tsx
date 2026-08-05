import { lazy, Suspense } from "react";
import { useNavigate } from "react-router-dom";
import LearningKPIBar from "./components/KPIBar/LearningKPIBar";

const PatternDiscoveryPanel = lazy(() => import("./components/PatternDiscovery/PatternDiscoveryPanel"));
const LearningQueuePanel = lazy(() => import("./components/LearningQueue/LearningQueuePanel"));
const PromotionQueuePanel = lazy(() => import("./components/PromotionQueue/PromotionQueuePanel"));
const ModelAccuracyPanel = lazy(() => import("./components/ModelAccuracy/ModelAccuracyPanel"));
const ConfidenceCalibrationPanel = lazy(() => import("./components/ConfidenceCalibration/ConfidenceCalibrationPanel"));
const FeatureImportancePanel = lazy(() => import("./components/FeatureImportance/FeatureImportancePanel"));
const PatternLibraryPanel = lazy(() => import("./components/PatternLibrary/PatternLibraryPanel"));
const LearningInsightsPanel = lazy(() => import("./components/LearningInsights/LearningInsightsPanel"));

function Fallback() {
  return <div style={{ color: "#64748B", fontSize: 10, textAlign: "center", padding: 20 }}>Loading widget...</div>;
}

export default function AILearningPage() {
  const navigate = useNavigate();

  return (
    <div style={{ height: "100%", minHeight: 0, width: "100%", background: "#050A14", color: "#F8FAFC", display: "flex", flexDirection: "column", overflow: "hidden" }}>
      {/* Header */}
      <header style={{ height: 48, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 16px", borderBottom: "1px solid #262F3D", background: "#0B1220" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <div style={{ fontSize: 14, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", color: "#A855F7" }}>
            AI Learning Center
          </div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => navigate("/option-analytics")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>
            Option Analytics
          </button>
          <button onClick={() => navigate("/opportunities")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>
            Opportunities
          </button>
          <button onClick={() => navigate("/")} style={{ background: "transparent", border: "1px solid #262F3D", color: "#94A3B8", borderRadius: 6, padding: "6px 12px", cursor: "pointer", fontSize: 10, fontWeight: 700 }}>
            Trading Cockpit
          </button>
        </div>
      </header>

      {/* Content */}
      <div style={{ flex: 1, minHeight: 0, overflowY: "auto", overflowX: "hidden", padding: "0 14px 14px" }}>
        {/* KPI Strip — high priority */}
        <LearningKPIBar />

        {/* Row 1: Pattern Discovery + Learning Queue */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <Suspense fallback={<Fallback />}><PatternDiscoveryPanel /></Suspense>
          <Suspense fallback={<Fallback />}><LearningQueuePanel /></Suspense>
        </div>

        {/* Row 2: Promotion Queue + Model Accuracy */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <Suspense fallback={<Fallback />}><PromotionQueuePanel /></Suspense>
          <Suspense fallback={<Fallback />}><ModelAccuracyPanel /></Suspense>
        </div>

        {/* Confidence Calibration — full width */}
        <div style={{ marginBottom: 8 }}>
          <Suspense fallback={<Fallback />}><ConfidenceCalibrationPanel /></Suspense>
        </div>

        {/* Feature Importance — full width */}
        <div style={{ marginBottom: 8 }}>
          <Suspense fallback={<Fallback />}><FeatureImportancePanel /></Suspense>
        </div>

        {/* Pattern Library — full width */}
        <div style={{ marginBottom: 8 }}>
          <Suspense fallback={<Fallback />}><PatternLibraryPanel /></Suspense>
        </div>

        {/* AI Learning Insights — lowest priority */}
        <Suspense fallback={<Fallback />}><LearningInsightsPanel /></Suspense>
      </div>
    </div>
  );
}
