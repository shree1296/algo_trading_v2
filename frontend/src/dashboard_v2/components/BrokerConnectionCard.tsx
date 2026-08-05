import React from 'react';
import { useBrokerStatus } from "../Hooks/useBrokerStatus";
import { WidgetContainer, WidgetBody } from '../../shared/components/widget';
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_WARNING,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_TEXT_PRIMARY,
  COLOR_PANEL,
  COLOR_BORDER,
  COLOR_ROW_HOVER,
  COLOR_ROW_DIVIDER,
  COLOR_BADGE_RED_BORDER,
  COLOR_DISABLED,
  COLOR_SURFACE_DANGER,
  SPACING_XXS,
  SPACING_XS,
  SPACING_SM,
  SPACING_MD,
  RADIUS_SM,
  RADIUS_MD,
  FONT_SIZE_XS,
  FONT_SIZE_SM,
  FONT_SIZE_MD,
  FONT_MONO,
} from '../../shared/theme/colors';

function money(value: number | null | undefined): string {
  if (value == null || !isFinite(value)) return "--";
  return "\u20B9 " + value.toLocaleString("en-IN", { maximumFractionDigits: 0 });
}

function secondsToHms(seconds: number | null | undefined): string {
  if (seconds == null || !isFinite(seconds) || seconds <= 0) return "--";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return h + "h " + m + "m " + s + "s";
}

function MetricBlock(props: { label: string; value: string; color?: string; loading?: boolean }): React.ReactElement {
  const finalColor = props.loading ? COLOR_DISABLED : (props.color || COLOR_TEXT);
  const displayVal = props.loading ? "--" : props.value;
  return React.createElement('div', { style: { minWidth: 0, border: `1px solid ${COLOR_BORDER}`, borderRadius: RADIUS_SM, background: COLOR_PANEL, padding: `${SPACING_XS}px ${SPACING_XS}px` } },
    React.createElement('div', { style: { color: COLOR_MUTED, textTransform: "uppercase", fontWeight: 900, letterSpacing: "0.04em", fontSize: FONT_SIZE_XS, whiteSpace: "nowrap" } }, props.label),
    React.createElement('div', { style: { color: finalColor, fontWeight: 900, fontSize: FONT_SIZE_MD, lineHeight: 1.15, marginTop: SPACING_XS, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" } }, displayVal)
  );
}

function OrderPanel(props: { title: string; count: number; items: Array<any>; emptyLabel: string; loading: boolean }): React.ReactElement {
  const inner = props.loading
    ? React.createElement('div', { style: { color: COLOR_DISABLED, fontSize: FONT_SIZE_MD, fontWeight: 800, textAlign: "center", padding: SPACING_MD } }, "Loading...")
    : props.items.length === 0
      ? React.createElement('div', { style: { color: COLOR_DISABLED, fontSize: FONT_SIZE_MD, fontWeight: 800, textAlign: "center", padding: SPACING_MD } }, props.emptyLabel)
      : React.createElement(React.Fragment, null,
          ...props.items.slice(0, 3).map((o: any) =>
            React.createElement('div', { key: o.id, style: { display: "grid", gridTemplateColumns: "1fr 24px", gap: SPACING_XS, padding: `${SPACING_XXS}px ${SPACING_SM}px`, borderTop: `1px solid ${COLOR_ROW_DIVIDER}`, color: COLOR_TEXT_PRIMARY, fontSize: FONT_SIZE_SM, fontFamily: FONT_MONO } },
              React.createElement('div', { style: { fontWeight: 900, overflow: "hidden", textOverflow: "ellipsis" } }, o.symbol),
              React.createElement('div', { style: { textAlign: "right", color: COLOR_MUTED } }, o.qty > 0 ? String(o.qty) : ""),
              o.reason ? React.createElement('div', { style: { gridColumn: "1 / -1", fontSize: FONT_SIZE_XS, color: COLOR_DANGER, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" } }, o.reason) : null
            )
          )
        );

  return React.createElement('div', { style: { border: `1px solid ${COLOR_BORDER}`, borderRadius: RADIUS_MD, overflow: "hidden", display: "flex", flexDirection: "column", minHeight: 0 } },
    React.createElement('div', { style: { display: "flex", alignItems: "center", justifyContent: "space-between", padding: `${SPACING_XS}px ${SPACING_SM}px`, background: COLOR_ROW_HOVER, color: COLOR_MUTED, fontSize: FONT_SIZE_XS, fontWeight: 900, textTransform: "uppercase", flexShrink: 0 } },
      React.createElement('span', null, props.title),
      React.createElement('span', { style: { color: props.count > 0 ? COLOR_TEXT : COLOR_DISABLED } }, String(props.count))
    ),
    React.createElement('div', { style: { flex: 1, overflowY: "auto", minHeight: 0 } }, inner)
  );
}

export default function BrokerConnectionCard() {
  const { status, loading, error, refresh, isConnected, sessionValid, pendingOrders, rejectedOrders, openPositions, lastError } = useBrokerStatus();

  const connectionStatusColor = isConnected ? COLOR_SUCCESS : error ? COLOR_DANGER : COLOR_WARNING;
  const connectionStatusLabel = isConnected ? "CONNECTED" : error ? "ERROR" : "AUTH_REQUIRED";
  const availableFunds = status?.funds?.available ?? null;
  const usedFunds = status?.funds?.used ?? null;
  const totalFunds = status?.funds?.total ?? null;
  const avgFillMs = status?.performance?.average_fill_time_ms ?? null;
  const lastLatencyMs = status?.performance?.last_api_latency_ms ?? null;
  const sessionExpiresIn = status?.session?.remaining_seconds ?? null;
  const todayOrders = status?.orders?.today_count ?? 0;
  const items = status?.orders?.items;

  const bodyChildren = React.createElement(React.Fragment, null,
    React.createElement('div', { style: { flexShrink: 0, display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: SPACING_XS } },
      React.createElement(MetricBlock, { label: "Status", value: connectionStatusLabel, color: connectionStatusColor, loading }),
      React.createElement(MetricBlock, { label: "Session", value: sessionValid ? "Valid" : "Expired", color: sessionValid ? COLOR_SUCCESS : COLOR_DANGER, loading }),
      React.createElement(MetricBlock, { label: "Session TTL", value: secondsToHms(sessionExpiresIn), loading }),
      React.createElement(MetricBlock, { label: "Avail Funds", value: money(availableFunds), loading }),
      React.createElement(MetricBlock, { label: "Used Margin", value: money(usedFunds), loading }),
      React.createElement(MetricBlock, { label: "Total Margin", value: money(totalFunds), loading }),
      React.createElement(MetricBlock, { label: "Open Pos", value: String(openPositions), loading }),
      React.createElement(MetricBlock, { label: "Today Orders", value: String(todayOrders), loading }),
      React.createElement(MetricBlock, { label: "Pending", value: String(pendingOrders), color: pendingOrders > 0 ? COLOR_WARNING : COLOR_TEXT, loading }),
      React.createElement(MetricBlock, { label: "Rejected", value: String(rejectedOrders), color: rejectedOrders > 0 ? COLOR_DANGER : COLOR_TEXT, loading }),
      React.createElement(MetricBlock, { label: "Avg Fill", value: avgFillMs != null ? avgFillMs.toFixed(1) + "ms" : "--", loading }),
      React.createElement(MetricBlock, { label: "Latency", value: lastLatencyMs != null ? lastLatencyMs.toFixed(1) + "ms" : "--", color: lastLatencyMs != null && lastLatencyMs > 500 ? COLOR_DANGER : COLOR_TEXT, loading })
    ),
    React.createElement('div', { style: { flex: 1, minHeight: 0, display: "grid", gridTemplateColumns: "1fr 1fr", gap: SPACING_SM, overflow: "hidden" } },
      React.createElement(OrderPanel, { title: "Pending Orders", count: pendingOrders, items: (items?.pending ?? []).map((o: any) => ({ id: o.order_id, symbol: o.symbol, status: o.status, qty: o.quantity })), emptyLabel: "No pending", loading }),
      React.createElement(OrderPanel, { title: "Rejected Orders", count: rejectedOrders, items: (items?.rejected ?? []).map((o: any) => ({ id: o.order_id, symbol: o.symbol, status: o.status, qty: 0, reason: o.rejection_reason })), emptyLabel: "No rejects", loading })
    ),
    lastError ? React.createElement('div', { style: { flexShrink: 0, marginTop: SPACING_SM, padding: `${SPACING_XS}px ${SPACING_MD}px`, background: COLOR_SURFACE_DANGER, border: `1px solid ${COLOR_BADGE_RED_BORDER}`, borderRadius: RADIUS_SM, color: COLOR_DANGER, fontSize: FONT_SIZE_SM, fontWeight: 700, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" } }, "\u26A0 " + lastError) : null
  );

  return (
    <WidgetContainer
      title="Broker Connection"
      subtitle="Zerodha status"
      connectionState={isConnected ? "connected" : error ? "disconnected" : "reconnecting"}
    >
      <WidgetBody
        loading={loading}
        empty={false}
        error={error ?? undefined}
        onRetry={refresh}
      >
        {bodyChildren}
      </WidgetBody>
    </WidgetContainer>
  );
}