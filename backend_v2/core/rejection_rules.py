"""Shared rejection rule identifiers for production observability.

All pipeline stages that can reject a candidate MUST use these constants
as the ``rule`` field in rejection payloads. This ensures that the
dashboard, trace report, and explainability engine use consistent
identifiers across the entire system.
"""

from __future__ import annotations


class RiskRule:
    """Rules evaluated by the Risk Engine (Layer 8)."""

    # Signal quality
    SIGNAL_STRENGTH = "SIGNAL_STRENGTH"
    NEUTRAL_SIGNAL = "NEUTRAL_SIGNAL"
    INVALID_ACTION = "INVALID_ACTION"

    # Liquidity
    LIQUIDITY_SPREAD = "LIQUIDITY_SPREAD"
    LIQUIDITY_VOLUME = "LIQUIDITY_VOLUME"
    LIQUIDITY_OI = "LIQUIDITY_OI"
    LIQUIDITY_SLIPPAGE = "LIQUIDITY_SLIPPAGE"
    LIQUIDITY_IV_LOW = "LIQUIDITY_IV_LOW"
    LIQUIDITY_IV_HIGH = "LIQUIDITY_IV_HIGH"
    LIQUIDITY_GAMMA = "LIQUIDITY_GAMMA"
    LIQUIDITY_BID_ASK_IMBALANCE = "LIQUIDITY_BID_ASK_IMBALANCE"
    LIQUIDITY_OI_CHANGE = "LIQUIDITY_OI_CHANGE"
    LIQUIDITY_EXPIRY_TOO_CLOSE = "LIQUIDITY_EXPIRY_TOO_CLOSE"
    LIQUIDITY_EXPIRY_TOO_FAR = "LIQUIDITY_EXPIRY_TOO_FAR"

    # Position conflicts
    DUPLICATE_POSITION = "DUPLICATE_POSITION"

    # Brain Score gate
    BRAIN_SCORE_TOO_LOW = "BRAIN_SCORE_TOO_LOW"

    # Staleness
    STALE_SIGNAL = "STALE_SIGNAL"

    # Capital / exposure (reserved for future use)
    MAX_DAILY_LOSS = "MAX_DAILY_LOSS"
    MAX_EXPOSURE = "MAX_EXPOSURE"
    CAPITAL_ALLOCATION = "CAPITAL_ALLOCATION"


class SignalRule:
    """Rules evaluated by the Signal Engine (Layer 7)."""

    # Regime guard
    SIDEWAYS_REGIME = "SIDEWAYS_REGIME"

    # Probability gates
    PROBABILITY_THRESHOLD = "PROBABILITY_THRESHOLD"
    CONFIDENCE_THRESHOLD = "CONFIDENCE_THRESHOLD"

    # Risk / reward
    RISK_REWARD_RATIO = "RISK_REWARD_RATIO"

    # Confirmation
    CONFIRMATION_FAILED = "CONFIRMATION_FAILED"
    RISK_FILTER_FAILED = "RISK_FILTER_FAILED"

    # Scanner / feature
    SCANNER_SCORE = "SCANNER_SCORE"
    FEATURE_STRENGTH = "FEATURE_STRENGTH"

    # Brain Score gate
    BRAIN_SCORE_TOO_LOW = "BRAIN_SCORE_TOO_LOW"


class AdaptiveRule:
    """Rules evaluated by the Adaptive Engine (reserved for future use)."""

    ADAPTIVE_GATE = "ADAPTIVE_GATE"
    AUTO_TRADING_GATE = "AUTO_TRADING_GATE"
