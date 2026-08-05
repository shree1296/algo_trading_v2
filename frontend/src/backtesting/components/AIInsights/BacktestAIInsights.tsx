import { memo } from "react";
import { useBacktestInsights } from "../../hooks/useBacktestInsights";

const _BacktestAIInsights = memo(function BacktestAIInsights() {
  const { data, loading } = useBacktestInsights();

  if (loading && !data.summary) {
    return (
      <Panel>
        <div style={{ color: "#64748B", fontSize: 11, textAlign: "center", padding: 20 }}>Loading AI insights...</div>
      </Panel>
    );
  }

  return (
    <Panel>
      {/* Strategy badge */}
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
        <div style={{ background: "#A855F720", border: "1px solid #A855F7", borderRadius: 999, padding: "3px 12px", color: "#A855F7", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
          {data.strategy || "Strategy"}
        </div>
      </div>

      {/* Summary */}
      {data.summary && (
        <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 8, padding: "8px 10px", marginBottom: 8, color: "#CBD5E1", fontSize: 10, fontWeight: 600, lineHeight: 1.5 }}>
          {data.summary}
        </div>
      )}

      {/* Performance */}
      {data.historicalPerformance && (
        <div style={{ marginBottom: 6 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>Historical Performance</div>
          <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 600 }}>{data.historicalPerformance}</div>
        </div>
      )}

      {/* Avg Hold + Best Session */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, marginBottom: 8 }}>
        {data.averageHolding && (
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Avg Hold</div>
            <div style={{ color: "#F59E0B", fontSize: 10, fontWeight: 900 }}>{data.averageHolding}</div>
          </div>
        )}
        {data.bestSession && (
          <div style={{ background: "#050A14", border: "1px solid #1E293B", borderRadius: 6, padding: "6px 8px" }}>
            <div style={{ color: "#64748B", fontSize: 7, fontWeight: 900, textTransform: "uppercase" }}>Best Session</div>
            <div style={{ color: "#22C55E", fontSize: 10, fontWeight: 900 }}>{data.bestSession}</div>
          </div>
        )}
      </div>

      {/* Deployment */}
      {data.recommendedDeployment && (
        <div style={{ marginBottom: 6 }}>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 2 }}>Recommended Deployment</div>
          <div style={{ color: "#60A5FA", fontSize: 10, fontWeight: 600 }}>{data.recommendedDeployment}</div>
        </div>
      )}

      {/* Conditions */}
      {data.conditions.length > 0 && (
        <div>
          <div style={{ color: "#64748B", fontSize: 8, fontWeight: 900, textTransform: "uppercase", marginBottom: 4 }}>Optimal Conditions</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
            {data.conditions.map((c) => (
              <span key={c} style={{ background: "#22C55E15", border: "1px solid #22C55E30", borderRadius: 4, padding: "2px 8px", color: "#22C55E", fontSize: 8, fontWeight: 700 }}>{c}</span>
            ))}
          </div>
        </div>
      )}
    </Panel>
  );
});

function Panel({ children }: { children: React.ReactNode }) {
  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "12px 14px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>
        AI Strategy Insights
      </div>
      {children}
    </div>
  );
}

export default _BacktestAIInsights;

