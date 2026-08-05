import { memo } from "react";
import { useOptionAnalyticsContext } from "../../hooks/useOptionAnalyticsContext";

const _InstrumentSelector = memo(function InstrumentSelector() {
  const { instrument, setInstrument, availableInstruments } = useOptionAnalyticsContext();

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
        Instrument
      </span>
      <div style={{ display: "flex", gap: 4 }}>
        {availableInstruments.map((inst) => (
          <button
            key={inst}
            onClick={() => setInstrument(inst)}
            style={{
              background: instrument === inst ? "#1E293B" : "transparent",
              border: instrument === inst ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: instrument === inst ? "#60A5FA" : "#94A3B8",
              borderRadius: 6,
              padding: "5px 12px",
              cursor: "pointer",
              fontSize: 11,
              fontWeight: 700,
              textTransform: "uppercase",
              letterSpacing: "0.04em",
              transition: "all 0.15s",
            }}
          >
            {inst}
          </button>
        ))}
      </div>
    </div>
  );
});

export default _InstrumentSelector;
