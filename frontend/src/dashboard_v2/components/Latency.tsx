/**
 * Latency — Standalone latency monitoring panel
 *
 * Extracted from BotLog.tsx. Shows real measured timings per pipeline stage.
 */
import { useTradingCockpitStream, type ExecutionLogItem } from "../Hooks/useTradingCockpitStream";
import {
  WidgetContainer,
  WidgetBody,
} from "../../shared/components/widget";
import {
  COLOR_MUTED,
  COLOR_TEXT_PRIMARY,
  COLOR_BORDER,
  COLOR_ROW_DIVIDER,
  FONT_MONO,
  FONT_SIZE_XS,
  FONT_SIZE_SM,
  SPACING_XS,
  SPACING_SM,
} from "../../shared/theme/colors";
import {
  statusColor,
  latencyColor,
  formatLatency,
  componentName,
} from "../../shared/utils/executionLogHelpers";

const PIPELINE = [
  "Scanner",
  "Probability",
  "Brain",
  "Liquidity",
  "Risk",
  "Adaptive",
  "Decision",
  "Order Manager",
  "Broker ACK",
  "Exchange Fill",
  "Dashboard Update",
  "TOTAL",
];

export default function Latency() {
  const { executionLog } = useTradingCockpitStream();

  return (
    <WidgetContainer
      title="Latency"
      subtitle="Real measured timings"
    >
      <WidgetBody
        loading={false}
        empty={executionLog.length === 0}
      >
        <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: SPACING_SM }}>
          {PIPELINE.map((name) => {
            const item = findStage(executionLog, name);
            return (
              <div
                key={name}
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 58px",
                  gap: SPACING_XS,
                  padding: `${SPACING_XS}px 0`,
                  borderBottom: `1px solid ${COLOR_ROW_DIVIDER}`,
                  alignItems: "center",
                }}
              >
                <div>
                  <div
                    style={{
                      color: COLOR_TEXT_PRIMARY,
                      fontSize: FONT_SIZE_SM,
                      fontWeight: 900,
                    }}
                  >
                    {name}
                  </div>
                  <div
                    style={{
                      color: item ? statusColor(item.status) : COLOR_MUTED,
                      fontSize: FONT_SIZE_XS,
                      fontWeight: 900,
                      marginTop: 1,
                    }}
                  >
                    {item?.status ?? "WAIT"}
                  </div>
                </div>
                <div
                  style={{
                    color: latencyColor(item?.latencyMs),
                    fontSize: FONT_SIZE_SM,
                    fontWeight: 900,
                    textAlign: "right",
                    fontFamily: FONT_MONO,
                  }}
                >
                  {formatLatency(item?.latencyMs)}
                </div>
              </div>
            );
          })}
        </div>
      </WidgetBody>
    </WidgetContainer>
  );
}

function findStage(
  log: ExecutionLogItem[],
  name: string
): ExecutionLogItem | undefined {
  if (name === "TOTAL") {
    // Sum up all latencies for TOTAL
    const items = log.filter((item) => item.latencyMs != null);
    if (items.length === 0) return undefined;
    const totalLatency = items.reduce((sum, item) => sum + (item.latencyMs ?? 0), 0);
    const allPassed = items.every((item) => item.status === "PASS");
    const anyFailed = items.some((item) => item.status === "FAIL");
    return {
      id: "TOTAL",
      timestamp: "",
      symbol: "--",
      stage: "TOTAL",
      metric: "Total",
      value: "--",
      status: anyFailed ? "FAIL" : allPassed ? "PASS" : "RUNNING",
      latencyMs: totalLatency,
    };
  }

  // Find the most recent log item matching this stage
  return log.find((event) => componentName(event) === name);
}