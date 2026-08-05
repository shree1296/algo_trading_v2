import React, { useEffect, useRef, useState } from "react";
import axios from "axios";
import { API_BASE } from "../config/api";
// import useScannerStream from "../hooks/useScannerStream";
import useScannerSseStream from "../hooks/useScannerSseStream";

import DataGrid from "../dashboard_v2/components/DataGrid";
import {
  Brain,
  Target,
  Zap,
  Trophy,
  Activity,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import type {
  ColDef,
  GridReadyEvent,
  ValueFormatterParams,
} from "ag-grid-community";

interface Opportunity {
  // minimal streaming fields
  // (additional fields can still arrive from websocket)

  symbol: string;
  expiry: string;
  signal: string;
  transaction_type?: string;
  entry: number;
  current: number;
  target: number;
  sl: number;
  brain_score: number;
  winrate: number;
  lot_size: number;
}

interface LearningStats {
  predictions_collected: number;
  predictions_required: number;
  accuracy: number;
  patterns_learned: number;
  patterns_validated: number;
  learning_status: string;
  completion_percent: number;
  estimated_days: number;
  total_pnl: number;
}

interface AIDecisionFunnel {
  scanned: number;
  passed_liquidity: number;
  passed_flow_filters: number;
  passed_regime_filters: number;
  passed_risk_filters: number;
  passed_entry_threshold: number;
  captured: number;
  resolved: number;
}

const LiveScanner: React.FC = () => {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [, setCapital] = useState<number>(0);
  const [scannedCount, setScannedCount] = useState<number>(0);
  const [rejectedCount, setRejectedCount] = useState<number>(0);
  const [maxWinrate, setMaxWinrate] = useState<number>(0);
  const [marketStatus, setMarketStatus] = useState<string>("OPEN");
  const [decisionFunnel, setDecisionFunnel] = useState<AIDecisionFunnel | null>(
    null,
  );

  // When using SSE, we render a compact table with only:
  // symbol | entry | target | trend(signal)

  const [watchlistCount, setWatchlistCount] = useState<number>(0);
  const [tradeableCount, setTradeableCount] = useState<number>(0);
  const [learningStats, setLearningStats] = useState<LearningStats>({
    predictions_collected: 0,
    predictions_required: 1000,
    accuracy: 0,
    patterns_learned: 0,
    patterns_validated: 0,
    learning_status: "INITIALIZING",
    completion_percent: 0,
    estimated_days: 0,
    total_pnl: 0,
  });

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Single source of truth for scanner KPIs + pipeline counters
        const [scannerResponse] = await Promise.all([
          axios.get(`${API_BASE}/debug/scanner`),
        ]);

        const scannerData =
          scannerResponse.data?.scanner ??
          scannerResponse.data?.data?.scanner ??
          scannerResponse.data?.data ??
          scannerResponse.data ??
          {};

        // Optional: grid rows are driven by SSE handlers below.
        // Do NOT derive KPIs (scanned/rejected/watchlist/tradeable) from this.


        // Capital source of truth: /api/v1/zerodha/margins
        let currentCapital = null;
        try {
          const marginsResp = await axios.get(
            `${API_BASE}/api/v1/zerodha/margins`,
          );
          const equity = marginsResp?.data?.margins?.equity?.available;
          const cash = equity?.cash;
          currentCapital = cash ?? 0;
        } catch {
          currentCapital = 0;
        }
        setCapital(Number(currentCapital) || 0);

        // ===== Live Scanner header KPIs (debug/scanner ONLY) =====
        const rejectedCount =
          Array.isArray(scannerData?.scanner_rejections)
            ? scannerData.scanner_rejections.length
            : 0;

        setScannedCount(Number(scannerData?.symbols_scanned ?? 0));
        setRejectedCount(rejectedCount);
        setWatchlistCount(Number(scannerData?.watchlist_created ?? 0));
        setTradeableCount(Number(scannerData?.tradeable_created ?? 0));

        // Preserve existing labels/fields for the extra badge (not part of your required KPI mapping)
        setMaxWinrate(Number(scannerData?.max_win_rate ?? 0));
        setMarketStatus(scannerData?.market_status ?? "OPEN");

        // ===== Learning stats (kept as-is, comes from existing debug/dashboard learning model) =====
        // Do not use dashboard for scanner KPIs; learning section is out of scope.
        // Fetch once more for learning only.
        const dashboardResponse = await axios.get(`${API_BASE}/debug/dashboard`);
        const d = dashboardResponse.data?.data ?? dashboardResponse.data ?? {};

        const accuracyPct =
          typeof d?.learning?.accuracy === "number"
            ? d.learning.accuracy * 100
            : null;
        const progressPct =
          typeof d?.learning?.learning_progress === "number"
            ? d.learning.learning_progress
            : 0;
        const completionPercent = progressPct;

        const modelStatus = progressPct > 0 ? "RUNNING" : "INITIALIZING";
        setLearningStats({
          predictions_collected: d?.predictions?.captured ?? 0,
          predictions_required: 1000,
          accuracy: accuracyPct ?? 0,
          patterns_learned: d?.patterns?.learned ?? 0,
          patterns_validated: 0,
          learning_status:
            progressPct > 0 ? "COLLECTING / OPTIMIZING" : modelStatus,
          completion_percent: completionPercent,
          estimated_days: d?.learning?.estimated_completion_days ?? 20,
          total_pnl: 0,
        });

        // ===== Institutional Discovery Pipeline (debug/scanner ONLY) =====
        const passedIv = Number(scannerData?.passed_iv_filter ?? 0);
        const passedPcr = Number(scannerData?.passed_pcr_filter ?? 0);
        const passedFlowFilters =
          passedIv > 0 || (scannerData?.passed_iv_filter !== undefined)
            ? passedIv
            : passedPcr;

        // Candidates Identified is displayed via decisionFunnel (already mapped below).

        setDecisionFunnel({
          scanned: Number(scannerData?.symbols_scanned ?? 0),
          // Liquidity filtering is expected to happen during order execution,
          // not inside this scanner UI.
          passed_liquidity: 0,
          passed_flow_filters: passedFlowFilters,
          passed_regime_filters: Number(
            scannerData?.passed_market_regime_filter ?? 0,
          ),
          // Keep these fields consistent with your UI pipeline structure
          passed_risk_filters: Number(scannerData?.passed_market_regime_filter ?? 0),
          passed_entry_threshold: Number(scannerData?.passed_entry_threshold ?? 0),
          captured: Number(d?.predictions?.captured ?? 0),
          resolved: 0,
        });
      } catch (error) {
        console.error("Error fetching scanner data:", error);
      }
    };

    fetchData();
  }, []);

  const columnDefs: ColDef<Opportunity>[] = [
    {
      headerName: "Symbol",
      field: "symbol",
      flex: 1,
      minWidth: 100,
    },
    {
      headerName: "Entry",
      field: "entry",
      flex: 0.8,
      valueFormatter: (p: ValueFormatterParams) =>
        p.value ? p.value.toFixed(2) : "0.00",
    },
    {
      headerName: "Target",
      field: "target",
      flex: 0.8,
      valueFormatter: (p: ValueFormatterParams) =>
        p.value ? p.value.toFixed(2) : "0.00",
    },
    {
      headerName: "Trend",
      field: "signal",
      valueGetter: (p) => p.data?.transaction_type || p.data?.signal || "",
      flex: 1,
      cellClass: (params) => {
        if (params.value === "BUY_CALL") return "text-emerald-600 font-bold";
        if (params.value === "BUY_PUT") return "text-rose-600 font-bold";
        return "text-slate-400 font-medium";
      },
    },
  ];

  // Ensure unique ID for row updates and fix AG Grid Warning #25
  const getRowId = (params: any) =>
    `${params.data.symbol}-${params.data.expiry}`;

  const getRowStyle = () => {
    // Compact SSE table: avoid capital/winrate-based eligibility styling.
    return { backgroundColor: "transparent", color: "#475569" };
  };

  const LearningCard = ({
    label,
    value,
    icon: Icon,
    colorClass,
    subValue,
  }: any) => (
    <div className="bg-white border border-slate-200 p-4 rounded-xl shadow-sm flex flex-col justify-between">
      <div className="flex justify-between items-start mb-2">
        <div
          className={`p-2 rounded-lg bg-slate-50 border border-slate-100 ${colorClass}`}
        >
          <Icon size={16} />
        </div>
        {subValue && (
          <span className="text-[10px] font-bold text-slate-400 uppercase tracking-tighter">
            {subValue}
          </span>
        )}
      </div>
      <div>
        <p className="text-[9px] font-bold text-slate-500 uppercase tracking-widest mb-1">
          {label}
        </p>
        <p className="text-xl font-black text-slate-900 tracking-tight">
          {value}
        </p>
      </div>
    </div>
  );

  const FunnelItem = ({
    label,
    value,
    isLast = false,
  }: {
    label: string;
    value: number;
    isLast?: boolean;
  }) => (
    <React.Fragment>
      <div className="flex items-center justify-between w-full px-4 py-2 bg-white border border-slate-100 rounded-lg shadow-sm">
        <span className="text-xs text-slate-600 font-medium uppercase tracking-tight">
          {label}
        </span>
        <span className="text-sm font-bold text-slate-800">
          {value.toLocaleString()}
        </span>
      </div>
      {!isLast && (
        <div className="text-indigo-300 text-xs font-bold my-1">↓</div>
      )}
    </React.Fragment>
  );


  // Real-time scanner streaming (no idle/loading state)
  const latestSymbolRef = useRef<string | null>(null);
  const latestStageRef = useRef<string>("SCANNING");

  useScannerSseStream((msg) => {
    const eventType = msg?.event_type;

    // SSE payload uses { event_type, rows }.
    if (eventType === "SCANNER_SSE_CANDIDATES") {
      const rows = Array.isArray(msg?.rows) ? msg.rows : [];
      setOpportunities(() => {
        const next = [...rows];
        return next.slice(0, 200);
      });
      return;
    }

    const payload = msg?.payload;


    switch (eventType) {
      case "SCANNER_CANDIDATE_EVENT": {
        const incoming: any = payload;
        const symbol =
          incoming?.symbol || incoming?.metadata?.symbol || "UNKNOWN";
        latestSymbolRef.current = symbol;

        const metadata = incoming?.metadata || {};
        const row: Opportunity = {
          symbol,
          // Layer5 websocket payload currently does not include full opportunity fields.
          // Use safe placeholders to avoid UI implying valid trading values.
          expiry:
            metadata?.expiry ||
            incoming?.expiry ||
            "—",
          signal:
            metadata?.signal ||
            incoming?.signal ||
            (incoming?.reason ? "REJECTED" : "WATCH"),
          entry: Number.isFinite(Number(metadata?.entry))
            ? Number(metadata?.entry)
            : 0,
          current: Number.isFinite(Number(metadata?.current))
            ? Number(metadata?.current)
            : 0,
          target: Number.isFinite(Number(metadata?.target))
            ? Number(metadata?.target)
            : 0,
          sl: Number.isFinite(Number(metadata?.sl || metadata?.stoploss))
            ? Number(metadata?.sl || metadata?.stoploss)
            : 0,
          brain_score: Number.isFinite(Number(metadata?.brain_score))
            ? Number(metadata?.brain_score)
            : Number.isFinite(Number(metadata?.score))
              ? Number(metadata?.score)
              : 0,
          winrate: Number.isFinite(Number(metadata?.winrate))
            ? Number(metadata?.winrate)
            : Number.isFinite(Number(metadata?.probability))
              ? Number(metadata?.probability)
              : 0,
          lot_size: Number.isFinite(Number(metadata?.lot_size))
            ? Number(metadata?.lot_size)
            : Number.isFinite(Number(metadata?.contract?.lot_size))
              ? Number(metadata?.contract?.lot_size)
              : 1,
        };

        setOpportunities((prev) => {
          const idx = prev.findIndex(
            (p) => p.symbol === row.symbol && p.expiry === row.expiry,
          );

          if (idx >= 0) {
            const next = prev.slice();
            next[idx] = { ...prev[idx], ...row };
            return next;
          }

          return [row, ...prev].slice(0, 200);
        });

        break;
      }

      default:
        break;
    }

    if (
      eventType === "SCANNER_PROGRESS_EVENT" ||
      eventType === "SCANNER_STAGE_EVENT"
    ) {
      const stage = payload?.stage || payload?.metadata?.stage || "SCANNING";
      latestStageRef.current = String(stage);
    }

    if (eventType === "SCANNER_REJECT_EVENT") {
      const incoming: any = payload;
      const symbol =
        incoming?.symbol || incoming?.metadata?.symbol || "UNKNOWN";
      latestSymbolRef.current = symbol;
      latestStageRef.current = "REJECTED";

      const metadata = incoming?.metadata || {};
      const row: Opportunity = {
        symbol,
        // Layer5 websocket currently does not provide full opportunity fields.
        // Use safe placeholders to avoid UI implying valid values.
        expiry: metadata?.expiry || incoming?.expiry || "—",
        signal: "REJECTED" as any,
        entry: Number.isFinite(Number(metadata?.entry)) ? Number(metadata?.entry) : 0,
        current: Number.isFinite(Number(metadata?.current)) ? Number(metadata?.current) : 0,
        target: Number.isFinite(Number(metadata?.target)) ? Number(metadata?.target) : 0,
        sl: Number.isFinite(Number(metadata?.sl)) ? Number(metadata?.sl) : 0,
        brain_score: Number.isFinite(Number(metadata?.brain_score))
          ? Number(metadata?.brain_score)
          : Number.isFinite(Number(metadata?.score))
            ? Number(metadata?.score)
            : 0,
        winrate: Number.isFinite(Number(metadata?.winrate))
          ? Number(metadata?.winrate)
          : Number.isFinite(Number(metadata?.probability))
            ? Number(metadata?.probability)
            : 0,
        lot_size: Number.isFinite(Number(metadata?.lot_size))
          ? Number(metadata?.lot_size)
          : Number.isFinite(Number(metadata?.contract?.lot_size))
            ? Number(metadata?.contract?.lot_size)
            : 1,
      };

      setOpportunities((prev) => {
        const idx = prev.findIndex(
          (p) => p.symbol === row.symbol && p.expiry === row.expiry,
        );
        if (idx >= 0) {
          const next = prev.slice();
          next[idx] = { ...prev[idx], ...row };
          return next;
        }
        return [row, ...prev].slice(0, 200);
      });
    }
  });

  return (
    <div className="text-slate-700 font-sans">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-bold text-slate-900 uppercase tracking-tight">
          Live Scanner
        </h2>
        <div className="flex gap-3 items-center relative">
          <span className="text-[10px] text-slate-500 font-bold uppercase tracking-widest bg-slate-50 px-3 py-1 rounded border border-slate-200">
            {scannedCount.toLocaleString()} SCANNED
          </span>
          <span className="text-[10px] text-rose-500 font-bold uppercase tracking-widest bg-rose-50 px-3 py-1 rounded border border-rose-100">
            {rejectedCount.toLocaleString()} REJECTED
          </span>
          <span className="text-[10px] text-indigo-500 font-bold uppercase tracking-widest bg-indigo-50 px-3 py-1 rounded border border-indigo-100">
            {watchlistCount.toLocaleString()} WATCHLIST
          </span>
          <span className="text-[10px] text-emerald-500 font-bold uppercase tracking-widest bg-emerald-50 px-3 py-1 rounded border border-emerald-100">
            {tradeableCount.toLocaleString()} TRADEABLE
          </span>
          <span className="text-[10px] text-indigo-500 font-bold uppercase tracking-widest bg-indigo-50 px-3 py-1 rounded border border-indigo-100">
            {maxWinrate}% Max Win Rate
          </span>
          <div className="flex items-center gap-2">
            <div className="h-1.5 w-1.5 bg-emerald-500 rounded-full animate-pulse shadow-[0_0_8px_rgba(16,185,129,0.5)]" />
            <span className="text-[10px] text-emerald-500 font-bold uppercase">
              Streaming Live
            </span>
          </div>
        </div>
      </div>

      {/* Learning Progress Section */}
      <div className="mb-8">
        <div className="flex items-center gap-2 mb-4">
          <Brain size={18} className="text-indigo-500" />
          <h3 className="text-sm font-bold text-slate-800 uppercase tracking-wider">
            AI Learning Progress
          </h3>
          <div className="h-[1px] flex-1 bg-slate-100" />
          <span className="text-[10px] font-mono font-bold text-indigo-500 bg-indigo-50 px-2 py-0.5 rounded border border-indigo-100">
            {learningStats.learning_status}
          </span>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-4">
          <LearningCard
            label="Predictions"
            value={`${learningStats.predictions_collected} / ${learningStats.predictions_required}`}
            subValue={`${learningStats.completion_percent.toFixed(1)}%`}
            icon={Target}
            colorClass="text-indigo-500"
          />
          <LearningCard
            label="Learning %"
            value={`${learningStats.completion_percent.toFixed(1)}%`}
            subValue="MODEL STABILITY"
            icon={Zap}
            colorClass="text-amber-500"
          />
          <LearningCard
            label="Patterns Learned"
            value={learningStats.patterns_learned}
            subValue={`${learningStats.patterns_validated} VALIDATED`}
            icon={Brain}
            colorClass="text-purple-500"
          />
          <LearningCard
            label="Current Accuracy"
            value={
              learningStats.accuracy > 0 ? `${learningStats.accuracy}%` : "N/A"
            }
            subValue="TARGET 90%"
            icon={Trophy}
            colorClass="text-emerald-500"
          />
          <LearningCard
            label="Est. Completion"
            value={`~${learningStats.estimated_days} Days`}
            subValue="TRADING DAYS"
            icon={ShieldCheck}
            colorClass="text-blue-500"
          />
          <LearningCard
            label="Avg. Win Rate"
            value={`${learningStats.accuracy}%`}
            icon={TrendingUp}
            colorClass="text-emerald-500"
          />
        </div>
        <div className="h-1.5 w-full bg-slate-100 rounded-full overflow-hidden border border-slate-200">
          <div
            className="h-full bg-gradient-to-r from-indigo-500 to-emerald-500 transition-all duration-1000"
            style={{ width: `${learningStats.completion_percent}%` }}
          />
        </div>
      </div>

      <div
        className="ag-theme-alpine rounded-lg overflow-hidden border border-slate-200 relative"
        style={{ height: 400, width: "100%" }}
      >
        {/* Market Closed Indicator Overlay */}
        {marketStatus === "CLOSED" && (
          <div className="absolute inset-0 z-50 flex items-center justify-center bg-white/60 backdrop-blur-[2px]">
            <div className="bg-slate-900 text-white px-6 py-3 rounded-lg shadow-2xl font-bold uppercase tracking-widest text-xs border border-slate-700 animate-in fade-in zoom-in duration-300">
              Market is Closed
            </div>
          </div>
        )}
        {opportunities.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full bg-slate-50 space-y-3">
            <div className="flex gap-1.5">
              <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce [animation-delay:-0.3s]" />
              <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce [animation-delay:-0.15s]" />
              <div className="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-bounce" />
            </div>
            <p className="text-[10px] font-mono text-slate-400 uppercase tracking-[0.2em]">
              Scanner Active: Analyzing Option Chains...
            </p>
          </div>
        ) : (
          <DataGrid<Opportunity>
            rowData={opportunities}
            columnDefs={columnDefs}
            gridOptions={{ getRowStyle }}
            animateRows
            getRowId={getRowId}
            onGridReady={(params: GridReadyEvent) =>
              params.api.sizeColumnsToFit()
            }
            rowHeight={35}
            headerHeight={32}
            theme="ag-theme-alpine"
            style={{ height: '100%', width: '100%' }}
          />
        )}
      </div>

      {decisionFunnel && (
        <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Pipeline 1: Discovery */}
          <div className="p-6 bg-slate-50 border border-slate-200 rounded-2xl shadow-sm">
            <div className="flex items-center gap-2 mb-6">
              <Activity size={18} className="text-indigo-400" />
              <h3 className="text-lg font-bold text-slate-900">
                Institutional Discovery Pipeline
              </h3>
            </div>
            <div className="flex flex-col items-center">
              <FunnelItem
                label="Options Scanned"
                value={decisionFunnel.scanned}
              />
              <FunnelItem
                label="Passed Liquidity"
                value={decisionFunnel.passed_liquidity}
              />
              <FunnelItem
                label="Passed Flow Filters"
                value={decisionFunnel.passed_flow_filters}
              />
              <FunnelItem
                label="Passed Regime Filters"
                value={decisionFunnel.passed_regime_filters}
              />
              <FunnelItem
                label="Candidates Identified"
                value={decisionFunnel.passed_risk_filters}
                isLast
              />
            </div>
          </div>

          {/* Pipeline 2: AI Validation & Prediction */}
          <div className="p-6 bg-indigo-50/30 border border-indigo-100 rounded-2xl shadow-sm">
            <div className="flex items-center gap-2 mb-6">
              <Brain size={18} className="text-indigo-500" />
              <h3 className="text-lg font-bold text-slate-900">
                AI Prediction & Learning Pipeline
              </h3>
            </div>
            <div className="flex flex-col items-center">
              <FunnelItem
                label="Captured (Prediction DB)"
                value={decisionFunnel.captured}
              />
              <FunnelItem
                label="Resolved (Outcome Evaluator)"
                value={decisionFunnel.resolved}
              />
              <FunnelItem
                label="Patterns Learned"
                value={learningStats.patterns_learned}
              />
              <FunnelItem label="Adaptive AI Version" value={0.34} isLast />
              <div className="w-full mt-4 p-3 bg-white/50 border border-dashed border-indigo-200 rounded-lg text-center">
                <p className="text-[10px] text-indigo-500 font-bold uppercase tracking-widest">
                  Master Dataset Status
                </p>
                <p className="text-xs text-slate-500 font-medium">
                  {learningStats.predictions_collected} Validated Feature Traces
                  Recorded
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default LiveScanner;
