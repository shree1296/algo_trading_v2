# Backtest Repository Schema
## Purpose
Split logical repository ownership into separate concerns. Avoid a single monolithic repository object by defining distinct schema concepts for backtest metadata and results.
---
## Logical Repository Ownership
### RunMetadata
- `run_id: str`
- `experiment_id: str`
- `strategy_id: str`
- `strategy_version: str`
- `run_config: RunConfig`
- `dataset_version: str`
- `market_snapshot_version: str`
- `option_chain_version: str`
- `corporate_action_version: str`
- `simulation_mode: SimulationMode`
- `status: RunStatus`
- `start_time: datetime`
- `end_time: datetime | None`
- `owner: str`
- `priority: str`
- `tags: list[str]`
- `promotion_status: str`
- `run_parameters: dict[str, Any]`
- `checkpoint_reference: str | None`
- `metadata_version: int`

### ExperimentMetadata
- `experiment_id: str`
- `name: str`
- `description: str`
- `created_by: str`
- `created_at: datetime`
- `status: ExperimentStatus`
- `parameter_space: dict[str, Any]`
- `run_ids: list[str]`
- `objective: str`
- `metric_target: str`
- `promotion_target: str`
- `tags: list[str]`
- `experimental_notes: str | None`
- `metadata_version: int`

### Checkpoint
- `checkpoint_id: str`
- `run_id: str`
- `worker_id: str`
- `created_at: datetime`
- `replay_position: ReplayPosition`
- `execution_state_reference: str`
- `repository_state_reference: str` 
- `storage_location: str`
- `checkpoint_type: str` (`AUTO`, `MANUAL`, `FAILURE_RECOVERY`)
- `is_valid: bool`
- `size_bytes: int`
- `duration_ms: int`
- `metadata: dict[str, Any]`

### TradeLedger
- `trade_id: str`
- `run_id: str`
- `worker_id: str`
- `timestamp: datetime`
- `symbol: str`
- `quantity: float`
- `price: float`
- `side: str`
- `order_type: str`
- `execution_price: float`
- `fill_percentage: float`
- `slippage: float`
- `commission: float`
- `trade_reason: str`
- `strategy_decision_id: str`
- `prediction_id: str | None`
- `position_id: str`
- `status: str`
- `tags: list[str]`
- `explanation_reference: str | None`

### EquityCurve
- `run_id: str`
- `timestamps: list[datetime]`
- `portfolio_values: list[float]`
- `drawdowns: list[float]`
- `peak_values: list[float]`
- `cash_balances: list[float]`
- `position_values: list[float]`
- `reference_currency: str`
- `curve_version: int`
- `metadata: dict[str, Any]`

### PerformanceMetrics
- `run_id: str`
- `cumulative_return: float`
- `annualized_return: float`
- `sharpe_ratio: float`
- `sortino_ratio: float`
- `volatility: float`
- `max_drawdown: float`
- `calmar_ratio: float`
- `hit_rate: float`
- `return_per_trade: float`
- `trade_count: int`
- `winning_trade_count: int`
- `losing_trade_count: int`
- `metrics_version: int`
- `metadata: dict[str, Any]`

### RiskMetrics
- `run_id: str`
- `value_at_risk: float`
- `expected_shortfall: float`
- `beta: float | None`
- `drawdown_duration: int`
- `risk_of_ruin: float`
- `exposure_percentile: float`
- `position_leverage: float`
- `stress_loss: float`
- `worst_case_loss: float`
- `metrics_version: int`
- `metadata: dict[str, Any]`

### ReplayPosition
- `run_id: str`
- `worker_id: str`
- `timestamp: datetime`
- `symbol_positions: dict[str, ExternalReplayPosition]`
- `asset_class: str`
- `expiry: str | None`
- `last_event_id: str | None`
- `checkpoint_id: str | None`
- `metadata: dict[str, Any]`

### PromotionHistory
- `promotion_id: str`
- `run_id: str`
- `strategy_id: str`
- `strategy_version: str`
- `promoted_at: datetime`
- `promoted_by: str`
- `promotion_reason: str`
- `performance_snapshot: PerformanceMetrics`
- `risk_snapshot: RiskMetrics`
- `explainability_reference: str | None`
- `status: str`
- `metadata_version: int`

## Ownership Rules
- `RunMetadata` is authoritative for run configuration, lifecycle, and reproducibility.
- `ExperimentMetadata` is authoritative for experiment grouping, objectives, and parameter sweeps.
- `Checkpoint` owns resume and failure recovery state.
- `TradeLedger` owns every simulated trade record and execution detail.
- `EquityCurve` owns the time series of portfolio value and drawdowns.
- `PerformanceMetrics` owns computed performance summaries.
- `RiskMetrics` owns risk summaries and stress-test outcomes.
- `ReplayPosition` owns the exact replay cursor and feed state for worker resume.
- `PromotionHistory` owns all promotion decisions and audit trail entries.

## Notes
- The repository schema is intentionally split along logical concerns to support clear ownership, auditability, and stable projection reads.
- No single large repository object should own both detailed trade data and experiment metadata in an undifferentiated structure.
- Projections may combine these schema objects, but only after authoritative owners publish computed state.
---
