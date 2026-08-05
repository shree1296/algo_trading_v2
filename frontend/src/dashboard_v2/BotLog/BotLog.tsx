import { timeOf, useTradingCockpitStream, type ExecutionLogItem } from "../Hooks/useTradingCockpitStream";
import {
  WidgetContainer,
  WidgetBody,
} from "../../shared/components/widget";
import {
  COLOR_DANGER,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_TEXT_PRIMARY,
  COLOR_BORDER,
  COLOR_ROW_DIVIDER,
  COLOR_ROW_HOVER,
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

function eventText(item: ExecutionLogItem): string {
  if (item.reason) return item.reason;
  if (item.value !== "--") return item.value;
  return item.metric;
}

function TableHeader() {
  return (
    <div style={{ flexShrink: 0, display: "grid", gridTemplateColumns: "66px 92px minmax(130px, 1fr) 66px 64px", gap: SPACING_XS, padding: `${SPACING_SM}px ${SPACING_SM}px`, borderBottom: `1px solid ${COLOR_BORDER}`, background: COLOR_ROW_HOVER, color: COLOR_MUTED, fontSize: FONT_SIZE_XS, fontWeight: 900, textTransform: "uppercase", letterSpacing: "0.06em" }}>
      <div>Time</div>
      <div>Component</div>
      <div>Event</div>
      <div>Result</div>
      <div>Latency</div>
    </div>
  );
}

function LogRow({ item }: { item: ExecutionLogItem }) {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "66px 92px minmax(130px, 1fr) 66px 64px",
        gap: SPACING_XS,
        alignItems: "center",
        padding: `${SPACING_SM}px ${SPACING_SM}px`,
        borderBottom: `1px solid ${COLOR_ROW_DIVIDER}`,
        fontFamily: FONT_MONO,
        fontSize: FONT_SIZE_SM,
        color: COLOR_TEXT_PRIMARY,
      }}
    >
      <div style={{ color: COLOR_MUTED }}>{timeOf(item.timestamp)}</div>
      <div style={{ fontWeight: 900 }}>{componentName(item)}</div>
      <div style={{ minWidth: 0 }}>
        <span style={{ color: item.reason ? COLOR_DANGER : COLOR_TEXT, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", display: "block" }}>
          {item.symbol !== "--" ? `${item.symbol} - ` : ""}{eventText(item)}
        </span>
      </div>
      <div style={{ color: statusColor(item.status), fontWeight: 900 }}>{item.status}</div>
      <div style={{ color: latencyColor(item.latencyMs), fontWeight: 900 }}>{formatLatency(item.latencyMs)}</div>
    </div>
  );
}

export default function BotLog() {
  const { connected, executionLog } = useTradingCockpitStream();
  const visibleEvents = executionLog.slice(0, 500);

  return (
    <WidgetContainer
      title="Bot Run Log"
      subtitle="Execution pipeline"
      connectionState={connected ? "connected" : "disconnected"}
    >
      <WidgetBody
        loading={false}
        empty={visibleEvents.length === 0}
        emptyMessage="Waiting for engine events"
      >
        <TableHeader />
        <div style={{ flex: 1, minHeight: 0, overflowY: "auto", overflowX: "hidden" }}>
          {visibleEvents.map((item) => (
            <LogRow key={item.id} item={item} />
          ))}
        </div>
      </WidgetBody>
    </WidgetContainer>
  );
}