import React from "react";
import { useMarketRegime, useCurrentDecision } from "./useTradingObjective";
import { WidgetState } from "../shared/WidgetState";
import { formatText } from "../shared/format";

/**
 * LeftContextPanel — trading context (mode, regime, volatility, risk).
 * Driven by /api/v1/market/regime and /api/v1/current-decision.
 */
export function LeftContextPanel() {
  const regime = useMarketRegime();
  const decision = useCurrentDecision();

  const tradingMode = decision.data?.status ?? null;
  const marketRegime = regime.data?.regime ?? regime.data?.regimeName ?? null;
  const volatility = regime.data?.volatility ?? null;
  const riskAppetite = regime.data?.riskAppetite ?? null;

  const rows = [
    {
      id: "ctx-mode",
      label: "TRADING MODE",
      content: (
        <span className="flex items-center gap-2">
          <span className="live-badge text-2xs py-0.5">{formatText(tradingMode)}</span>
          <span className="text-muted-foreground text-xs font-mono">
            ({formatText(decision.data?.state)})
          </span>
        </span>
      ),
    },
    {
      id: "ctx-regime",
      label: "MARKET REGIME",
      content: (
        <span className="text-primary text-xs font-700 tracking-wide">
          {formatText(marketRegime)}
        </span>
      ),
    },
    {
      id: "ctx-vol",
      label: "VOLATILITY REGIME",
      content: (
        <span className="text-yellow-custom text-xs font-700 tracking-wide">
          {formatText(volatility)}
        </span>
      ),
    },
    {
      id: "ctx-risk",
      label: "RISK APPETITE",
      content: (
        <span className="text-orange-accent text-xs font-700 tracking-wide">
          {formatText(riskAppetite)}
        </span>
      ),
    },
  ];

  const hasData = !!regime.data || !!decision.data;

  return (
    <div className="px-3 py-1.5 space-y-1">
      <WidgetState
        loading={regime.isLoading && decision.isLoading}
        error={regime.error || decision.error || null}
        hasData={hasData}
      >
        {rows.map((row) => (
          <div key={row.id} className="flex flex-col gap-0">
            <span className="text-2xs text-muted-foreground tracking-widest uppercase font-600 leading-tight">
              {row.label}
            </span>
            <div>{row.content}</div>
          </div>
        ))}
      </WidgetState>
    </div>
  );
}

export default LeftContextPanel;
