# Portfolio & Performance Page — Runtime Ownership Matrix

## Principle

Every displayed value has ONE and ONLY ONE backend owner. The frontend is PURE PRESENTATION. The backend is the SINGLE SOURCE OF TRUTH.

---

## EventBus Ownership

| Event Type | Producer | Subscriber | Purpose |
|------------|----------|------------|---------|
| `PORTFOLIO_SUMMARY_EVENT` | PortfolioManager / BrokerAccountService | `PortfolioService` | Portfolio value, PnL, margin, risk utilization |
| `POSITION_OPENED_EVENT` | ExecutionManager | `PortfolioService` | New position projected into read-model |
| `POSITION_CLOSED_EVENT` | ExecutionManager | `PortfolioService` | Remove position from read-model |
| `ORDER_FILLED_EVENT` | ExecutionManager | `PortfolioService` | Position state update |
| `TRADE_EXECUTED_EVENT` | OutcomeRuntime | `PortfolioService` | Trade outcome for closed trades |
| `OUTCOME_RESOLVED_EVENT` | OutcomeManager | `PortfolioService` | Resolved outcome for performance metrics |
| `CORRELATION_UPDATED_EVENT` | PortfolioEngine / CorrelationEngine | `PortfolioService` | Portfolio correlation risk |
| `EXPOSURE_UPDATED_EVENT` | PortfolioEngine / ExposureEngine | `PortfolioService` | Portfolio exposure risk |
| `SECTOR_RISK_EVENT` | PortfolioEngine / SectorRiskEngine | `PortfolioService` | Sector concentration risk |
| `INDEX_RISK_EVENT` | PortfolioEngine / IndexRiskEngine | `PortfolioService` | Index-level risk |
| `MARKET_OPEN` | Session lifecycle | `PortfolioService` | Clear stale projections, start fresh session |
| `MARKET_CLOSE` | Session lifecycle | `PortfolioService` | Clear stale projections |

---

## Service Ownership

| Service | Layer | Responsibility | Owner Of |
|---------|-------|----------------|----------|
| `PortfolioService` | Services | Read-model projection, EventBus subscriber, engine delegation | Portfolio KPIs, Open Positions, Closed Trades, Capital, Drawdown, Performance, Risk, AI Insights (composition) |
| `PerformanceEngine` | Layer 11 Analytics | All performance calculations | Win Rate, Profit Factor, Expectancy, Avg Win/Loss, Sharpe, Sortino, Calmar, Recovery Factor, P/L analytics, Drawdown, Equity Curve |
| `CapitalEngine` | Layer 19 Capital | Capital allocation, sizing, budget | Available Capital, Used Margin, Reserved Margin, Sector/Strategy/Instrument Allocation |
| `PortfolioEngine` | Layer 18 Portfolio | Portfolio analysis (composite) | Correlation, Exposure, Concentration, Diversification, Portfolio Heat |
| `CorrelationEngine` | Layer 18 Portfolio | Correlation risk | Correlation matrix, concentration risk |
| `ExposureEngine` | Layer 18 Portfolio | Exposure risk | Delta/Gamma/Theta/Vega exposure |
| `SectorRiskEngine` | Layer 18 Portfolio | Sector concentration | Sector allocation percentage |
| `IndexRiskEngine` | Layer 18 Portfolio | Index-level risk | Index correlation risk |
| `PortfolioProbability` | Layer 18 Portfolio | Portfolio win probability | Confidence score, portfolio risk score |
| `HedgeRecommender` | Layer 18 Portfolio | Hedge recommendations | Suggested hedge strategy |
| `PortfolioSummary` | Layer 18 Portfolio | Portfolio summary text | Summarized analysis |
| `ExecutionManager` | Layer 9 Execution | Broker position management | Open positions, broker positions |
| `OutcomeManager` | Layer 10 Outcomes | Trade outcome management | Closed trades, trade history |
| `BrokerAccountService` | Services | Broker account data | Portfolio value, margins, PnL, funds |

---

## Widget-to-Owner Mapping

| Widget | Owner | Engine | EventBus Event |
|--------|-------|--------|----------------|
| **Portfolio KPI Strip** | | | |
| `portfolioValue` | `PortfolioService` | `BrokerAccountService` | `PORTFOLIO_SUMMARY_EVENT` |
| `todayPnl` | `PortfolioService` | `BrokerAccountService` | `PORTFOLIO_SUMMARY_EVENT` |
| `availableCapital` | `PortfolioService` | `CapitalEngine` | `CAPITAL_ALLOCATED_EVENT` |
| `usedMargin` | `PortfolioService` | `CapitalEngine` | `CAPITAL_ALLOCATED_EVENT` |
| `riskUtilization` | `PortfolioService` | `RiskEngine` | `RISK_ENGINE_INVOKED` |
| `winRate` | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| `profitFactor` | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| `openPositions` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `weeklyPnl` | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| `monthlyPnl` | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| **Open Positions** | | | |
| `symbol` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `instrument` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `direction` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `quantity` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `averageEntry` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `currentPrice` | `PortfolioService` | `Market Feed` | `TICK_UPDATE_EVENT` |
| `unrealizedPnl` | `PortfolioService` | `ExecutionManager` | `PORTFOLIO_SUMMARY_EVENT` |
| `todayPnl` | `PortfolioService` | `ExecutionManager` | `PORTFOLIO_SUMMARY_EVENT` |
| `target` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `stop` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `holdingTime` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `risk` | `RiskEngine` | `RiskEngine` | `RISK_ENGINE_INVOKED` |
| `status` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| `entryTime` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| **Portfolio Summary** | | | |
| `portfolioValue` | `PortfolioService` | `BrokerAccountService` | `PORTFOLIO_SUMMARY_EVENT` |
| `availableCapital` | `CapitalEngine` | `CapitalEngine` | `CAPITAL_ALLOCATED_EVENT` |
| `usedMargin` | `CapitalEngine` | `CapitalEngine` | `CAPITAL_ALLOCATED_EVENT` |
| `exposure` | `PortfolioService` | `PortfolioEngine` | `PORTFOLIO_SUMMARY_EVENT` |
| `winRate` | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| `profitFactor` | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| `todayPnl` | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| `openPositions` | `PortfolioService` | `ExecutionManager` | `POSITION_OPENED_EVENT` |
| **Closed Trades** | | | |
| All fields | `PortfolioService` | `OutcomeManager` | `OUTCOME_RESOLVED_EVENT` |
| **P/L Analytics** | | | |
| All fields | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| **Capital Allocation** | | | |
| `totalCapital` | `CapitalEngine` | `CapitalEngine` | `CAPITAL_ALLOCATED_EVENT` |
| `availableCapital` | `CapitalEngine` | `CapitalEngine` | `CAPITAL_ALLOCATED_EVENT` |
| `usedMargin` | `CapitalEngine` | `CapitalEngine` | `CAPITAL_ALLOCATED_EVENT` |
| `reservedMargin` | `PortfolioService` | `BrokerAccountService` | `PORTFOLIO_SUMMARY_EVENT` |
| `cash` | `PortfolioService` | `BrokerAccountService` | `PORTFOLIO_SUMMARY_EVENT` |
| `openRisk` | `PortfolioService` | `BrokerAccountService` | `PORTFOLIO_SUMMARY_EVENT` |
| `sectorAllocation` | `SectorRiskEngine` | `SectorRiskEngine` | `SECTOR_RISK_EVENT` |
| `strategyAllocation` | `PortfolioService` | `OutcomeManager` | (outcome events) |
| `instrumentAllocation` | `ExposureEngine` | `ExposureEngine` | `EXPOSURE_UPDATED_EVENT` |
| **Drawdown** | | | |
| All fields | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| **Performance Metrics** | | | |
| All fields | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| **Equity Curve** | | | |
| All fields | `PerformanceEngine` | `PerformanceEngine` | (outcome events) |
| **Risk Summary** | | | |
| `portfolioHeat` | `RiskEngine` | `RiskEngine` | `RISK_ENGINE_INVOKED` |
| `netDelta` | `ExposureEngine` | `ExposureEngine` | `EXPOSURE_UPDATED_EVENT` |
| `netGamma` | `SectorRiskEngine` | `SectorRiskEngine` | `SECTOR_RISK_EVENT` |
| `netTheta` | `RiskEngine` | `RiskEngine` | `RISK_ENGINE_INVOKED` |
| `netVega` | `RiskEngine` | `RiskEngine` | `RISK_ENGINE_INVOKED` |
| `exposure` | `RiskEngine` | `RiskEngine` | `RISK_ENGINE_INVOKED` |
| `correlation` | `RiskEngine` | `RiskEngine` | `RISK_ENGINE_INVOKED` |
| `diversification` | `PortfolioManager` | `PortfolioManager` | `PORTFOLIO_SUMMARY_EVENT` |
| `concentrationRisk` | `CorrelationEngine` | `CorrelationEngine` | `CORRELATION_UPDATED_EVENT` |
| **AI Portfolio Insights** | | | |
| `bias` | `PortfolioService` | `PortfolioEngine` | `PORTFOLIO_UPDATED_EVENT` |
| `summary` | `PortfolioService` | `PortfolioEngine` | `PORTFOLIO_UPDATED_EVENT` |
| `recommendation` | `PortfolioService` | `PortfolioEngine` | `PORTFOLIO_UPDATED_EVENT` |
| `confidence` | `PortfolioService` | `PortfolioEngine` | `PORTFOLIO_UPDATED_EVENT` |
| `factors` | `PortfolioService` | `PortfolioEngine` | `PORTFOLIO_UPDATED_EVENT` |

---

## Layer Ownership

| Layer | Engine/Service | Portfolio Responsibility |
|-------|---------------|------------------------|
| Layer 9 Execution | `ExecutionManager` | Open positions, broker orders |
| Layer 10 Outcomes | `OutcomeManager` | Closed trades, trade history |
| Layer 11 Analytics | `PerformanceEngine` | P/L, drawdown, equity curve, statistics |
| Layer 18 Portfolio | `PortfolioEngine` (composite) | Risk, greeks, exposure, correlation, diversification |
| Layer 19 Capital | `CapitalEngine` | Capital allocation, sizing, budget |
| Layer 16 Explainability | `ExplainabilityEngine` | (Future) AI insights reasoning |
| Services | `PortfolioService` | Read-model projection, EventBus subscriber |
| Services | `BrokerAccountService` | Broker account / funds data |

## Pipeline Ownership

```
Zerodha
  ↓
Broker Positions / Orders / Funds
  ↓
ExecutionManager (Layer 9) — open positions, orders
  ↓
PositionManager (Layer 9) — position state
  ↓
PortfolioEngine (Layer 18) — risk, exposure, correlation, concentration
  ↓
CapitalEngine (Layer 19) — allocation, sizing, budget
  ↓
OutcomeManager (Layer 10) — closed trades, outcomes
  ↓
PerformanceEngine (Layer 11) — P/L, drawdown, equity curve, statistics
  ↓
PortfolioService (Services) — read-model projection
  ↓
portfolio_router (API) — thin passthrough
  ↓
portfolio_mapper — DTO translation
  ↓
Frontend hooks — 5s polling
  ↓
Portfolio Page — pure presentation
```

## Single Ownership Guarantee

Each metric is owned by exactly one engine. The `PortfolioService` composes engine outputs but never computes any metric itself. The `portfolio_mapper` translates field names but never computes. The `portfolio_router` dispatches to the service but never computes. The frontend renders but never computes.

**No metric has multiple owners. No metric is derived in the frontend. No metric is hardcoded.**
