import { Activity, CheckCircle2, Circle, XCircle } from "lucide-react";
import { timeOf, useTradingCockpitStream, type ScannerCandidate, type ScannerStage, type StageStatus } from "../Hooks/useTradingCockpitStream";

function statusColor(status: StageStatus): string {
  if (status === "PASS") return "#22C55E";
  if (status === "FAIL") return "#EF4444";
  if (status === "RUNNING") return "#F59E0B";
  return "#475569";
}

function StatusIcon({ status }: { status: StageStatus }) {
  if (status === "PASS") return <CheckCircle2 size={14} color="#22C55E" />;
  if (status === "FAIL") return <XCircle size={14} color="#EF4444" />;
  if (status === "RUNNING") return <Activity size={14} color="#F59E0B" />;
  return <Circle size={14} color="#475569" />;
}

export default function ScannerCockpit() {
  const { connected, scannerStages, scannerProgress, scannerRunning, candidates, eligibleCandidateCount } = useTradingCockpitStream();
  const activeStages = scannerStages.filter((stage) => stage.status !== "PENDING").slice(-9);
  const liquidityPassed = candidates.filter((candidate) => candidate.liquidity !== "--" && candidate.status !== "FAIL").length;
  const probabilityPassed = candidates.filter((candidate) => {
    const value = Number(candidate.probability.replace(/[^0-9.-]/g, ""));
    return isFinite(value) && value >= 72;
  }).length;
  const brainPassed = candidates.filter((candidate) => {
    const value = Number(candidate.brainScore.replace(/[^0-9.-]/g, ""));
    return isFinite(value) && value >= 75;
  }).length;
  const rejected = candidates.filter((candidate) => !candidate.eligible).length;

  return (
    <section
      style={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        background: "#11151C",
        border: "1px solid #262F3D",
        borderRadius: 16,
        overflow: "hidden",
      }}
    >
      <header
        style={{
          flexShrink: 0,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "11px 12px",
          borderBottom: "1px solid #1E293B",
        }}
      >
        <div>
          <div style={{ color: "#FFFFFF", fontSize: 10, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.12em" }}>
            Scanner Cockpit
          </div>
          <div style={{ color: "#64748B", fontSize: 10, fontWeight: 800, marginTop: 3 }}>
            Candidates Found: {candidates.length} | Eligible: {eligibleCandidateCount}
          </div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span style={{ color: scannerRunning ? "#F59E0B" : "#22C55E", fontSize: 10, fontWeight: 900 }}>
            {scannerRunning ? "RUNNING" : "READY"}
          </span>
          <span
            style={{
              background: connected ? "#22C55E22" : "#EF444422",
              color: connected ? "#22C55E" : "#EF4444",
              border: connected ? "1px solid #22C55E55" : "1px solid #EF444455",
              borderRadius: 999,
              padding: "2px 8px",
              fontSize: 9,
              fontWeight: 900,
            }}
          >
            {connected ? "LIVE" : "OFFLINE"}
          </span>
        </div>
      </header>

      <div style={{ flexShrink: 0, padding: "10px 12px", borderBottom: "1px solid #1E293B" }}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 5, marginBottom: 8 }}>
          <MiniMetric label="Universe" value="--" />
          <MiniMetric label="Liquidity" value={String(liquidityPassed)} />
          <MiniMetric label="Probability" value={String(probabilityPassed)} />
          <MiniMetric label="Brain" value={String(brainPassed)} />
          <MiniMetric label="Eligible" value={String(eligibleCandidateCount)} color="#22C55E" />
          <MiniMetric label="Rejected" value={String(rejected)} color={rejected > 0 ? "#EF4444" : "#94A3B8"} />
          <MiniMetric label="Stage" value={activeStages.at(-1)?.label ?? "Waiting"} />
          <MiniMetric label="ETA" value="--" />
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
          <span style={{ color: "#94A3B8", fontSize: 9, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.1em" }}>
            Scanner Progress
          </span>
          <span style={{ color: "#F8FAFC", fontSize: 11, fontWeight: 900 }}>{scannerProgress}%</span>
        </div>
        <div style={{ height: 8, borderRadius: 999, background: "#0B1220", border: "1px solid #1E293B", overflow: "hidden" }}>
          <div style={{ width: `${scannerProgress}%`, height: "100%", background: scannerRunning ? "#F59E0B" : "#22C55E" }} />
        </div>
      </div>

      <div style={{ flex: 1, minHeight: 0, display: "grid", gridTemplateColumns: "0.85fr 1.15fr" }}>
        <div style={{ minHeight: 0, overflowY: "auto", padding: 10, borderRight: "1px solid #1E293B" }}>
          {activeStages.length === 0 ? (
            <div style={{ color: "#64748B", fontSize: 11, fontWeight: 800, textAlign: "center", paddingTop: 26 }}>
              Waiting for market open
            </div>
          ) : (
            activeStages.map((stage) => <StageRow key={stage.label} stage={stage} />)
          )}
        </div>

        <div style={{ minHeight: 0, display: "flex", flexDirection: "column" }}>
          <CandidateHeader />
          <div style={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
            {candidates.length === 0 ? (
              <div style={{ color: "#64748B", fontSize: 11, fontWeight: 800, textAlign: "center", paddingTop: 26 }}>
                No qualified candidates
              </div>
            ) : (
              candidates.map((candidate, idx) => <CandidateRow key={`${candidate.symbol}-${idx}`} candidate={candidate} />)
            )}
          </div>
        </div>
      </div>
    </section>
  );
}

function MiniMetric({ label, value, color = "#F8FAFC" }: { label: string; value: string; color?: string }) {
  return (
    <div style={{ minWidth: 0, border: "1px solid #1E293B", borderRadius: 7, background: "#050A14", padding: "4px 5px" }}>
      <div style={{ color: "#94A3B8", fontSize: 8, fontWeight: 900, textTransform: "uppercase", whiteSpace: "nowrap" }}>{label}</div>
      <div style={{ color, fontSize: 10, fontWeight: 900, marginTop: 2, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{value}</div>
    </div>
  );
}

function StageRow({ stage }: { stage: ScannerStage }) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "54px 16px 1fr auto", gap: 7, alignItems: "center", padding: "5px 0" }}>
      <div style={{ color: "#64748B", fontSize: 10, fontFamily: "JetBrains Mono, Consolas, monospace" }}>
        {stage.timestamp ? timeOf(stage.timestamp) : "--:--:--"}
      </div>
      <StatusIcon status={stage.status} />
      <div style={{ minWidth: 0 }}>
        <div style={{ color: "#E2E8F0", fontSize: 10, fontWeight: 900, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
          {stage.label}
        </div>
        {stage.detail && (
          <div style={{ color: "#64748B", fontSize: 9, marginTop: 1, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
            {stage.detail}
          </div>
        )}
      </div>
      <div style={{ color: statusColor(stage.status), fontSize: 9, fontWeight: 900 }}>{stage.status}</div>
    </div>
  );
}

function CandidateHeader() {
  return (
    <div
      style={{
        flexShrink: 0,
        display: "grid",
        gridTemplateColumns: "1fr 52px 42px 58px 58px 58px 52px 46px",
        gap: 6,
        padding: "7px 9px",
        borderBottom: "1px solid #1E293B",
        color: "#94A3B8",
        fontSize: 8,
        fontWeight: 900,
        textTransform: "uppercase",
        letterSpacing: "0.05em",
      }}
    >
      <div>Symbol</div>
      <div>Strike</div>
      <div>CE/PE</div>
      <div>Prob</div>
      <div>Liquid</div>
      <div>Brain</div>
      <div>Risk</div>
      <div>Eligible</div>
    </div>
  );
}

function CandidateRow({ candidate }: { candidate: ScannerCandidate }) {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "1fr 52px 42px 58px 58px 58px 52px 46px",
        gap: 6,
        padding: "7px 9px",
        borderBottom: "1px solid #111827",
        color: "#E2E8F0",
        fontSize: 10,
        fontFamily: "JetBrains Mono, Consolas, monospace",
        alignItems: "center",
      }}
    >
      <div style={{ fontWeight: 900, overflow: "hidden", textOverflow: "ellipsis" }}>{candidate.symbol}</div>
      <div>{candidate.strike}</div>
      <div>{candidate.side}</div>
      <div>{candidate.probability}</div>
      <div>{candidate.liquidity}</div>
      <div>{candidate.brainScore}</div>
      <div>{candidate.riskScore}</div>
      <div style={{ color: candidate.eligible ? "#22C55E" : "#EF4444", fontWeight: 900 }}>
        {candidate.eligible ? "YES" : "NO"}
      </div>
    </div>
  );
}
