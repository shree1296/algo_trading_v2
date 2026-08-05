import { memo } from "react";

const SPEEDS = [1, 2, 5, 10, 100];

const _ReplayControls = memo(function ReplayControls({
  status, speed, onPlay, onPause, onStop, onRestart, onNext, onPrev, onChangeSpeed, totalTrades, currentIndex,
}: {
  status: string; speed: number; onPlay: () => void; onPause: () => void; onStop: () => void;
  onRestart: () => void; onNext: () => void; onPrev: () => void; onChangeSpeed: (s: number) => void;
  totalTrades: number; currentIndex: number | null;
}) {
  const btnStyle = (active?: boolean): React.CSSProperties => ({
    background: active ? "#1E293B" : "transparent", border: "1px solid #262F3D", color: "#F8FAFC",
    borderRadius: 6, padding: "5px 10px", cursor: "pointer", fontSize: 9, fontWeight: 700,
    textTransform: "uppercase", transition: "all 0.15s",
  });

  return (
    <div style={{ background: "#11151C", border: "1px solid #262F3D", borderRadius: 10, padding: "10px 12px" }}>
      <div style={{ color: "#F8FAFC", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 8 }}>
        Replay Controls
      </div>
      <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
        {status !== "playing" ? (
          <button onClick={onPlay} style={{ ...btnStyle(), background: "#22C55E20", border: "1px solid #22C55E", color: "#22C55E" }}>▶ Play</button>
        ) : (
          <button onClick={onPause} style={{ ...btnStyle(), background: "#F59E0B20", border: "1px solid #F59E0B", color: "#F59E0B" }}>⏸ Pause</button>
        )}
        <button onClick={onStop} style={btnStyle()}>⏹ Stop</button>
        <button onClick={onRestart} style={btnStyle()}>↺ Restart</button>
        <button onClick={onPrev} disabled={currentIndex === null || currentIndex <= 0} style={btnStyle()}>◀ Prev</button>
        <button onClick={onNext} disabled={currentIndex !== null && currentIndex >= totalTrades - 1} style={btnStyle()}>Next ▶</button>

        <div style={{ width: 1, height: 20, background: "#262F3D", margin: "0 4px" }} />

        {SPEEDS.map((s) => (
          <button key={s} onClick={() => onChangeSpeed(s)} style={{ ...btnStyle(speed === s), borderColor: speed === s ? "#3B82F6" : "#262F3D", color: speed === s ? "#60A5FA" : "#94A3B8" }}>
            {s}x
          </button>
        ))}

        <div style={{ marginLeft: "auto", color: "#64748B", fontSize: 9, fontWeight: 700, fontFamily: "'JetBrains Mono', monospace" }}>
          {currentIndex !== null ? `Trade ${currentIndex + 1} / ${totalTrades}` : `${totalTrades} trades`}
        </div>
      </div>
    </div>
  );
});

export default _ReplayControls;

