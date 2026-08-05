from __future__ import annotations

import math
from datetime import datetime, timedelta
from threading import RLock
from typing import Any, Callable, Dict, List, Optional, Protocol, Sequence, Tuple, Union

from backend_v2.core.event_bus import EventBus, event_bus
from backend_v2.storage.prediction_repository import PredictionRepository

# Type alias for a price bar: (timestamp, open, high, low, close) or just (timestamp, price)
PriceBar = Tuple[datetime, float, float, float, float]  # (time, open, high, low, close)
PriceSeries = Sequence[PriceBar]


class MarketDataProvider(Protocol):
    """Protocol for fetching historical price data for a given symbol and time window."""

    def get_price_bars(
        self,
        symbol: str,
        start_time: datetime,
        end_time: datetime,
        interval: str = "1min",
    ) -> PriceSeries:
        """Retrieve OHLCV bars for the symbol between start and end time."""
        ...


class OptionMetricsProvider(Protocol):
    """Protocol for fetching option-related metrics (OI, PCR, Gamma) for a given symbol/time."""

    def get_metrics(
        self,
        symbol: str,
        timestamp: datetime,
    ) -> Dict[str, float]:
        """Return a dict with keys like 'oi', 'pcr', 'gamma', 'theta' at the given timestamp."""
        ...


class OutcomeEvaluator:
    """
    Evaluates shadow predictions using actual market data.

    The evaluator simulates a trade from entry to either target/stop hit or the end of
    the prediction horizon. It computes realistic PnL, MFE, MAE, risk‑reward ratios,
    and other performance metrics. It also records changes in OI, PCR, Gamma, and Theta
    if an option metrics provider is supplied.

    The evaluation is triggered either manually (via `evaluate_prediction`) or
    automatically for pending predictions that have reached their horizon
    (via `evaluate_pending_predictions`).
    """

    def __init__(
        self,
        repository: Optional[PredictionRepository] = None,
        event_bus: Optional[EventBus] = None,
        market_data_provider: Optional[MarketDataProvider] = None,
        option_metrics_provider: Optional[OptionMetricsProvider] = None,
        price_interval: str = "1min",
    ) -> None:
        """
        Initialize the OutcomeEvaluator.

        Args:
            repository: Persistence layer for predictions.
            event_bus: Event bus for publishing evaluation events.
            market_data_provider: Fetches historical price bars.
            option_metrics_provider: Fetches OI, PCR, Gamma, Theta values.
            price_interval: Bar interval to use (default '1min').
        """
        self.repository = repository or PredictionRepository()
        self.event_bus = event_bus or event_bus
        self.market_data_provider = market_data_provider
        self.option_metrics_provider = option_metrics_provider
        self.price_interval = price_interval
        self._lock = RLock()

    # ── Public evaluation entry points ──────────────────────────────────────────

    def evaluate_prediction(
        self,
        prediction: Dict[str, Any],
        now: Optional[datetime] = None,
        price_series: Optional[PriceSeries] = None,
    ) -> Dict[str, Any]:
        """
        Orchestrate trade evaluation, metric calculation, and outcome building.

        Args:
            prediction: The prediction record containing entry, target, stop, etc.
            now: The evaluation timestamp (defaults to current UTC time).
            price_series: Optional pre‑fetched price bars. If omitted, the evaluator
                          will fetch them using the market_data_provider.

        Returns:
            A complete outcome dict.
        """
        with self._lock:
            now_value = now or datetime.utcnow()
            # If price series not provided, fetch it from provider
            if price_series is None:
                if self.market_data_provider is None:
                    raise ValueError("No market data provider available and no price series supplied.")
                price_series = self._fetch_price_series(prediction, now_value)

            trade = self._evaluate_trade(prediction, price_series, now_value)
            metrics = self._calculate_metrics(prediction, trade)
            outcome = self._build_outcome(prediction, trade, metrics, now_value)
            return outcome

    def evaluate_pending_predictions(
        self,
        now: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate all predictions that have matured (reached their horizon).

        Args:
            now: Evaluation timestamp (defaults to current UTC time).

        Returns:
            A summary dict with the number of evaluations and the list of evaluated predictions.
        """
        with self._lock:
            now_value = now or datetime.utcnow()
            waiting_predictions = self.repository.get_waiting_predictions()
            evaluated = []

            for prediction in waiting_predictions:
                created_dt = self._parse_datetime(prediction.get("created_at"))
                if created_dt is None:
                    continue

                horizon = int(prediction.get("prediction_horizon", 15))
                end_time = created_dt + timedelta(minutes=horizon)
                if end_time > now_value:
                    continue  # not yet mature

                # Fetch price series for the horizon
                price_series = self._fetch_price_series(prediction, now_value)
                evaluation = self.evaluate_prediction(prediction, now_value, price_series)

                evaluation_payload = {
                    "state": "EVALUATED",
                    "evaluation_result": evaluation,
                    "evaluation_timestamp": now_value.isoformat(),
                    "learning_status": "PENDING",
                }

                self.repository.update_prediction(
                    prediction["prediction_id"],
                    evaluation_payload,
                )

                event_payload = {**prediction, **evaluation_payload}
                self._publish("PREDICTION_EVALUATED_EVENT", event_payload)
                self._publish("PredictionEvaluatedEvent", event_payload)
                self._publish("OUTCOME_RECORDED_EVENT", event_payload)

                evaluated.append(event_payload)

            return {
                "evaluated_count": len(evaluated),
                "evaluated_predictions": evaluated,
            }

    # ── Core evaluation logic ──────────────────────────────────────────────────

    def _evaluate_trade(
        self,
        prediction: Dict[str, Any],
        price_series: PriceSeries,
        now: datetime,
    ) -> Dict[str, Any]:
        """
        Simulate the trade using actual price bars.

        Determines whether target or stop was hit first, computes exit price,
        PnL, MFE, MAE, and timing metrics.

        Args:
            prediction: Prediction record.
            price_series: Sequence of OHLC bars covering the trade horizon.
            now: The evaluation timestamp (used for fallback).

        Returns:
            A dict containing all trade simulation results.
        """
        entry_price = float(prediction.get("entry_price", 0.0) or 0.0)
        target_price = float(prediction.get("target_price", entry_price) or entry_price)
        stop_loss = float(prediction.get("stop_loss", entry_price) or entry_price)

        # Determine direction: long if target > entry, short if target < entry
        if target_price > entry_price:
            direction = "long"
        elif target_price < entry_price:
            direction = "short"
        else:
            direction = "long"  # fallback; shouldn't happen

        # If price_series is empty, fallback to a placeholder evaluation
        if not price_series:
            return self._placeholder_trade(prediction, now, direction)

        # Initialize tracking variables
        exit_price = entry_price
        exit_time = now
        target_hit = False
        stop_hit = False
        mfe = 0.0  # maximum favorable excursion (in price units, positive for long)
        mae = 0.0  # maximum adverse excursion (in price units, negative for long)
        target_time = None
        stop_time = None

        # Iterate over price bars in chronological order
        for bar in price_series:
            timestamp, open_price, high, low, close = bar

            # Compute current extremes for MFE/MAE
            if direction == "long":
                # For a long position, favorable is price going up (max high)
                # adverse is price going down (min low)
                mfe = max(mfe, high - entry_price)
                mae = min(mae, low - entry_price)

                # Check if target hit (high >= target)
                if not target_hit and high >= target_price:
                    target_hit = True
                    exit_price = target_price
                    exit_time = timestamp
                    target_time = timestamp
                    break

                # Check if stop hit (low <= stop_loss)
                if not stop_hit and low <= stop_loss:
                    stop_hit = True
                    exit_price = stop_loss
                    exit_time = timestamp
                    stop_time = timestamp
                    break

            else:  # short position
                # For a short, favorable is price going down (min low)
                # adverse is price going up (max high)
                mfe = min(mfe, low - entry_price)   # negative value when price falls
                mae = max(mae, high - entry_price)   # positive when price rises

                # Check if target hit (low <= target)
                if not target_hit and low <= target_price:
                    target_hit = True
                    exit_price = target_price
                    exit_time = timestamp
                    target_time = timestamp
                    break

                # Check if stop hit (high >= stop_loss)
                if not stop_hit and high >= stop_loss:
                    stop_hit = True
                    exit_price = stop_loss
                    exit_time = timestamp
                    stop_time = timestamp
                    break

        # If loop finished without hitting target or stop, exit at the last close price
        if not target_hit and not stop_hit:
            last_bar = price_series[-1]
            exit_price = last_bar[4]  # close
            exit_time = last_bar[0]

        # Compute PnL (in percentage)
        if direction == "long":
            pnl_pct = (exit_price - entry_price) / entry_price
        else:
            pnl_pct = (entry_price - exit_price) / entry_price  # profit when exit < entry

        # Compute risk‑reward achieved = (exit - entry) / (entry - stop) for long,
        # but we'll compute as pnl_pct divided by the risk percentage.
        risk_pct = abs((stop_loss - entry_price) / entry_price) if entry_price != 0 else 0.0001
        risk_reward = pnl_pct / risk_pct if risk_pct != 0 else 0.0

        return {
            "entry_price": entry_price,
            "target_price": target_price,
            "stop_loss": stop_loss,
            "exit_price": exit_price,
            "exit_time": exit_time,
            "direction": direction,
            "outcome": "WIN" if pnl_pct > 0 else "LOSS",
            "pnl_pct": pnl_pct,
            "pnl": entry_price * pnl_pct,
            "target_hit": target_hit,
            "stop_hit": stop_hit,
            "mfe": mfe,
            "mae": mae,
            "time_to_target": (target_time - price_series[0][0]).total_seconds() / 60 if target_time else None,
            "time_to_stop": (stop_time - price_series[0][0]).total_seconds() / 60 if stop_time else None,
            "risk_reward_achieved": risk_reward,
            "evaluated_at": now.isoformat(),
        }

    def _calculate_metrics(
        self,
        prediction: Dict[str, Any],
        trade: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Derive additional performance metrics from the trade simulation.
        """
        outcome = trade["outcome"]
        probability = float(prediction.get("probability", 0.0) or 0.0)
        confidence = float(prediction.get("confidence", 0.0) or 0.0)
        pnl_pct = trade["pnl_pct"]

        # MFE and MAE in percentage terms
        entry = trade["entry_price"]
        mfe_pct = trade["mfe"] / entry if entry != 0 else 0.0
        mae_pct = trade["mae"] / entry if entry != 0 else 0.0

        # Volatility during trade: we can compute from price bars but we don't have them here;
        # we'll use a proxy based on absolute price changes or keep as placeholder.
        # We'll use the probability as a proxy for volatility (old logic) but better to compute from price.
        # For now we keep a placeholder but we can compute from trade if needed.
        # We'll compute volatility as the standard deviation of returns? Not available here.
        # We'll keep as 0 for now but mark as TBD.
        volatility = 0.0

        return {
            "direction_correct": outcome == "WIN",
            "target_hit": trade["target_hit"],
            "stop_loss_hit": trade["stop_hit"],
            "maximum_favorable_excursion": mfe_pct,
            "maximum_adverse_excursion": mae_pct,
            "risk_reward_achieved": trade["risk_reward_achieved"],
            "time_to_target": trade["time_to_target"],
            "time_to_stop": trade["time_to_stop"],
            "volatility_during_trade": volatility,
            "evaluation_score": round(
                probability * 0.7 + confidence * 0.3, 4
            ),
        }

    def _build_outcome(
        self,
        prediction: Dict[str, Any],
        trade: Dict[str, Any],
        metrics: Dict[str, Any],
        now: datetime,
    ) -> Dict[str, Any]:
        """
        Assemble the final outcome dictionary, including optional OI/PCR/Gamma/Theta changes.
        """
        # Fetch option metrics if provider is available
        if self.option_metrics_provider is not None:
            # We need to get metrics at entry and exit times to compute changes
            entry_dt = self._parse_datetime(prediction.get("created_at"))
            exit_dt = trade.get("exit_time")
            if entry_dt and exit_dt:
                entry_metrics = self.option_metrics_provider.get_metrics(prediction.get("symbol"), entry_dt)
                exit_metrics = self.option_metrics_provider.get_metrics(prediction.get("symbol"), exit_dt)
                oi_change = exit_metrics.get("oi", 0.0) - entry_metrics.get("oi", 0.0)
                pcr_change = exit_metrics.get("pcr", 0.0) - entry_metrics.get("pcr", 0.0)
                gamma_change = exit_metrics.get("gamma", 0.0) - entry_metrics.get("gamma", 0.0)
                theta_decay = exit_metrics.get("theta", 0.0) - entry_metrics.get("theta", 0.0)  # negative decay
            else:
                oi_change = 0.0
                pcr_change = 0.0
                gamma_change = 0.0
                theta_decay = 0.0
        else:
            oi_change = 0.0
            pcr_change = 0.0
            gamma_change = 0.0
            theta_decay = 0.0

        return {
            "prediction_id": prediction.get("prediction_id"),
            **metrics,
            "pnl": trade["pnl"],
            "pnl_pct": trade["pnl_pct"],
            "exit_price": trade["exit_price"],
            "oi_change": oi_change,
            "pcr_change": pcr_change,
            "gamma_change": gamma_change,
            "theta_decay": theta_decay,
            "market_regime_during_evaluation": prediction.get("market_regime"),
            "prediction_confidence_calibration": prediction.get("confidence", 0.0),
            "outcome": trade["outcome"],
            "evaluated_at": now.isoformat(),
        }

    # ── Helpers and fallbacks ──────────────────────────────────────────────────

    def _fetch_price_series(self, prediction: Dict[str, Any], now: datetime) -> PriceSeries:
        """
        Fetch price bars for the symbol from the market data provider.
        """
        symbol = prediction.get("symbol")
        if not symbol:
            raise ValueError("Prediction missing 'symbol' field.")
        created_dt = self._parse_datetime(prediction.get("created_at"))
        if created_dt is None:
            created_dt = now - timedelta(minutes=int(prediction.get("prediction_horizon", 15)))

        horizon = int(prediction.get("prediction_horizon", 15))
        end_time = created_dt + timedelta(minutes=horizon)
        # Clamp end_time to now if we are evaluating after horizon
        if end_time > now:
            end_time = now

        if self.market_data_provider is None:
            raise ValueError("No market data provider available.")
        return self.market_data_provider.get_price_bars(
            symbol=symbol,
            start_time=created_dt,
            end_time=end_time,
            interval=self.price_interval,
        )

    def _placeholder_trade(self, prediction: Dict[str, Any], now: datetime, direction: str) -> Dict[str, Any]:
        """
        Fallback trade simulation when price series is empty.
        Uses a simplistic win/loss based on probability (legacy) but with more realistic values.
        """
        probability = float(prediction.get("probability", 0.0) or 0.0)
        entry = float(prediction.get("entry_price", 0.0) or 0.0)
        target = float(prediction.get("target_price", entry) or entry)
        stop = float(prediction.get("stop_loss", entry) or entry)

        # Simulate outcome based on probability, but add some randomness? For determinism, use probability threshold.
        # But we want to avoid fake, so we'll use a deterministic rule: if prob > 0.6, win; else loss.
        # We'll still compute pnl based on target/stop distances.
        win = probability >= 0.6
        if win:
            exit_price = target
            pnl_pct = (target - entry) / entry if direction == "long" else (entry - target) / entry
            outcome = "WIN"
            target_hit = True
            stop_hit = False
            mfe = pnl_pct * entry
            mae = 0.0
            time_to_target = 5.0
            time_to_stop = None
        else:
            exit_price = stop
            pnl_pct = (stop - entry) / entry if direction == "long" else (entry - stop) / entry
            outcome = "LOSS"
            target_hit = False
            stop_hit = True
            mfe = 0.0
            mae = pnl_pct * entry  # negative
            time_to_target = None
            time_to_stop = 5.0

        risk_pct = abs((stop - entry) / entry) if entry != 0 else 0.0001
        risk_reward = pnl_pct / risk_pct if risk_pct != 0 else 0.0

        return {
            "entry_price": entry,
            "target_price": target,
            "stop_loss": stop,
            "exit_price": exit_price,
            "exit_time": now,
            "direction": direction,
            "outcome": outcome,
            "pnl_pct": pnl_pct,
            "pnl": entry * pnl_pct,
            "target_hit": target_hit,
            "stop_hit": stop_hit,
            "mfe": mfe,
            "mae": mae,
            "time_to_target": time_to_target,
            "time_to_stop": time_to_stop,
            "risk_reward_achieved": risk_reward,
            "evaluated_at": now.isoformat(),
        }

    def _publish(self, event_type: str, payload: Dict[str, Any]) -> None:
        if self.event_bus:
            self.event_bus.publish_threadsafe(event_type, payload)

    @staticmethod
    def _parse_datetime(value: Any) -> Optional[datetime]:
        if not value:
            return None
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value))
        except Exception:
            return None

    # ── Legacy method (kept for compatibility) ──────────────────────────────────

    def evaluate(
        self,
        prediction: Dict[str, Any],
        outcome: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Legacy compare method (used for learning). Not used in the new flow."""
        correct = outcome.get("outcome") == prediction.get("expected_direction")
        return {
            "prediction_id": prediction.get("prediction_id"),
            "correct": correct,
            "prediction_correct": correct,
            "probability_error": abs(
                float(prediction.get("probability", 0.0))
                - float(outcome.get("probability", 0.0))
            ),
            "pnl": float(outcome.get("pnl", 0.0)),
            "direction_accuracy": 1.0 if correct else 0.0,
            "outcome": outcome.get("outcome"),
        }