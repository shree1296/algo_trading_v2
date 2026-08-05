import { OptionAnalyticsProvider } from "./providers/OptionAnalyticsProvider";
import InstrumentSelector from "./components/InstrumentSelector/InstrumentSelector";
import ExpirySelector from "./components/ExpirySelector/ExpirySelector";
import ChainKPIBar from "./components/KPIBar/ChainKPIBar";
import OptionChainPanel from "./components/OptionChain/OptionChainPanel";
import GreeksPanel from "./components/Greeks/GreeksPanel";
import IVSmilePanel from "./components/IVSmile/IVSmilePanel";
import PCRMaxPainPanel from "./components/PCRMaxPain/PCRMaxPainPanel";
import OIAnalyticsPanel from "./components/OIAnalytics/OIAnalyticsPanel";
import IntradayAnalyticsPanel from "./components/IntradayAnalytics/IntradayAnalyticsPanel";
import AIInsightsPanel from "./components/AIInsights/AIInsightsPanel";

function OptionAnalyticsInner() {
  return (
    <div
      style={{
        height: "100%",
        width: "100%",
        background: "#050A14",
        color: "#F8FAFC",
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      {/* Top bar: instrument + expiry selectors */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 20,
          padding: "8px 16px",
          borderBottom: "1px solid #262F3D",
          background: "#0B1220",
          flexShrink: 0,
        }}
      >
        <div
          style={{
            fontSize: 14,
            fontWeight: 900,
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            color: "#3B82F6",
          }}
        >
          Option Analytics
        </div>
        <InstrumentSelector />
        <ExpirySelector />
      </div>

      {/* Content */}
      <div style={{ flex: 1, overflow: "auto", padding: "0 14px 14px" }}>
        <ChainKPIBar />

        <div style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr", gap: 8, marginBottom: 8 }}>
          <OptionChainPanel />
          <GreeksPanel />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <IVSmilePanel />
          <PCRMaxPainPanel />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <OIAnalyticsPanel />
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px", flex: 1 }}>
              <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>
                OI Change Distribution
              </div>
              <div style={{ color: "#64748B", fontSize: 10, fontWeight: 600, textAlign: "center", padding: 20 }}>
                Backend data will render OI Change by strike here.
              </div>
            </div>
          </div>
        </div>

        <div style={{ marginBottom: 8 }}>
          <IntradayAnalyticsPanel />
        </div>

        <AIInsightsPanel />
      </div>
    </div>
  );
}

export default function OptionAnalyticsPage() {
  return (
    <OptionAnalyticsProvider>
      <OptionAnalyticsInner />
    </OptionAnalyticsProvider>
  );
}
