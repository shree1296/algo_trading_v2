import { memo, useState } from "react";
import { useIntradayAnalytics } from "../../hooks/useIntradayAnalytics";

const TABS = [
  { key: "oi", label: "OI Timeline", field: "oiTimeline" as const },
  { key: "pcr", label: "PCR Timeline", field: "pcrTimeline" as const },
  { key: "mp", label: "Max Pain Timeline", field: "maxPainTimeline" as const },
  { key: "iv", label: "IV Timeline", field: "ivTimeline" as const },
  { key: "vol", label: "Volume Timeline", field: "volumeTimeline" as const },
];

const RESOLUTIONS = ["1 min", "5 min", "15 min", "30 min", "Day"];

const _IntradayAnalyticsPanel = memo(function IntradayAnalyticsPanel() {
  const { data, loading } = useIntradayAnalytics();
  const [activeTab, setActiveTab] = useState("oi");
  const [resolution, setResolution] = useState("5 min");

  const activeField = TABS.find((t) => t.key === activeTab)?.field ?? "oiTimeline";
  const timeline = data[activeField] ?? [];

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          Intraday Analytics
        </div>
        {/* Resolution */}
        <div style={{ display: "flex", gap: 4 }}>
          {RESOLUTIONS.map((r) => (
            <button
              key={r}
              onClick={() => setResolution(r)}
              style={{
                background: resolution === r ? "#1E293B" : "transparent",
                border: resolution === r ? "1px solid #3B82F6" : "1px solid #262F3D",
                color: resolution === r ? "#60A5FA" : "#64748B",
                borderRadius: 4,
                padding: "2px 6px",
                fontSize: 8,
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: "flex", gap: 4, marginBottom: 8 }}>
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            style={{
              background: activeTab === tab.key ? "#1E293B" : "transparent",
              border: activeTab === tab.key ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: activeTab === tab.key ? "#60A5FA" : "#94A3B8",
              borderRadius: 6,
              padding: "4px 10px",
              cursor: "pointer",
              fontSize: 9,
              fontWeight: 700,
              textTransform: "uppercase",
              letterSpacing: "0.04em",
            }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Timeline table */}
      {loading && timeline.length === 0 ? (
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading...</div>
      ) : timeline.length === 0 ? (
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>No data yet</div>
      ) : (
        <div style={{ maxHeight: 200, overflowY: "auto" }}>
          {timeline.slice(-30).map((pt: { time: string; value: number }, i: number) => (
            <div key={i} style={{ display: "flex", justifyContent: "space-between", padding: "2px 0", borderBottom: "1px solid #1E293B", fontSize: 10, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace", color: "#E2E8F0" }}>
              <span style={{ color: "#64748B" }}>{pt.time}</span>
              <span>{typeof pt.value === "number" ? pt.value.toFixed(2) : pt.value}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
});

export default _IntradayAnalyticsPanel;
