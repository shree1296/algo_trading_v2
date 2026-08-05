/**
 * OptionChainTable — renders live CE/PE option chain data
 * for NIFTY or BANKNIFTY with strike, LTP, OI, Volume.
 *
 * Inline styles only (no CSS modules needed).
 */
import React from "react";
import type { OptionChainResponse, OptionChainRow } from "../Hooks/useOptionChain";
import {
  WidgetContainer,
  WidgetBody,
} from "../../shared/components/widget";
import {
  COLOR_SUCCESS,
  COLOR_DANGER,
  COLOR_MUTED,
  COLOR_TEXT,
  COLOR_TEXT_PRIMARY,
  COLOR_BORDER,
  COLOR_ROW_DIVIDER,
  FONT_MONO,
  FONT_SIZE_XS,
  FONT_SIZE_SM,
  SPACING_SM,
} from "../../shared/theme/colors";

// ── Helpers ──────────────────────────────────────────────────────────

function fmt(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return v.toFixed(digits);
}

function fmtLarge(v: number | null | undefined): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  if (Math.abs(v) >= 1_00_000) return `${(v / 1_00_000).toFixed(1)}L`;
  if (Math.abs(v) >= 1_000) return `${(v / 1_000).toFixed(1)}K`;
  return v.toFixed(0);
}

const COL_HEADERS = ["Strike", "CE LTP", "CE OI", "CE Vol", "CE Chg OI", "PE LTP", "PE OI", "PE Vol", "PE Chg OI"];

// ── Styles ──────────────────────────────────────────────────────────

const CELL: React.CSSProperties = {
  padding: "3px 4px",
  fontSize: FONT_SIZE_SM,
  fontFamily: FONT_MONO,
  whiteSpace: "nowrap",
  overflow: "hidden",
  textOverflow: "ellipsis",
  textAlign: "right",
};

const CELL_LEFT: React.CSSProperties = {
  ...CELL,
  textAlign: "left",
  fontWeight: 900,
  color: COLOR_TEXT_PRIMARY,
};

const CELL_STRIKE: React.CSSProperties = {
  ...CELL,
  textAlign: "center",
  fontWeight: 900,
  color: COLOR_MUTED,
};

const CELL_CE: React.CSSProperties = {
  ...CELL,
  color: COLOR_SUCCESS,
};

const CELL_PE: React.CSSProperties = {
  ...CELL,
  color: COLOR_DANGER,
};

const HEADER_CELL: React.CSSProperties = {
  padding: "5px 4px",
  fontSize: FONT_SIZE_XS,
  fontWeight: 900,
  textTransform: "uppercase",
  letterSpacing: "0.06em",
  color: COLOR_MUTED,
  textAlign: "right",
  borderBottom: `1px solid ${COLOR_BORDER}`,
  whiteSpace: "nowrap",
};

// ── Row ──────────────────────────────────────────────────────────────

function ChainRow({ row }: { row: OptionChainRow }) {
  const ceColor = row.ce_change_oi >= 0 ? COLOR_SUCCESS : COLOR_DANGER;
  const peColor = row.pe_change_oi >= 0 ? COLOR_DANGER : COLOR_SUCCESS;

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(9, 1fr)",
        borderBottom: `1px solid ${COLOR_ROW_DIVIDER}`,
        alignItems: "center",
      }}
    >
      <div style={CELL_STRIKE}>{fmt(row.strike, 0)}</div>
      <div style={CELL_CE}>{fmt(row.ce_ltp)}</div>
      <div style={CELL_CE}>{fmtLarge(row.ce_oi)}</div>
      <div style={CELL_CE}>{fmtLarge(row.ce_volume)}</div>
      <div style={{ ...CELL_CE, color: ceColor }}>
        {row.ce_change_oi >= 0 ? "+" : ""}{fmtLarge(row.ce_change_oi)}
      </div>
      <div style={CELL_PE}>{fmt(row.pe_ltp)}</div>
      <div style={CELL_PE}>{fmtLarge(row.pe_oi)}</div>
      <div style={CELL_PE}>{fmtLarge(row.pe_volume)}</div>
      <div style={{ ...CELL_PE, color: peColor }}>
        {row.pe_change_oi >= 0 ? "+" : ""}{fmtLarge(row.pe_change_oi)}
      </div>
    </div>
  );
}

// ── Table ────────────────────────────────────────────────────────────

export function OptionChainTable({
  data,
  title,
}: {
  data: OptionChainResponse | null;
  title: string;
}) {
  const chain = data?.chain ?? [];
  const spot = data?.spot ?? 0;
  const pcr = data?.pcr;

  // Only show OTM & ATM strikes (±12 around ATM)
  let visibleRows = chain;
  if (chain.length > 25) {
    const atmIndex = chain.findIndex((r) => r.moneyness === "ATM");
    const start = Math.max(0, atmIndex - 12);
    const end = Math.min(chain.length, atmIndex + 13);
    visibleRows = chain.slice(start, end);
  }

  const isEmpty = visibleRows.length === 0;

  return (
    <WidgetContainer
      title={title}
      subtitle="Live option chain"
      connectionState={chain.length > 0 ? "connected" : "warning"}
    >
      <WidgetBody
        loading={false}
        empty={isEmpty}
        emptyMessage="No option chain data"
      >
        {/* Column headers */}
        <div
          style={{
            flexShrink: 0,
            display: "grid",
            gridTemplateColumns: "repeat(9, 1fr)",
            padding: 0,
          }}
        >
          {COL_HEADERS.map((h) => (
            <div key={h} style={HEADER_CELL}>
              {h}
            </div>
          ))}
        </div>

        {/* Rows */}
        <div style={{ flex: 1, minHeight: 0, overflowY: "auto" }}>
          {visibleRows.map((row, idx) => (
            <ChainRow key={`${row.strike}-${row.expiry}-${idx}`} row={row} />
          ))}
        </div>

        {/* Footer summary */}
        {data && (
          <footer
            style={{
              flexShrink: 0,
              padding: `${SPACING_SM}px ${SPACING_SM}px`,
              borderTop: `1px solid ${COLOR_BORDER}`,
              display: "flex",
              justifyContent: "space-between",
              color: COLOR_MUTED,
              fontSize: FONT_SIZE_XS,
              fontWeight: 800,
            }}
          >
            <span>ATM: {data.atm ? fmt(data.atm, 0) : "—"}</span>
            <span>Spot: {spot ? fmt(spot, 2) : "—"}</span>
            <span>PCR: {pcr != null ? fmt(pcr, 2) : "—"}</span>
            <span>Max Pain: {data.max_pain ? fmt(data.max_pain, 0) : "—"}</span>
            <span>Flow: {data.flow_bias ?? "—"}</span>
            <span>Expiry: {data.expiry ?? "—"}</span>
          </footer>
        )}
      </WidgetBody>
    </WidgetContainer>
  );
}

export default OptionChainTable;