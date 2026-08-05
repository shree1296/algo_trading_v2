import React, { lazy, Suspense } from "react";

import MarketKPIBar from "./components/KPIBar/MarketKPIBar";
import MarketBreadth from "./components/Breadth/MarketBreadth";
import RegimeSummary from "./components/Regime/RegimeSummary";

const SectorRotation = lazy(() => import("./components/SectorRotation/SectorRotation"));
const MoneyFlow = lazy(() => import("./components/MoneyFlow/MoneyFlow"));
const RelativeStrength = lazy(() => import("./components/RelativeStrength/RelativeStrength"));
const IndustryRanking = lazy(() => import("./components/IndustryRanking/IndustryRanking"));
const MarketHeatmap = lazy(() => import("./components/Heatmap/MarketHeatmap"));
const MarketLeaders = lazy(() => import("./components/MarketLeaders/MarketLeaders"));
const MarketCommentary = lazy(() => import("./components/Commentary/MarketCommentary"));

import styles from "./MarketIntelligencePage.module.css";

function LazyFallback() {
  return (
    <div
      style={{
        height: "100%", minHeight: 120,
        display: "flex", alignItems: "center", justifyContent: "center",
        background: "#11151C", border: "1px solid #262F3D", borderRadius: 16,
        color: "#64748B", fontSize: 10, fontWeight: 700,
        textTransform: "uppercase", letterSpacing: "0.08em",
      }}
    >
      Loading...
    </div>
  );
}

const MarketIntelligencePage: React.FC = () => {
  return (
    <div className={styles.viewport}>
      <div className={styles.scrollable}>
        <div className={styles.container}>

          <div className={styles.titleRow}>
            <h1 className={styles.title}>Market Intelligence</h1>
            <p className={styles.subtitle}>Institutional-grade market pulse & industry analyzer</p>
          </div>

          <section className={styles.kpiStrip}>
            <MarketKPIBar />
          </section>

          <div className={styles.twoColGrid}>
            <div className={styles.card}><MarketBreadth /></div>
            <div className={styles.card}><RegimeSummary /></div>
          </div>

          <div className={styles.twoColGrid}>
            <div className={styles.card}>
              <Suspense fallback={<LazyFallback />}><SectorRotation /></Suspense>
            </div>
            <div className={styles.card}>
              <Suspense fallback={<LazyFallback />}><MoneyFlow /></Suspense>
            </div>
          </div>

          <section className={styles.fullWidth}>
            <Suspense fallback={<LazyFallback />}><RelativeStrength /></Suspense>
          </section>

          <section className={styles.fullWidth}>
            <Suspense fallback={<LazyFallback />}><IndustryRanking /></Suspense>
          </section>

          <section className={styles.fullWidth}>
            <Suspense fallback={<LazyFallback />}><MarketHeatmap /></Suspense>
          </section>

          <div className={styles.twoColGrid}>
            <div className={styles.card}>
              <Suspense fallback={<LazyFallback />}><MarketLeaders /></Suspense>
            </div>
            <div className={styles.card}>
              <div style={{ height: "100%", minHeight: 300 }} />
            </div>
          </div>

          <section className={styles.fullWidth}>
            <Suspense fallback={<LazyFallback />}><MarketCommentary /></Suspense>
          </section>

        </div>
      </div>
    </div>
  );
};

export default MarketIntelligencePage;
