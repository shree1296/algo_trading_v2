import { useCallback, useMemo } from "react";

import {
  Box,
  Button,
  Divider,
  Paper,
  Typography,
} from "@mui/material";

import RefreshIcon from "@mui/icons-material/Refresh";

import { useMemo, useCallback } from "react";

import type {
  ColDef,
  ValueFormatterParams,
  ICellRendererParams,
} from "ag-grid-community";

import DataGrid from "../components/DataGrid";
import { usePortfolio } from "../Hooks/usePortfolio";

import type {
  PortfolioPosition,
  PortfolioSummary,
  PositionSide,
  PositionStatus,
} from "../Types/portfolio";

function safeFiniteNumber(value: unknown): number {
  if (typeof value === "number" && Number.isFinite(value)) {
    return value;
  }

  if (typeof value === "string") {
    const n = Number(value);

    if (Number.isFinite(n)) {
      return n;
    }
  }

  return 0;
}

function formatCurrency(value: number) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(value);
}

function formatPercent(value: number) {
  return `${safeFiniteNumber(value).toFixed(2)}%`;
}

function directionFromSide(side: PositionSide): "BUY" | "SELL" {
  return side === "LONG" ? "BUY" : "SELL";
}

function directionColor(direction: "BUY" | "SELL") {
  return direction === "BUY"
    ? "#22c55e"
    : "#ef4444";
}

function statusColor(status: PositionStatus) {
  switch (status) {
    case "OPEN":
      return "#22c55e";

    case "CLOSED":
      return "#94A3B8";

    default:
      return "#f59e0b";
  }
}

export default function PortfolioPositions() {
  const {
    summary,
    positions,
    loading,
    error,
    refresh,
    hasPositions,
  } = usePortfolio();

  const onRefresh = useCallback(() => {
    refresh();
  }, [refresh]);

  const totalMTM = useMemo(() => {
    return positions.reduce((sum, p) => {
      const mtm =
        (p as { mtm?: number }).mtm ??
        (safeFiniteNumber(p.currentPrice) -
          safeFiniteNumber(p.entryPrice)) *
          safeFiniteNumber(p.quantity);

      return sum + safeFiniteNumber(mtm);
    }, 0);
  }, [positions]);

  const totalQty = useMemo(() => {
    return positions.reduce(
      (sum, p) =>
        sum + safeFiniteNumber(p.quantity),
      0
    );
  }, [positions]);

  const exposure = useMemo(() => {
    return safeFiniteNumber(
      (summary as PortfolioSummary).exposure
    );
  }, [summary]);

  const riskUtilization = safeFiniteNumber(
    summary?.riskUtilization
  );

  const columnDefs = useMemo<
    ColDef<PortfolioPosition>[]
  >(
    () => [
      {
        headerName: "Symbol",
        field: "symbol",
        minWidth: 120,
        flex: 1,
      },

      {
        headerName: "Qty",
        field: "quantity",
        minWidth: 90,
        flex: 0.6,

        valueFormatter: (
          params: ValueFormatterParams<PortfolioPosition>
        ) =>
          new Intl.NumberFormat("en-IN", {
            maximumFractionDigits: 0,
          }).format(
            safeFiniteNumber(params.value)
          ),
      },

      {
        headerName: "Side",
        field: "side",
        minWidth: 110,
        flex: 0.6,

        cellRenderer: (
          params: ICellRendererParams<PortfolioPosition>
        ) => {
          const direction = directionFromSide(
            params.value as PositionSide
          );

          return (
            <span
              style={{
                color:
                  directionColor(direction),
                fontWeight: 800,
              }}
            >
              {direction}
            </span>
          );
        },
      },

      {
        headerName: "Entry",
        field: "entryPrice",
        minWidth: 120,
        flex: 0.7,

        valueFormatter: (
          params: ValueFormatterParams<PortfolioPosition>
        ) =>
          formatCurrency(
            safeFiniteNumber(params.value)
          ),
      },

      {
        headerName: "Current",
        field: "currentPrice",
        minWidth: 120,
        flex: 0.7,

        valueFormatter: (
          params: ValueFormatterParams<PortfolioPosition>
        ) =>
          formatCurrency(
            safeFiniteNumber(params.value)
          ),
      },

      {
        headerName: "PnL",
        field: "pnl",
        minWidth: 120,
        flex: 0.7,

        valueFormatter: (
          params: ValueFormatterParams<PortfolioPosition>
        ) =>
          formatCurrency(
            safeFiniteNumber(params.value)
          ),

        cellStyle: params => ({
          color:
            safeFiniteNumber(params.value) >= 0
              ? "#22c55e"
              : "#ef4444",
          fontWeight: 700,
        }),
      },

      {
        headerName: "PnL %",
        field: "pnlPercent",
        minWidth: 110,
        flex: 0.6,

        valueFormatter: (
          params: ValueFormatterParams<PortfolioPosition>
        ) =>
          formatPercent(
            safeFiniteNumber(params.value)
          ),

        cellStyle: params => ({
          color:
            safeFiniteNumber(params.value) >= 0
              ? "#22c55e"
              : "#ef4444",
          fontWeight: 700,
        }),
      },

      {
        headerName: "MTM",
        minWidth: 120,
        flex: 0.7,

        valueGetter: params => {
          const p = params.data;

          if (!p) return 0;

          return (
            (p as { mtm?: number }).mtm ??
            (safeFiniteNumber(
              p.currentPrice
            ) -
              safeFiniteNumber(
                p.entryPrice
              )) *
              safeFiniteNumber(
                p.quantity
              )
          );
        },

        valueFormatter: (
          params: ValueFormatterParams<PortfolioPosition>
        ) =>
          formatCurrency(
            safeFiniteNumber(params.value)
          ),

        cellStyle: params => ({
          color:
            safeFiniteNumber(params.value) >= 0
              ? "#22c55e"
              : "#ef4444",
          fontWeight: 700,
        }),
      },

      {
        headerName: "Status",
        field: "status",
        minWidth: 120,
        flex: 0.6,

        cellRenderer: (
          params: ICellRendererParams<PortfolioPosition>
        ) => (
          <span
            style={{
              color: statusColor(
                params.value as PositionStatus
              ),
              fontWeight: 700,
            }}
          >
            {params.value}
          </span>
        ),
      },
    ],
    []
  );

  const defaultColDef = useMemo<ColDef>(
    () => ({
      sortable: true,
      filter: true,
      resizable: true,
    }),
    []
  );

    return (
    <Paper
      elevation={0}
      sx={{
        background: "#0B1220",
        border: "1px solid #1E293B",
        borderRadius: 3,
        display: "flex",
        flexDirection: "column",
        height: "100%",
        minHeight: 500,
        overflow: "hidden",
      }}
    >
      {/* ===========================
           HEADER
      ============================ */}
      <Box
        sx={{
          px: 3,
          py: 2,
          borderBottom: "1px solid #1E293B",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <Typography
          sx={{
            fontWeight: 900,
            fontSize: 14,
            color: "#F8FAFC",
            letterSpacing: ".08em",
            textTransform: "uppercase",
          }}
        >
          Portfolio Positions
        </Typography>

        <Button
          variant="outlined"
          size="small"
          startIcon={<RefreshIcon />}
          onClick={onRefresh}
          disabled={loading}
          sx={{
            textTransform: "none",
            borderColor: "#334155",
            color: "#CBD5E1",
          }}
        >
          Refresh
        </Button>
      </Box>

      {/* ===========================
           GRID
      ============================ */}

      <Box
        sx={{
          flex: 1,
          minHeight: 0,
          overflow: "hidden",
        }}
      >
        {!hasPositions ? (
          <Box
            sx={{
              height: "100%",
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              alignItems: "center",
              gap: 2,
            }}
          >
            <Typography
              sx={{
                color: "#94A3B8",
                fontSize: 18,
                fontWeight: 700,
              }}
            >
              No Open Positions
            </Typography>

            {error && (
              <Typography
                sx={{
                  color: "#EF4444",
                  fontSize: 13,
                }}
              >
                {error}
              </Typography>
            )}
          </Box>
        ) : (
          <DataGrid<PortfolioPosition>
            rowData={positions}
            columnDefs={columnDefs}
            defaultColDef={defaultColDef}
            animateRows
            suppressRowClickSelection
            rowHeight={42}
            headerHeight={42}
            style={{ background: "#0B1220" }}
            emptyMessage={error ? `Unable to load positions: ${error}` : "No positions available"}
          />
        )}
      </Box>

      {/* ===========================
           FOOTER TOTALS
      ============================ */}

      <Divider
        sx={{
          borderColor: "#1E293B",
        }}
      />

      <Box
        sx={{
          px: 3,
          py: 2,
        }}
      >
        <Box
          sx={{
            display: "flex",
            flexDirection: "row",
            flexWrap: "wrap",
            justifyContent: "space-between",
            gap: 5,
            width: "100%",
          }}
        >
          <Box>
            <Typography
              sx={{
                color: "#94A3B8",
                fontSize: 11,
                textTransform: "uppercase",
                fontWeight: 700,
              }}
            >
              Total Qty
            </Typography>

            <Typography
              sx={{
                color: "#F8FAFC",
                fontWeight: 900,
                fontSize: 18,
              }}
            >
              {totalQty}
            </Typography>
          </Box>

          <Box>
            <Typography
              sx={{
                color: "#94A3B8",
                fontSize: 11,
                textTransform: "uppercase",
                fontWeight: 700,
              }}
            >
              Exposure
            </Typography>

            <Typography
              sx={{
                color: "#3B82F6",
                fontWeight: 900,
                fontSize: 18,
              }}
            >
              {formatCurrency(exposure)}
            </Typography>
          </Box>

          <Box>
            <Typography
              sx={{
                color: "#94A3B8",
                fontSize: 11,
                textTransform: "uppercase",
                fontWeight: 700,
              }}
            >
              MTM
            </Typography>

            <Typography
              sx={{
                color:
                  totalMTM >= 0
                    ? "#22C55E"
                    : "#EF4444",
                fontWeight: 900,
                fontSize: 18,
              }}
            >
              {formatCurrency(totalMTM)}
            </Typography>
          </Box>

          <Box>
            <Typography
              sx={{
                color: "#94A3B8",
                fontSize: 11,
                textTransform: "uppercase",
                fontWeight: 700,
              }}
            >
              Risk Used
            </Typography>

            <Typography
              sx={{
                color:
                  riskUtilization >=
                  80
                    ? "#EF4444"
                    : riskUtilization >= 50
                    ? "#F59E0B"
                    : "#22C55E",
                fontWeight: 900,
                fontSize: 18,
              }}
            >
              {formatPercent(riskUtilization)}
            </Typography>
          </Box>
        </Box>
      </Box>
    </Paper>
  );
}
