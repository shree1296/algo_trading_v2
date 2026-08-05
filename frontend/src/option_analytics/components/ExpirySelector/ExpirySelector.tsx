import { memo } from "react";
import { useOptionAnalyticsContext } from "../../hooks/useOptionAnalyticsContext";

const _ExpirySelector = memo(function ExpirySelector() {
  const { expiry, setExpiry, availableExpiries } = useOptionAnalyticsContext();

  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <span style={{ color: "#64748B", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em" }}>
        Expiry
      </span>
      <div style={{ display: "flex", gap: 4 }}>
        {availableExpiries.map((exp) => (
          <button
            key={exp}
            onClick={() => setExpiry(exp)}
            style={{
              background: expiry === exp ? "#1E293B" : "transparent",
              border: expiry === exp ? "1px solid #3B82F6" : "1px solid #262F3D",
              color: expiry === exp ? "#60A5FA" : "#94A3B8",
              borderRadius: 6,
              padding: "5px 12px",
              cursor: "pointer",
              fontSize: 11,
              fontWeight: 700,
              textTransform: "capitalize",
              letterSpacing: "0.04em",
            }}
          >
            {exp}
          </button>
        ))}
      </div>
    </div>
  );
});

export default _ExpirySelector;
