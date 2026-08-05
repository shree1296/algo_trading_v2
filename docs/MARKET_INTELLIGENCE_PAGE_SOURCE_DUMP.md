# Market Intelligence Page — Source Code Dump

---

## 1) MarketIntelligencePage.tsx (Page Shell)

```tsx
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
```

---

## 2) MarketIntelligencePage.module.css

```css
/* ===========================================================
   Market Intelligence Page — Phase C
   =========================================================== */

.viewport {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

.scrollable {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    overflow-x: hidden;
}

/* Custom scrollbar */
.scrollable::-webkit-scrollbar {
    width: 6px;
}
.scrollable::-webkit-scrollbar-track {
    background: #050A14;
}
.scrollable::-webkit-scrollbar-thumb {
    background: #1E293B;
    border-radius: 3px;
}
.scrollable::-webkit-scrollbar-thumb:hover {
    background: #334155;
}

.container {
    display: flex;
    flex-direction: column;
    gap: 12px;
    padding: 16px;
    max-width: 1600px;
    margin: 0 auto;
    width: 100%;
}

/* ── Title Row ──────────────────────────────────────────────── */

.titleRow {
    flex-shrink: 0;
    margin-bottom: 4px;
}

.title {
    font-size: 18px;
    font-weight: 900;
    color: #F8FAFC;
    letter-spacing: -0.02em;
    margin: 0;
}

.subtitle {
    font-size: 10px;
    color: #64748B;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin: 2px 0 0 0;
}

/* ── KPI Strip ──────────────────────────────────────────────── */

.kpiStrip {
    flex-shrink: 0;
}

/* ── Two Column Grid ────────────────────────────────────────── */

.twoColGrid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    min-height: 0;
}

@media (max-width: 1100px) {
    .twoColGrid {
        grid-template-columns: 1fr;
    }
}

/* ── Card wrapper ───────────────────────────────────────────── */

.card {
    min-height: 220px;
    max-height: 480px;
}

.card > * {
    height: 100%;
}

/* ── Full width section ─────────────────────────────────────── */

.fullWidth {
    width: 100%;
}

/* ── Responsive ─────────────────────────────────────────────── */

@media (min-width: 1600px) {
    .container {
        padding: 20px;
        gap: 14px;
    }
}

@media (max-width: 1366px) {
    .container {
        padding: 12px;
        gap: 10px;
    }
    .card {
        min-height: 200px;
    }
}
```

---

## 3) MarketKPIBar.tsx

```tsx
import React, { memo } from "react";
import { useMarketSummary } from "../../hooks/useMarketSummary";

/** KPI Strip — quick market pulse */

const Metric: React.FC<{ label: string; value: string; color?: string }> = memo(({ label, value, color = "#F8FAFC" }) => (
  <div style={{ minWidth: 0, border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 10px" }}>
    <div style={{ color: "#64748B", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 2 }}>{label}</div>
    <div style={{ color, fontSize: 13, fontWeight: 900, lineHeight: 1.2 }}>{value}</div>
  </div>
));
Metric.displayName = "MarketKPIMetric";

const MarketKPIBar: React.FC = memo(() => {
  const { summary, loading, error } = useMarketSummary();

  if (error) {
    return (
      <div style={{ display: "flex", gap: 8, padding: "6px 0", color: "#EF4444", fontSize: 10, fontWeight: 700 }}>
        Market data unavailable
      </div>
    );
  }

  const items = [
    { label: "NIFTY", value: summary?.nifty != null ? summary.nifty.toLocaleString() : loading ? "..." : "--" },
    { label: "BANKNIFTY", value: summary?.banknifty != null ? summary.banknifty.toLocaleString() : loading ? "..." : "--" },
    { label: "VIX", value: summary?.vix != null ? summary.vix.toFixed(2) : loading ? "..." : "--" },
    {
      label: "ADV/DEC",
      value: summary?.advanceDecline != null ? `${summary.advanceDecline.advancers}/${summary.advanceDecline.decliners}` : loading ? "..." : "--",
      color: summary?.advanceDecline && summary.advanceDecline.ratio >= 1 ? "#22C55E" : "#EF4444",
    },
    { label: "REGIME", value: summary?.marketRegime ?? loading ? "..." : "--", color: "#F59E0B" },
    {
      label: "MONEY FLOW",
      value: summary?.moneyFlow != null ? (summary.moneyFlow >= 0 ? `+${summary.moneyFlow}` : `${summary.moneyFlow}`) : loading ? "..." : "--",
      color: summary?.moneyFlow != null && summary.moneyFlow >= 0 ? "#22C55E" : "#EF4444",
    },
    {
      label: "STRENGTH",
      value: summary?.overallStrength != null ? `${summary.overallStrength.toFixed(0)}%` : loading ? "..." : "--",
      color: summary?.overallStrength != null && summary.overallStrength >= 50 ? "#22C55E" : "#EF4444",
    },
    { label: "SENTIMENT", value: summary?.marketSentiment ?? loading ? "..." : "--", color: "#3B82F6" },
  ];

  return (
    <div style={{ display: "flex", gap: 8, padding: "6px 0" }}>
      {items.map((item) => (
        <Metric key={item.label} label={item.label} value={item.value} color={item.color} />
      ))}
    </div>
  );
});
MarketKPIBar.displayName = "MarketKPIBar";

export default MarketKPIBar;
```

---

## 4) MarketBreadth.tsx

```tsx
import React, { memo } from "react";
import { useMarketBreadth } from "../../hooks/useMarketBreadth";

/** Market Breadth — participation metrics with progress bars */

const Bar: React.FC<{ label: string; value: number; max: number; color?: string }> = memo(({ label, value, max, color = "#22C55E" }) => {
  const pct = max > 0 ? Math.min((value / max) * 100, 100) : 0;
  return (
    <div style={{ marginBottom: 6 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 10, fontWeight: 700, color: "#94A3B8", marginBottom: 2 }}>
        <span>{label}</span>
        <span style={{ color: "#F8FAFC" }}>{value.toLocaleString()}</span>
      </div>
      <div style={{ height: 6, borderRadius: 3, background: "#1E293B", overflow: "hidden" }}>
        <div style={{ height: "100%", width: `${pct}%`, borderRadius: 3, background: color, transition: "width 0.3s" }} />
      </div>
    </div>
  );
});
Bar.displayName = "BreadthBar";

const Stat: React.FC<{ label: string; value: string; color?: string }> = memo(({ label, value, color = "#F8FAFC" }) => (
  <div style={{ textAlign: "center", padding: "4px 6px", border: "1px solid #1E293B", borderRadius: 6, background: "#050A14" }}>
    <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>{label}</div>
    <div style={{ fontSize: 14, fontWeight: 900, color }}>{value}</div>
  </div>
));
Stat.displayName = "BreadthStat";

const MarketBreadth: React.FC = memo(() => {
  const { breadth, loading, error } = useMarketBreadth();

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Breadth unavailable
      </div>
    );
  }

  if (loading || !breadth) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        Loading breadth...
      </div>
    );
  }

  const total = breadth.advancers + breadth.decliners || 1;

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        Market Breadth
      </header>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, marginBottom: 10, flexShrink: 0 }}>
        <Stat label="Advancers" value={breadth.advancers.toLocaleString()} color="#22C55E" />
        <Stat label="Decliners" value={breadth.decliners.toLocaleString()} color="#EF4444" />
        <Stat label="A/D Ratio" value={breadth.advanceDeclineRatio.toFixed(2)} color={breadth.advanceDeclineRatio >= 1 ? "#22C55E" : "#EF4444"} />
        <Stat label="New Highs" value={breadth.newHighs52w.toLocaleString()} color="#22C55E" />
        <Stat label="New Lows" value={breadth.newLows52w.toLocaleString()} color="#EF4444" />
        <Stat label="Breadth Score" value={`${breadth.breadthScore.toFixed(0)}%`} color={breadth.breadthScore >= 50 ? "#22C55E" : "#EF4444"} />
      </div>

      <div style={{ flex: 1, minHeight: 0, overflow: "hidden" }}>
        <Bar label="Above 20 EMA" value={breadth.above20Ema} max={total} />
        <Bar label="Above 50 EMA" value={breadth.above50Ema} max={total} />
        <Bar label="Above 200 EMA" value={breadth.above200Ema} max={total} color="#3B82F6" />
        <Bar label="Gap Up" value={breadth.gapUp} max={total} color="#22C55E" />
        <Bar label="Gap Down" value={breadth.gapDown} max={total} color="#EF4444" />
        <div style={{ fontSize: 10, color: "#94A3B8", marginTop: 4 }}>
          Avg Volume: {breadth.averageVolume.toLocaleString()}
        </div>
      </div>
    </section>
  );
});
MarketBreadth.displayName = "MarketBreadth";

export default MarketBreadth;
```

---

## 5) RegimeSummary.tsx

```tsx
import React, { memo } from "react";
import { useMarketRegime } from "../../hooks/useMarketRegime";

const regimeColors: Record<string, string> = {
  Trending: "#22C55E",
  Range: "#F59E0B",
  Volatile: "#EF4444",
  "Low Volatility": "#3B82F6",
  Breakout: "#22C55E",
  Distribution: "#EF4444",
  Accumulation: "#22C55E",
  Expansion: "#22C55E",
  Compression: "#F59E0B",
};

const RegimeSummary: React.FC = memo(() => {
  const { regime, loading, error } = useMarketRegime();

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Regime unavailable
      </div>
    );
  }

  if (loading || !regime) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        Loading regime...
      </div>
    );
  }

  const color = regimeColors[regime.regime] ?? "#94A3B8";

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        Regime Summary
      </header>

      <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 6 }}>
        <div style={{ fontSize: 24, fontWeight: 900, color, lineHeight: 1.1 }}>{regime.regime}</div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4 }}>
          <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 8px" }}>
            <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>Confidence</div>
            <div style={{ fontSize: 16, fontWeight: 900, color: "#F8FAFC" }}>{regime.confidence.toFixed(0)}%</div>
          </div>
          <div style={{ border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 8px" }}>
            <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>Duration</div>
            <div style={{ fontSize: 16, fontWeight: 900, color: "#F8FAFC" }}>{regime.duration}</div>
          </div>
        </div>

        <div style={{ flex: 1, minHeight: 0, border: "1px solid #1E293B", borderRadius: 8, background: "#050A14", padding: "6px 8px", overflow: "auto" }}>
          <div style={{ fontSize: 9, fontWeight: 700, color: "#64748B", textTransform: "uppercase", marginBottom: 4 }}>Supporting Evidence</div>
          {regime.supportingEvidence.length > 0 ? (
            regime.supportingEvidence.map((evidence, i) => (
              <div key={i} style={{ fontSize: 10, color: "#CBD5E1", marginBottom: 2, lineHeight: 1.3 }}>
                • {evidence}
              </div>
            ))
          ) : (
            <div style={{ fontSize: 10, color: "#64748B" }}>No evidence available</div>
          )}
        </div>
      </div>
    </section>
  );
});
RegimeSummary.displayName = "RegimeSummary";

export default RegimeSummary;
```

---

## 6) SectorRotation.tsx

```tsx
import React, { memo, useState, useMemo } from "react";
import { useSectorRotation } from "../../hooks/useSectorRotation";

const statusColor: Record<string, string> = {
  Strong: "#22C55E",
  Improving: "#3B82F6",
  Neutral: "#F59E0B",
  Weakening: "#EF4444",
};

const statusArrow: Record<string, string> = {
  Strong: "↑",
  Improving: "↗",
  Neutral: "→",
  Weakening: "↓",
};

const SectorRotation: React.FC = memo(() => {
  const { sectors, loading, error } = useSectorRotation();
  const [search, setSearch] = useState("");
  const [sortKey, setSortKey] = useState<keyof typeof sectors[0]>("rank");
  const [sortAsc, setSortAsc] = useState(true);

  const filtered = useMemo(() => {
    let items = sectors;
    if (search) {
      items = items.filter((s) => s.sector.toLowerCase().includes(search.toLowerCase()));
    }
    return [...items].sort((a, b) => {
      const aV = a[sortKey] ?? 0;
      const bV = b[sortKey] ?? 0;
      return sortAsc ? (aV > bV ? 1 : -1) : aV < bV ? 1 : -1;
    });
  }, [sectors, search, sortKey, sortAsc]);

  const handleSort = (key: typeof sortKey) => {
    if (key === sortKey) setSortAsc(!sortAsc);
    else { setSortKey(key); setSortAsc(true); }
  };

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Sector rotation unavailable
      </div>
    );
  }

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, flexShrink: 0 }}>
        <span style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Sector Rotation
        </span>
        <input
          type="text"
          placeholder="Search sectors..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{
            background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, color: "#F8FAFC",
            fontSize: 10, padding: "4px 8px", width: 120, outline: "none",
          }}
        />
      </header>

      <div style={{ flex: 1, minHeight: 0, overflow: "auto" }}>
        <div style={{ display: "grid", gridTemplateColumns: "24px 1fr 56px 56px 72px", gap: 4, padding: "4px 6px", borderBottom: "1px solid #1E293B", fontSize: 8, fontWeight: 700, color: "#64748B", textTransform: "uppercase" }}>
          <div style={{ cursor: "pointer" }} onClick={() => handleSort("rank")}>#</div>
          <div>Sector</div>
          <div style={{ cursor: "pointer", textAlign: "right" }} onClick={() => handleSort("todayReturn")}>Day %</div>
          <div style={{ cursor: "pointer", textAlign: "right" }} onClick={() => handleSort("momentum")}>Mom.</div>
          <div style={{ textAlign: "center" }}>Status</div>
        </div>

        {loading ? (
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>Loading...</div>
        ) : filtered.length === 0 ? (
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 700, textAlign: "center", padding: 20 }}>No sectors found</div>
        ) : (
          filtered.slice(0, 20).map((s) => (
            <div key={s.sector} style={{ display: "grid", gridTemplateColumns: "24px 1fr 56px 56px 72px", gap: 4, padding: "5px 6px", borderBottom: "1px solid #111827", fontSize: 10, fontWeight: 700, color: "#E2E8F0", alignItems: "center" }}>
              <div style={{ color: "#64748B" }}>{s.rank}</div>
              <div style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{s.sector}</div>
              <div style={{ textAlign: "right", color: s.todayReturn >= 0 ? "#22C55E" : "#EF4444" }}>{s.todayReturn >= 0 ? "+" : ""}{s.todayReturn.toFixed(1)}%</div>
              <div style={{ textAlign: "right", color: s.momentum >= 0 ? "#22C55E" : "#EF4444" }}>{s.momentum >= 0 ? "+" : ""}{s.momentum.toFixed(1)}%</div>
              <div style={{ textAlign: "center", color: statusColor[s.status] ?? "#94A3B8" }}>
                {statusArrow[s.status] ?? "—"} {s.status}
              </div>
            </div>
          ))
        )}
      </div>
    </section>
  );
});
SectorRotation.displayName = "SectorRotation";

export default SectorRotation;
```

---

## 7) MoneyFlow.tsx

```tsx
import React, { memo } from "react";
import { useMoneyFlow } from "../../hooks/useMoneyFlow";

const MoneyFlow: React.FC = memo(() => {
  const { moneyFlow, loading, error } = useMoneyFlow();

  if (error) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#EF4444", fontSize: 11, fontWeight: 700 }}>
        Money flow unavailable
      </div>
    );
  }

  if (loading || !moneyFlow) {
    return (
      <div style={{ height: "100%", display: "flex", alignItems: "center", justifyContent: "center", color: "#64748B", fontSize: 10, fontWeight: 700 }}>
        Loading money flow...
      </div>
    );
  }

  return (
    <section style={{ height: "100%", background: "#11151C", border: "1px solid #262F3D", borderRadius: 16, padding: 14, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <header style={{ fontSize: 10, fontWeight: 900, color: "#F8FAFC", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8, flexShrink: 0 }}>
        Money Flow
      </header>

      {/* Core metrics */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 4, marginBottom: 8, flexShrink: 0 }}>
        <Metric label="Institutional Flow" value={moneyFlow.institutionalFlow.toLocaleString()} color={moneyFlow.institutionalFlow >= 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="Retail Flow" value={moneyFlow.retailFlow.toLocaleString()} color={moneyFlow.retailFlow >= 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="FII" value={moneyFlow.fii.toLocaleString()} color={moneyFlow.fii >= 0 ? "#22C55E" : "#EF4444"} />
        <Metric label="DII" value={moneyFlow.dii.toLocaleString()} color={moneyFlow.dii >= 0 ? "#3B82F6" : "#EF4444"} />
        <Metric label="Net Buyers" value={moneyFlow.netBuyers.toLocaleString()} color="#22C55E
