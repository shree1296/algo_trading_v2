# Enterprise Startup Report

- Status: READY
- Timestamp: 2026-08-21 14:58:07

## Initialization order

- Environment validation
- Configuration loading
- Dependency injection initialization
- Repository initialization
- Lifecycle initialization
- Event Bus initialization
- Scheduler initialization
- Layer registration
- Runtime validation
- FastAPI startup
- WebSocket startup
- Frontend launch
- Health validation
- Startup summary

## Startup timings

- lifecycle_ready_seconds: 10.094
- health_check_seconds: 10.094
- startup_complete_seconds: 27.14
- server_thread_started: True

## Registered services

- _layer10_initialized
- _layer11_initialized
- _layer12_initialized
- _layer13_initialized
- _layer14_initialized
- _layer15_initialized
- _layer16_initialized
- _layer17_initialized
- _layer18_initialized
- _layer19_initialized
- _layer1_initialized
- _layer20_initialized
- _layer21_initialized
- _layer22_initialized
- _layer23_initialized
- _layer2_initialized
- _layer3_initialized
- _layer4_initialized
- _layer5_initialized
- _layer5_staged
- _layer6_staged
- _layer7_staged
- _layer8_initialized
- _layer8_staged
- _layer9_staged
- accuracy_engine
- adaptive_learning
- analytics_manager
- analytics_registry
- analytics_repository
- analytics_service
- approval_engine
- audit_tracker
- bot_log_service
- breadth_runtime
- broker_router
- broker_status_service
- calibration_engine
- candidate_ranker
- capital_allocator
- capital_engine
- capital_manager
- capital_registry
- capital_repository
- capital_summary
- capital_validator
- chain_builder
- client_websocket
- composite_runtime
- confidence_engine
- confidence_explainer
- confirmation_engine
- correlation_engine
- current_decision_service
- dashboard_header_service
- decision_summary
- entry_signal
- ev_engine
- ev_repository
- event_bus
- execution_engine
- execution_manager
- execution_monitor
- execution_registry
- execution_runtime
- exit_signal
- expiry_manager
- explainability_engine
- explanation_manager
- explanation_registry
- explanation_repository
- exposure_engine
- feature_attribution
- feature_engine
- feature_importance
- feature_manager
- feature_service
- governance_manager
- governance_registry
- governance_repository
- governance_runtime
- greeks_engine
- health_manager
- heartbeat
- heatmap_runtime
- hedge_recommender
- index_risk_engine
- industry_ranking_runtime
- insights_runtime
- intraday_runtime
- iv_engine
- kelly_optimizer
- learning_dataset_builder
- learning_manager
- learning_registry
- learning_repository
- learning_runtime
- learning_service
- library_manager
- library_registry
- library_runtime
- live_quotes
- market_behavior
- market_cache
- market_commentary_runtime
- market_context
- market_feed
- market_leaders_runtime
- market_memory_engine
- market_memory_manager
- market_memory_registry
- market_memory_repository
- market_memory_runtime
- market_memory_validator
- market_snapshot_service
- market_state
- market_state_lock
- market_status_service
- max_pain_engine
- model_registry
- model_version_manager
- money_flow_runtime
- monitoring_engine
- monitoring_manager
- monitoring_repository
- monitoring_runtime
- oi_buildup_engine
- opportunities_service
- opportunity_allocator
- option_chain_manager
- option_chain_service
- order_builder
- order_manager
- order_validator
- outcome_evaluator
- outcome_manager
- outcome_registry
- outcome_repository
- outcome_runtime
- outcome_tracker
- pattern_discovery
- pattern_library
- pattern_manager
- pattern_registry
- pattern_repository
- pattern_versioning
- pcr_engine
- portfolio_engine
- portfolio_manager
- portfolio_probability
- portfolio_registry
- portfolio_repository
- portfolio_runtime
- portfolio_service
- portfolio_validator
- position_manager
- prediction_lifecycle_manager
- prediction_repository
- prediction_trace
- prediction_tracker
- probability_engine
- probability_manager
- probability_registry
- probability_runtime
- production_repository
- promotion_engine
- promotion_manager
- promotion_runtime
- promotion_validator
- regime_runtime
- relative_strength_runtime
- research_engine
- research_manager
- research_registry
- research_repository
- research_runtime
- risk_engine
- risk_filter
- risk_manager
- risk_validator
- rollback_manager
- runtime_manager
- runtime_state
- scanner_budget
- scanner_enhancer
- scanner_manager
- scanner_metrics
- scanner_registry
- scanner_runtime
- scheduler
- scheduler_runtime
- scoring_engine
- sector_risk_engine
- sector_rotation_runtime
- service_monitor
- shadow_dashboard_service
- shadow_report_generator
- shutdown_pipeline
- signal_engine
- signal_manager
- signal_registry
- signal_runtime
- slippage_engine
- startup_pipeline
- statistics_engine
- stop_loss_engine
- storage_lifecycle_manager
- strategy_engine
- strategy_manager
- strategy_registry
- strategy_repository
- strategy_selector
- strategy_validator
- strategy_weights
- strike_selector
- subscription_manager
- threshold_optimizer
- trailing_stop
- weight_optimizer

## Registered layers

- Layer0
- Layer1 ClientWebsocket
- Layer1 EventBus
- Layer1 MarketCache
- Layer1 MarketFeed
- Layer1 MarketSnapshotService
- Layer1 MarketStatusService
- Layer1 SubscriptionManager
- Layer10
- Layer10 learning_dataset_builder
- Layer10 outcome_evaluator
- Layer10 outcome_manager
- Layer10 outcome_registry
- Layer10 outcome_repository
- Layer10 outcome_runtime
- Layer10 outcome_tracker
- Layer10 prediction_lifecycle_manager
- Layer10 prediction_repository
- Layer10 prediction_tracker
- Layer10 shadow_report_generator
- Layer11
- Layer11 accuracy_engine
- Layer11 analytics_manager
- Layer11 analytics_registry
- Layer11 analytics_repository
- Layer11 calibration_engine
- Layer11 scanner_metrics
- Layer11 statistics_engine
- Layer12
- Layer12 feature_importance
- Layer12 market_behavior
- Layer12 pattern_discovery
- Layer12 pattern_manager
- Layer12 pattern_registry
- Layer12 pattern_repository
- Layer13
- Layer13 library_manager
- Layer13 library_registry
- Layer13 library_runtime
- Layer13 pattern_library
- Layer13 pattern_repository
- Layer13 pattern_versioning
- Layer14
- Layer14 adaptive_learning
- Layer14 learning_manager
- Layer14 learning_registry
- Layer14 learning_repository
- Layer14 learning_runtime
- Layer14 model_version_manager
- Layer14 threshold_optimizer
- Layer14 weight_optimizer
- Layer15
- Layer15 approval_engine
- Layer15 audit_tracker
- Layer15 governance_manager
- Layer15 governance_registry
- Layer15 governance_repository
- Layer15 governance_runtime
- Layer15 model_registry
- Layer15 rollback_manager
- Layer16
- Layer16 confidence_explainer
- Layer16 decision_summary
- Layer16 explainability_engine
- Layer16 explanation_manager
- Layer16 explanation_registry
- Layer16 explanation_repository
- Layer16 feature_attribution
- Layer16 prediction_trace
- Layer17
- Layer17 market_context
- Layer17 strategy_engine
- Layer17 strategy_manager
- Layer17 strategy_registry
- Layer17 strategy_repository
- Layer17 strategy_selector
- Layer17 strategy_validator
- Layer17 strategy_weights
- Layer18
- Layer18 correlation_engine
- Layer18 exposure_engine
- Layer18 hedge_recommender
- Layer18 index_risk_engine
- Layer18 portfolio_engine
- Layer18 portfolio_manager
- Layer18 portfolio_probability
- Layer18 portfolio_registry
- Layer18 portfolio_repository
- Layer18 portfolio_runtime
- Layer18 portfolio_validator
- Layer18 sector_risk_engine
- Layer19
- Layer19 capital_allocator
- Layer19 capital_engine
- Layer19 capital_manager
- Layer19 capital_registry
- Layer19 capital_repository
- Layer19 capital_summary
- Layer19 capital_validator
- Layer19 kelly_optimizer
- Layer19 opportunity_allocator
- Layer19 scanner_budget
- Layer2 Heartbeat
- Layer2 RuntimeManager
- Layer2 RuntimeState
- Layer2 Scheduler
- Layer2 SchedulerRuntime
- Layer2 ServiceMonitor
- Layer20
- Layer20 market_memory_engine
- Layer20 market_memory_manager
- Layer20 market_memory_registry
- Layer20 market_memory_repository
- Layer20 market_memory_runtime
- Layer20 market_memory_validator
- Layer21
- Layer21 research_engine
- Layer21 research_manager
- Layer21 research_registry
- Layer21 research_repository
- Layer21 research_runtime
- Layer22
- Layer23
- Layer3
- Layer3 analytics_service
- Layer3 chain_builder
- Layer3 expiry_manager
- Layer3 greeks_engine
- Layer3 insights_runtime
- Layer3 intraday_runtime
- Layer3 iv_engine
- Layer3 max_pain_engine
- Layer3 oi_buildup_engine
- Layer3 option_chain_manager
- Layer3 pcr_engine
- Layer3 strike_selector
- Layer4
- Layer4 feature_engine
- Layer4 feature_manager
- Layer4 feature_service
- Layer5
- Layer5 candidate_ranker
- Layer5 scanner_enhancer
- Layer5 scanner_registry
- Layer6
- Layer7
- Layer8
- Layer9

## Scheduler jobs

- market_open
- prediction_cycle
- option_chain_refresh
- feature_refresh
- scanner_cycle
- probability_cycle
- signal_cycle
- risk_cycle
- execution_cycle
- portfolio_refresh
- capital_refresh
- monitoring_refresh
- market_snapshot
- market_close
- end_of_day
- cleanup_stale_quotes

## Event Bus subscribers

- TICK_UPDATE_EVENT
- OPTION_CHAIN_UPDATED_EVENT
- REGIME_UPDATED_EVENT
- FEATURE_VECTOR_UPDATED_EVENT
- SCANNER_CANDIDATE_EVENT
- PROBABILITY_UPDATED_EVENT
- SIGNAL_GENERATED_EVENT
- RISK_APPROVED_EVENT
- ORDER_FILLED_EVENT
- ORDER_REJECTED_EVENT
- ORDER_CANCELLED_EVENT
- POSITION_OPENED_EVENT
- TRADE_EXECUTED_EVENT
- POSITION_CLOSED_EVENT
- PREDICTION_EVALUATED_EVENT
- PredictionEvaluatedEvent
- ANALYTICS_UPDATED_EVENT
- PATTERN_LIBRARY_UPDATED_EVENT
- MODEL_UPDATED_EVENT
- RESEARCH_COMPLETED_EVENT
- SYSTEM_HEARTBEAT_EVENT
- MODEL_PROMOTED_EVENT
- MODEL_ROLLBACK_EVENT
- PORTFOLIO_SUMMARY_EVENT
- CAPITAL_SUMMARY_EVENT
- MARKET_MEMORY_SUMMARY_EVENT
- MARKET_CONNECTED
- WEBSOCKET_CONNECTED
- MARKET_OPEN
- MARKET_CLOSE
- SCANNER_PROGRESS_EVENT
- SCANNER_STAGE_EVENT
- SCANNER_REJECT_EVENT
- PROBABILITY_ENGINE_FAILED
- RISK_ENGINE_INVOKED
- RISK_BLOCKED_EVENT
- AUTO_TRADING_APPROVED_EVENT
- AUTO_TRADING_BLOCKED_EVENT
- ORDER_BUILD_STARTED
- ORDER_VALIDATED
- ORDER_SUBMITTED
- ORDER_REJECTED
- EXECUTION_CREATED_EVENT
- ORDER_EXECUTED_EVENT
- POSITION_OPENED
- POSITION_CLOSED
- TRADE_RECORDED
- EDGE_RECALCULATED
- ADAPTIVE_FILTER_PASS
- ADAPTIVE_FILTER_FAIL
- SCAN_STARTED
- LIQUIDITY_APPROVED_EVENT
- LIQUIDITY_REJECTED_EVENT
- CAPITAL_ALLOCATED_EVENT
- CAPITAL_REJECTED_EVENT
- OUTCOME_RESOLVED_EVENT
- CORRELATION_UPDATED_EVENT
- EXPOSURE_UPDATED_EVENT
- SECTOR_RISK_EVENT
- INDEX_RISK_EVENT
- BREADTH_UPDATED_EVENT
- MONEY_FLOW_UPDATED_EVENT
- MARKET_COMPOSITE_UPDATED_EVENT
- SECTOR_ROTATION_UPDATED_EVENT
- RELATIVE_STRENGTH_UPDATED_EVENT
- INDUSTRY_RANKING_UPDATED_EVENT
- MARKET_LEADERS_UPDATED_EVENT
- HEATMAP_UPDATED_EVENT
- MARKET_COMMENTARY_UPDATED_EVENT

## Repositories

- analytics_repository
- capital_repository
- ev_repository
- explanation_repository
- governance_repository
- learning_repository
- market_memory_repository
- monitoring_repository
- outcome_repository
- pattern_repository
- portfolio_repository
- prediction_repository
- production_repository
- research_repository
- strategy_repository

## Health status

{
  "status": "FAIL",
  "components": {
    "Layer0": {
      "status": "READY",
      "initialized": true
    },
    "Layer1 MarketFeed": "READY",
    "Layer1 MarketCache": "READY",
    "Layer1 SubscriptionManager": "READY",
    "Layer1 EventBus": {
      "status": "RUNNING",
      "loop": "ProactorEventLoop"
    },
    "Layer1 ClientWebsocket": "READY",
    "Layer1 MarketStatusService": "READY",
    "Layer1 MarketSnapshotService": "READY",
    "Layer2 RuntimeManager": "READY",
    "Layer2 Scheduler": "READY",
    "Layer2 Heartbeat": "READY",
    "Layer2 ServiceMonitor": "READY",
    "Layer3": {
      "status": "NOT_STARTED"
    },
    "Layer4": {
      "status": "NOT_STARTED"
    },
    "Layer5": {
      "status": "NOT_STARTED"
    },
    "Layer6": {
      "status": "NOT_STARTED"
    },
    "Layer7": {
      "status": "NOT_STARTED"
    },
    "Layer8": {
      "status": "NOT_STARTED"
    },
    "Layer9": {
      "status": "NOT_STARTED"
    },
    "Layer10": {
      "status": "NOT_STARTED"
    },
    "Layer11": {
      "status": "NOT_STARTED"
    },
    "Layer12": {
      "status": "NOT_STARTED"
    },
    "Layer13": {
      "status": "NOT_STARTED"
    },
    "Layer14": {
      "status": "NOT_STARTED"
    },
    "Layer15": {
      "status": "NOT_STARTED"
    },
    "Layer16": {
      "status": "NOT_STARTED"
    },
    "Layer17": {
      "status": "NOT_STARTED"
    },
    "Layer18": {
      "status": "NOT_STARTED"
    },
    "Layer19": {
      "status": "NOT_STARTED"
    },
    "Layer20": {
      "status": "NOT_STARTED"
    },
    "Layer21": {
      "status": "NOT_STARTED"
    },
    "Layer22": {
      "status": "NOT_STARTED"
    },
    "Layer23": {
      "status": "NOT_STARTED"
    },
    "Layer2 RuntimeState": "READY",
    "Layer2 SchedulerRuntime": "READY",
    "Layer3 option_chain_manager": "READY",
    "Layer3 chain_builder": "READY",
    "Layer3 expiry_manager": "READY",
    "Layer3 strike_selector": "READY",
    "Layer3 analytics_service": "READY",
    "Layer3 pcr_engine": "READY",
    "Layer3 max_pain_engine": "READY",
    "Layer3 oi_buildup_engine": "READY",
    "Layer3 iv_engine": "READY",
    "Layer3 greeks_engine": "READY",
    "Layer3 intraday_runtime": "READY",
    "Layer3 insights_runtime": "READY",
    "Layer4 feature_engine": "READY",
    "Layer4 feature_service": "READY",
    "Layer4 feature_manager": "READY",
    "Layer5 scanner_registry": "READY",
    "Layer5 candidate_ranker": "READY",
    "Layer5 scanner_enhancer": "READY",
    "Layer10 outcome_tracker": "READY",
    "Layer10 prediction_tracker": "READY",
    "Layer10 outcome_evaluator": "READY",
    "Layer10 learning_dataset_builder": "READY",
    "Layer10 outcome_manager": "READY",
    "Layer10 outcome_runtime": "READY",
    "Layer10 outcome_registry": "READY",
    "Layer10 outcome_repository": "READY",
    "Layer10 prediction_repository": "READY",
    "Layer10 prediction_lifecycle_manager": "READY",
    "Layer10 shadow_report_generator": "READY",
    "Layer11 analytics_registry": "READY",
    "Layer11 accuracy_engine": "READY",
    "Layer11 calibration_engine": "READY",
    "Layer11 scanner_metrics": "READY",
    "Layer11 statistics_engine": "READY",
    "Layer11 analytics_manager": "READY",
    "Layer11 analytics_repository": "READY",
    "Layer12 pattern_registry": "READY",
    "Layer12 pattern_repository": "READY",
    "Layer12 pattern_manager": "READY",
    "Layer12 pattern_discovery": "READY",
    "Layer12 feature_importance": "READY",
    "Layer12 market_behavior": "READY",
    "Layer13 pattern_repository": "READY",
    "Layer13 pattern_library": "READY",
    "Layer13 pattern_versioning": "READY",
    "Layer13 library_registry": "READY",
    "Layer13 library_manager": "READY",
    "Layer13 library_runtime": "READY",
    "Layer14 learning_repository": "READY",
    "Layer14 weight_optimizer": "READY",
    "Layer14 threshold_optimizer": "READY",
    "Layer14 model_version_manager": "READY",
    "Layer14 adaptive_learning": "READY",
    "Layer14 learning_manager": "READY",
    "Layer14 learning_registry": "READY",
    "Layer14 learning_runtime": "READY",
    "Layer15 governance_repository": "READY",
    "Layer15 model_registry": "READY",
    "Layer15 audit_tracker": "READY",
    "Layer15 rollback_manager": "READY",
    "Layer15 approval_engine": "READY",
    "Layer15 governance_manager": "READY",
    "Layer15 governance_registry": "READY",
    "Layer15 governance_runtime": "READY",
    "Layer16 explanation_repository": "READY",
    "Layer16 feature_attribution": "READY",
    "Layer16 confidence_explainer": "READY",
    "Layer16 prediction_trace": "READY",
    "Layer16 decision_summary": "READY",
    "Layer16 explainability_engine": "READY",
    "Layer16 explanation_manager": "READY",
    "Layer16 explanation_registry": "READY",
    "Layer17 strategy_repository": "READY",
    "Layer17 market_context": "READY",
    "Layer17 strategy_selector": "READY",
    "Layer17 strategy_weights": "READY",
    "Layer17 strategy_validator": "READY",
    "Layer17 strategy_engine": "READY",
    "Layer17 strategy_manager": "READY",
    "Layer17 strategy_registry": "READY",
    "Layer18 portfolio_repository": "READY",
    "Layer18 correlation_engine": "READY",
    "Layer18 exposure_engine": "READY",
    "Layer18 sector_risk_engine": "READY",
    "Layer18 index_risk_engine": "READY",
    "Layer18 hedge_recommender": "READY",
    "Layer18 portfolio_probability": "READY",
    "Layer18 portfolio_validator": "READY",
    "Layer18 portfolio_engine": "READY",
    "Layer18 portfolio_manager": "READY",
    "Layer18 portfolio_registry": "READY",
    "Layer18 portfolio_runtime": "READY",
    "Layer19 capital_repository": "READY",
    "Layer19 capital_allocator": "READY",
    "Layer19 kelly_optimizer": "READY",
    "Layer19 scanner_budget": "READY",
    "Layer19 opportunity_allocator": "READY",
    "Layer19 capital_summary": "READY",
    "Layer19 capital_validator": "READY",
    "Layer19 capital_engine": "READY",
    "Layer19 capital_manager": "READY",
    "Layer19 capital_registry": "READY",
    "Layer20 market_memory_repository": "READY",
    "Layer20 market_memory_validator": "READY",
    "Layer20 market_memory_engine": "READY",
    "Layer20 market_memory_manager": "READY",
    "Layer20 market_memory_registry": "READY",
    "Layer20 market_memory_runtime": "READY",
    "Layer21 research_repository": "READY",
    "Layer21 research_engine": "READY",
    "Layer21 research_manager": "READY",
    "Layer21 research_runtime": "READY",
    "Layer21 research_registry": "READY"
  }
}

## Frontend status

{
  "status": "READY",
  "reason": "Frontend started successfully",
  "url": "http://127.0.0.1:5173",
  "process": null,
  "process_pid": 11652
}

## Route checks

- /docs: FAILED (None)
- /openapi.json: FAILED (None)
- /health: FAILED (None)
- /api/v1/system/health: FAILED (None)
- /api/v1/shadow/dashboard: FAILED (404)

## FastAPI routes

- /openapi.json: GET
- /docs: GET
- /docs/oauth2-redirect: GET
- /redoc: GET
- /health: GET
- /health/layer1/market: GET
- /: GET
- /api/v1/system/health: GET
- /api/v1/market/feed-health: GET
- /api/v1/market/dashboard: GET
- /api/v1/market/nifty-expiries: GET
- /api/v1/market/banknifty-expiries: GET
- /api/v1/optionchain/{symbol}/analytics: GET
- /api/v1/signals/{symbol}: GET
- /api/v1/scanner/{scanner_id}/start: POST
- /api/v1/scanner/{scanner_id}/stop: POST
- /api/v1/ai/patterns: GET
- /api/v1/broker/profile: GET
- /api/v1/positions: GET
- /api/v1/holdings: GET
- /api/v1/dashboard/header: GET
- /api/v1/dashboard/market: GET
- /api/v1/dashboard/analytics: GET
- /api/v1/broker/connection-status: GET
- /api/v1/current-decision: GET
- /api/v1/scanner/current-decision: GET
- /api/v1/option-chain/analytics: GET
- /api/v1/option-chain/history: GET
- /api/v1/market/index-cards: GET
- /api/v1/market/nifty-option-chain: GET
- /api/v1/market/banknifty-option-chain: GET
- /api/v1/scanner/start: POST
- /api/v1/scanner/stop: POST
- /api/v1/scanner/status: GET
- /api/v1/scanner/history: GET
- /api/v1/scanner/results: GET
- /api/v1/scanner/candidates: GET
- /api/v1/scanner/config: GET
- /api/v1/scanner/runtime: GET
- /api/v1/zerodha/login-url: GET
- /api/v1/callback: GET
- /api/v1/zerodha/callback: GET
- /api/v1/zerodha/status: GET
- /api/v1/zerodha/logout: POST
- /api/v1/zerodha/profile: GET
- /api/v1/zerodha/margins: GET
- /api/v1/zerodha/positions: GET
- /api/v1/zerodha/holdings: GET
- /api/v1/zerodha/session: GET
- /api/v2/portfolio/summary: GET
- /api/v2/portfolio/open-positions: GET
- /api/v2/portfolio/closed-trades: GET
- /api/v2/portfolio/profit-loss: GET
- /api/v2/portfolio/capital: GET
- /api/v2/portfolio/drawdown: GET
- /api/v2/portfolio/performance: GET
- /api/v2/portfolio/equity-curve: GET
- /api/v2/portfolio/risk: GET
- /api/v2/portfolio/insights: GET
- /api/v2/portfolio: GET
- /api/v2/learning/summary: GET
- /api/v2/learning/pattern-discovery: GET
- /api/v2/learning/learning-queue: GET
- /api/v2/learning/promotion-queue: GET
- /api/v2/learning/model-accuracy: GET
- /api/v2/learning/confidence-calibration: GET
- /api/v2/learning/feature-importance: GET
- /api/v2/learning/pattern-library: GET
- /api/v2/learning/insights: GET
- /api/v2/learning/timeline: GET
- /api/v2/backtest/strategies: GET
- /api/v2/backtest/configuration: GET
- /api/v2/backtest/run: POST
- /api/v2/backtest/{run_id}/status: GET
- /api/v2/backtest/{run_id}/summary: GET
- /api/v2/backtest/{run_id}/trades: GET
- /api/v2/backtest/{run_id}/equity: GET
- /api/v2/backtest/{run_id}/metrics: GET
- /api/v2/backtest/{run_id}/risk: GET
- /api/v2/backtest/{run_id}/insights: GET
- /api/v2/backtest/history: GET
- /api/v2/backtest/{run_id}: GET
- /api/v1/monitoring/health: GET
- /api/v1/monitoring/runtime: GET
- /api/v1/runtime: GET
- /api/v1/websocket: GET
- /api/v1/monitoring/projection: GET
- /api/v1/event-bus: GET
- /api/v1/scheduler: GET
- /api/v1/broker: GET
- /api/v1/metrics: GET
- /api/v1/logs: GET
- /api/v1/debug: GET
- /api/v1/latency: GET
- /api/v1/alerts: GET
- /debug/dashboard: GET
- /debug/live-quotes: GET
- /debug/subscriptions: GET
- /debug/websocket-status: GET
- /debug/start-market: POST
- /debug/start-market: GET
- /debug/orders: GET
- /debug/eventbus: GET
- /debug/learning-runtime: GET
- /debug/ai-learning-page: GET
- /debug/scanner: GET
- /debug/runtime: GET
- /debug/scanner-event-history: GET
- /debug/database: GET
- /debug/pipeline-trace: GET
- /debug/pipeline: GET
- /api/v1/opportunities: GET
- /api/v1/opportunities/summary: GET
- /api/v1/opportunities/{opportunity_id}: GET
- /api/v1/opportunities/{opportunity_id}/risk: GET
- /api/v1/opportunities/{opportunity_id}/technical: GET
- /api/v1/opportunities/{opportunity_id}/history: GET
- /api/v1/opportunities/{opportunity_id}/execution: GET
- /api/v1/market/summary: GET
- /api/v1/market/breadth: GET
- /api/v1/market/regime: GET
- /api/v1/market/sector-rotation: GET
- /api/v1/market/money-flow: GET
- /api/v1/market/relative-strength: GET
- /api/v1/market/industry-ranking: GET
- /api/v1/market/heatmap: GET
- /api/v1/market/leaders: GET
- /api/v1/market/commentary: GET

## WebSocket status

{
  "route_count": 7,
  "routes": [
    "/market-stream",
    "/sim-stream",
    "/api/v1/ws/market",
    "/api/v1/ws/signals",
    "/api/v1/ws/scanner",
    "/api/v1/ws/option-chain",
    "/api/v1/ws/index-stream"
  ]
}

## Warnings

- [FAIL] MarketFeed not connected (status=DISCONNECTED)
- Route check failed for /docs: <urlopen error [WinError 10061] No connection could be made because the target machine actively refused it>
- Route check failed for /openapi.json: <urlopen error [WinError 10061] No connection could be made because the target machine actively refused it>
- Route check failed for /health: <urlopen error [WinError 10061] No connection could be made because the target machine actively refused it>
- Route check failed for /api/v1/system/health: <urlopen error [WinError 10061] No connection could be made because the target machine actively refused it>
- Route check failed for /api/v1/shadow/dashboard: HTTP Error 404: Not Found

## Errors

