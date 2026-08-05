import { memo } from "react";
import { useBacktestStrategies } from "../../hooks/useBacktestStrategies";

const _StrategySelector = memo(function StrategySelector({ selected, onSelect }: { selected: string; onSelect: (id: string) => void }) {
  const { data, loading } = useBacktestStrategies();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div style={{ color: "#64748B", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>Strategy</div>
      {loading && data.strategies.length === 0 ? (
        <div style={{ color: "#64748B", fontSize: 10 }}>Loading strategies...</div>
      ) : (
        <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
          {data.strategies.map((s) => (
            <button
              key={s.id}
              onClick={() => onSelect(s.id)}
              style={{
                background: selected === s.id ? "#1E293B" : "transparent",
                border: selected === s.id ? "1px solid #3B82F6" : "1px solid #262F3D",
                color: selected === s.id ? "#60A5FA" : "#94A3B8",
                borderRadius: 6, padding: "5px 12px", cursor: "pointer",
                fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.04em",
                transition: "all 0.15s",
              }}
              title={`${s.description} | v${s.version} | ${s.status}`}
            >
              {s.name}
            </button>
          ))}
        </div>
      )}
    </div>
  );
});

export default _StrategySelector;

