import { lazy, Suspense } from "react";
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
  return (
    <div style={{ height: "100%", minHeight: 0, width: "100%", background: "#050A14", color: "#F8FAFC", display: "flex", flexDirection: "column", overflow: "hidden" }}>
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
