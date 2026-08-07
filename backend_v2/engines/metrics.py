"""Metrics — lightweight technical + trading-performance metrics.

Technical metrics (latency, processing time, queue size, errors) help optimize
the engine pipeline. Trading metrics (prediction accuracy, win/loss rate, profit
factor, expectancy, avg R:R, max drawdown, Sharpe, Sortino, signal confidence,
calibration, slippage, missed opportunity %, avg hold time) feed later learning
phases. All counters are thread-safe in a single-user local runtime.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional


class Metrics:
    """Collects per-engine technical and trading metrics."""

    def __init__(self, max_recent: int = 200) -> None:
        self._lock = threading.RLock()
        self._max_recent = max_recent
        # technical
        self._latencies: Deque[float] = deque(maxlen=max_recent)
        self._processing_times: Deque[float] = deque(maxlen=max_recent)
        self._queue_sizes: Deque[float] = deque(maxlen=max_recent)
        self._errors: int = 0
        self._invocations: int = 0
        # trading
        self._wins: int = 0
        self._losses: int = 0
        self._pnl: List[float] = []
        self._returns: List[float] = []
        self._slippages: Deque[float] = deque(maxlen=max_recent)
        self._confidence: Deque[float] = deque(maxlen=max_recent)
        self._correct_predictions: int = 0
        self._predictions: int = 0
        self._hold_times: Deque[float] = deque(maxlen=max_recent)
        self._missed_opportunities: int = 0
        self._opportunities: int = 0

    # ---- technical --------------------------------------------------------
    def record_latency(self, seconds: float) -> None:
        with self._lock:
            self._latencies.append(seconds)

    def record_processing_time(self, seconds: float) -> None:
        with self._lock:
            self._processing_times.append(seconds)

    def record_queue_size(self, size: float) -> None:
        with self._lock:
            self._queue_sizes.append(size)

    def record_error(self) -> None:
        with self._lock:
            self._errors += 1

    def record_invocation(self) -> None:
        with self._lock:
            self._invocations += 1

    # ---- trading ----------------------------------------------------------
    def record_trade_result(self, pnl: float, rr: float = 0.0) -> None:
        with self._lock:
            self._pnl.append(pnl)
            if pnl > 0:
                self._wins += 1
            elif pnl < 0:
                self._losses += 1
            if rr > 0:
                self._hold_times.append(rr)

    def record_return(self, ret: float) -> None:
        with self._lock:
            self._returns.append(ret)

    def record_slippage(self, slippage: float) -> None:
        with self._lock:
            self._slippages.append(slippage)

    def record_prediction(self, correct: bool, confidence: float) -> None:
        with self._lock:
            self._predictions += 1
            if correct:
                self._correct_predictions += 1
            self._confidence.append(confidence)

    def record_opportunity(self, missed: bool) -> None:
        with self._lock:
            self._opportunities += 1
            if missed:
                self._missed_opportunities += 1

    # ---- helpers ----------------------------------------------------------
    @staticmethod
    def _pct(part: float, whole: float) -> float:
        return (part / whole * 100.0) if whole else 0.0

    @staticmethod
    def _mean(values: List[float]) -> float:
        return sum(values) / len(values) if values else 0.0

    @staticmethod
    def _stdev(values: List[float]) -> float:
        if len(values) < 2:
            return 0.0
        m = sum(values) / len(values)
        var = sum((v - m) ** 2 for v in values) / (len(values) - 1)
        return math.sqrt(var)

    def _percentile(self, values: List[float], p: float) -> float:
        if not values:
            return 0.0
        ordered = sorted(values)
        k = (len(ordered) - 1) * (p / 100.0)
        lo = int(math.floor(k))
        hi = int(math.ceil(k))
        if lo == hi:
            return ordered[lo]
        return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)

    # ---- reports ----------------------------------------------------------
    def technical_summary(self) -> Dict[str, Any]:
        with self._lock:
            lat = list(self._latencies)
            proc = list(self._processing_times)
            qs = list(self._queue_sizes)
            return {
                "invocations": self._invocations,
                "errors": self._errors,
                "error_rate_pct": self._pct(self._errors, self._invocations),
                "latency_ms_avg": self._mean(lat) * 1000.0,
                "latency_ms_p50": self._percentile(lat, 50) * 1000.0,
                "latency_ms_p99": self._percentile(lat, 99) * 1000.0,
                "processing_ms_avg": self._mean(proc) * 1000.0,
                "queue_size_avg": self._mean(qs),
                "queue_size_max": max(qs) if qs else 0.0,
            }

    def trading_summary(self) -> Dict[str, Any]:
        with self._lock:
            total_trades = self._wins + self._losses
            win_rate = self._pct(self._wins, total_trades)
            loss_rate = self._pct(self._losses, total_trades)
            gross_profit = sum(p for p in self._pnl if p > 0)
            gross_loss = abs(sum(p for p in self._pnl if p < 0))
            profit_factor = (gross_profit / gross_loss) if gross_loss else (gross_profit or 0.0)
            expectancy = self._mean(self._pnl) if self._pnl else 0.0
            avg_rr = self._mean(list(self._hold_times)) if self._hold_times else 0.0
            returns = list(self._returns)
            avg_ret = self._mean(returns)
            std_ret = self._stdev(returns)
            sharpe = (avg_ret / std_ret) if std_ret else 0.0
            downside = [r for r in returns if r < 0]
            downside_std = self._stdev(downside)
            sortino = (avg_ret / downside_std) if downside_std else 0.0
            peak = -1e18
            max_dd = 0.0
            cum = 0.0
            for r in returns:
                cum += r
                peak = max(peak, cum)
                dd = peak - cum
                max_dd = max(max_dd, dd)
            accuracy = self._pct(self._correct_predictions, self._predictions)
            return {
                "wins": self._wins,
                "losses": self._losses,
                "total_trades": total_trades,
                "win_rate_pct": win_rate,
                "loss_rate_pct": loss_rate,
                "profit_factor": profit_factor,
                "expectancy": expectancy,
                "avg_rr": avg_rr,
                "max_drawdown": max_dd,
                "sharpe": sharpe,
                "sortino": sortino,
                "prediction_accuracy_pct": accuracy,
                "signal_confidence_avg": self._mean(list(self._confidence)),
                "execution_slippage_avg": self._mean(list(self._slippages)),
                "missed_opportunity_pct": self._pct(self._missed_opportunities, self._opportunities),
                "avg_hold_time": self._mean(list(self._hold_times)),
            }

    def summary(self) -> Dict[str, Any]:
        return {"technical": self.technical_summary(), "trading": self.trading_summary()}
