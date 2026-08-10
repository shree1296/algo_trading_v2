"""
Layer 4 Feature Contract

Single Source of Truth (Authoritative)

Every downstream layer MUST consume these definitions.
No downstream layer may rename, re-normalize or re-engineer these features.

This contract is the canonical registry for:
- Feature definitions (engineered by FeatureEngine)
- Derived scores (computed by FeatureEngine.compute_derived_scores)
- Metadata (attached by FeatureEngine)

All other layers (5–14) MUST import from this contract.
"""

import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Set, Union, Type


# ------------------------------------------------------------------
# Core Enums
# ------------------------------------------------------------------

class FeatureAvailability(str, Enum):
    AVAILABLE = "AVAILABLE"
    WARMING_UP = "WARMING_UP"
    INITIALIZING = "INITIALIZING"
    UNAVAILABLE = "UNAVAILABLE"


class FeatureState(str, Enum):
    INITIALIZING = "INITIALIZING"
    WARMING_UP = "WARMING_UP"
    READY = "READY"


class Layer(int, Enum):
    """Canonical layer identifiers for consumers."""
    LAYER1 = 1
    LAYER2 = 2
    LAYER3 = 3
    LAYER4 = 4
    LAYER5 = 5
    LAYER6 = 6
    LAYER7 = 7
    LAYER8 = 8
    LAYER9 = 9
    LAYER10 = 10
    LAYER11 = 11
    LAYER12 = 12
    LAYER13 = 13
    LAYER14 = 14


class FeatureScope(str, Enum):
    """Whether the feature is contract‑specific or chain‑aggregated."""
    CONTRACT = "CONTRACT"
    CHAIN = "CHAIN"


class FeatureStatus(str, Enum):
    """Lifecycle status of a feature."""
    ACTIVE = "ACTIVE"
    DEPRECATED = "DEPRECATED"
    EXPERIMENTAL = "EXPERIMENTAL"
    FUTURE = "FUTURE"


class FeatureGroup(str, Enum):
    """Canonical feature groups."""
    OI = "OI"
    MOMENTUM = "Momentum"
    TECHNICALS = "Technicals"
    MARKET_REGIME = "Market Regime"
    PCR = "PCR"
    GREEKS = "Greeks"
    VOLATILITY = "Volatility"
    LIQUIDITY = "Liquidity"
    MARKET_STRUCTURE = "Market Structure"
    STATE = "State"
    DERIVED = "Derived"


# ------------------------------------------------------------------
# Normalization Rules (canonical for all layers)
# ------------------------------------------------------------------

NORMALIZATION_RULES = {
    "PRICE_ACCELERATION": 10.0,
    "VOLUME_ACCELERATION": 5.0,
    "OI_ACCELERATION": 20.0,
    "PCR": 2.5,
    "GAMMA_PROXY": 1_000_000.0,
    "MAX_PAIN_DISTANCE": 2.0,
    "SPREAD_PCT": 10.0,
    "LIQUIDITY_SCORE": 100.0,
    "CONFIDENCE": 100.0,
}


# ------------------------------------------------------------------
# Producer and Consumer Structures
# ------------------------------------------------------------------

@dataclass(frozen=True)
class Producer:
    """Identifies the producer of a feature or derived score."""
    layer: Layer
    module: str
    method: str

    def to_string(self) -> str:
        return f"{self.layer.name}.{self.module}.{self.method}"


# Consumer is now directly represented by Layer (no separate dataclass)
# to keep the contract lean and consistent.

# ------------------------------------------------------------------
# Normalization Dataclass
# ------------------------------------------------------------------

@dataclass(frozen=True)
class Normalization:
    """Describes how a feature is normalized."""
    clip: bool = False
    min: Optional[float] = None
    max: Optional[float] = None
    strategy: str = "none"  # e.g., "minmax", "zscore", "clip"


# ------------------------------------------------------------------
# Dataclasses for Definitions
# ------------------------------------------------------------------

@dataclass(frozen=True)
class FeatureDefinition:
    """Definition of a single engineered feature."""
    name: str
    group: FeatureGroup
    units: str
    min: Optional[float] = None
    max: Optional[float] = None
    inclusive: bool = True
    python_type: Type = float
    normalized: bool = False
    normalization: Normalization = field(default_factory=lambda: Normalization())
    required: bool = False
    nullable: bool = False          # True if the feature may be None (e.g., during warm-up)
    availability: FeatureAvailability = FeatureAvailability.AVAILABLE
    scope: FeatureScope = FeatureScope.CONTRACT
    status: FeatureStatus = FeatureStatus.ACTIVE
    producer: Optional[Producer] = None
    consumers: List[Layer] = field(default_factory=list)
    description: str = ""

    def range_description(self) -> str:
        if self.min is not None and self.max is not None:
            lower = "[" if self.inclusive else "("
            upper = "]" if self.inclusive else ")"
            return f"{lower}{self.min}, {self.max}{upper}"
        if self.min is not None:
            return f"[{self.min}, ∞)"
        if self.max is not None:
            return f"(-∞, {self.max}]"
        return "(-∞, ∞)"


@dataclass(frozen=True)
class DerivedScoreDefinition:
    """Definition of a derived score (computed from features)."""
    name: str
    min: Optional[float] = 0.0
    max: Optional[float] = 1.0
    inclusive: bool = True
    normalized: bool = True
    producer: Optional[Producer] = None
    consumers: List[Layer] = field(default_factory=list)
    description: str = ""

    def range_description(self) -> str:
        if self.min is not None and self.max is not None:
            lower = "[" if self.inclusive else "("
            upper = "]" if self.inclusive else ")"
            return f"{lower}{self.min}, {self.max}{upper}"
        if self.min is not None:
            return f"[{self.min}, ∞)"
        if self.max is not None:
            return f"(-∞, {self.max}]"
        return "(-∞, ∞)"


@dataclass(frozen=True)
class MetadataDefinition:
    """Definition of metadata attached to the feature vector."""
    name: str
    python_type: Type
    required: bool = False
    public: bool = True
    description: str = ""


# ------------------------------------------------------------------
# Feature Groups (maintained automatically)
# ------------------------------------------------------------------

FEATURE_GROUPS: Dict[FeatureGroup, List[str]] = {group: [] for group in FeatureGroup}


# ------------------------------------------------------------------
# Producer Instances (canonical)
# ------------------------------------------------------------------

PRODUCER_FEATURE_ENGINE_FLOW = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_flow_features")
PRODUCER_FEATURE_ENGINE_MOMENTUM = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_momentum_features")
PRODUCER_FEATURE_ENGINE_TECHNICALS = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_technicals")
PRODUCER_FEATURE_ENGINE_MARKET = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_market_features")
PRODUCER_FEATURE_ENGINE_OI = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_oi_features")
PRODUCER_FEATURE_ENGINE_PCR = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_pcr_features")
PRODUCER_FEATURE_ENGINE_GREEKS = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_greek_features")
PRODUCER_FEATURE_ENGINE_VOLATILITY = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_volatility_features")
PRODUCER_FEATURE_ENGINE_STATE = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_state_features")
PRODUCER_FEATURE_ENGINE_MAX_PAIN = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_max_pain_distance_pct")
PRODUCER_FEATURE_ENGINE_SENTIMENT = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_sentiment_score")
PRODUCER_FEATURE_ENGINE_FEATURE_STRENGTH = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_feature_strength")
PRODUCER_FEATURE_ENGINE_REGIME_ADJUSTED = Producer(layer=Layer.LAYER4, module="feature_engine", method="_compute_regime_adjusted_score")
PRODUCER_FEATURE_ENGINE_COMPLETENESS = Producer(layer=Layer.LAYER4, module="feature_engine", method="calculate_completeness")
PRODUCER_FEATURE_ENGINE_BUILD = Producer(layer=Layer.LAYER4, module="feature_engine", method="build_feature_vector")
PRODUCER_FEATURE_ENGINE_DERIVED = Producer(layer=Layer.LAYER4, module="feature_engine", method="compute_derived_scores")
PRODUCER_FEATURE_ENGINE_FUTURE = Producer(layer=Layer.LAYER4, module="feature_engine", method="future")


# ------------------------------------------------------------------
# Consumer Lists (canonical)
# ------------------------------------------------------------------

CONSUMERS_ALL = [
    Layer.LAYER5,
    Layer.LAYER6,
    Layer.LAYER7,
    Layer.LAYER8,
    Layer.LAYER11,
    Layer.LAYER14,
]

CONSUMERS_PROBABILITY = [Layer.LAYER6, Layer.LAYER7, Layer.LAYER8, Layer.LAYER11, Layer.LAYER14]


# ------------------------------------------------------------------
# Feature Definitions
# ------------------------------------------------------------------

FEATURES: Dict[str, FeatureDefinition] = {}


def _add_feature(feature: FeatureDefinition) -> None:
    FEATURES[feature.name] = feature
    FEATURE_GROUPS.setdefault(feature.group, []).append(feature.name)


# ---- OI Flow (magnitudes → float) ----
_add_feature(FeatureDefinition(
    name="oi_buildup",
    group=FeatureGroup.OI,
    units="contracts",          # magnitude, not count
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_FLOW,
    consumers=CONSUMERS_ALL,
    description="Magnitude of OI buildup (volume-confirmed positive OI change)."
))
_add_feature(FeatureDefinition(
    name="long_buildup",
    group=FeatureGroup.OI,
    units="contracts",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_FLOW,
    consumers=CONSUMERS_ALL,
    description="Magnitude of long buildup (price ↑ and OI ↑)."
))
_add_feature(FeatureDefinition(
    name="short_buildup",
    group=FeatureGroup.OI,
    units="contracts",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_FLOW,
    consumers=CONSUMERS_ALL,
    description="Magnitude of short buildup (price ↓ and OI ↑)."
))
_add_feature(FeatureDefinition(
    name="long_unwinding",
    group=FeatureGroup.OI,
    units="contracts",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_FLOW,
    consumers=CONSUMERS_ALL,
    description="Magnitude of long unwinding (price ↓ and OI ↓)."
))
_add_feature(FeatureDefinition(
    name="short_covering",
    group=FeatureGroup.OI,
    units="contracts",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_FLOW,
    consumers=CONSUMERS_ALL,
    description="Magnitude of short covering (price ↑ and OI ↓)."
))

# ---- Momentum ----
_add_feature(FeatureDefinition(
    name="price_acceleration",
    group=FeatureGroup.MOMENTUM,
    units="points",
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,             # returns None during warm-up
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MOMENTUM,
    consumers=CONSUMERS_ALL,
    description="Second derivative of price (close) over 5 bars."
))
_add_feature(FeatureDefinition(
    name="oi_acceleration",
    group=FeatureGroup.MOMENTUM,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MOMENTUM,
    consumers=CONSUMERS_ALL,
    description="Second derivative of OI over 5 bars."
))
_add_feature(FeatureDefinition(
    name="volume_acceleration",
    group=FeatureGroup.MOMENTUM,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MOMENTUM,
    consumers=CONSUMERS_ALL,
    description="Second derivative of volume over 5 bars."
))

# ---- Technicals (nullable, warm-up) ----
_add_feature(FeatureDefinition(
    name="ema_9",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="9‑period EMA of spot (None if insufficient history)."
))
_add_feature(FeatureDefinition(
    name="ema_21",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="21‑period EMA of spot (None if insufficient history)."
))
_add_feature(FeatureDefinition(
    name="ema_50",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="50‑period EMA of spot (None if insufficient history)."
))
_add_feature(FeatureDefinition(
    name="vwap",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="Volume‑weighted average price (20‑bar)."
))
_add_feature(FeatureDefinition(
    name="rsi_14",
    group=FeatureGroup.TECHNICALS,
    units="%",
    min=0,
    max=100,
    inclusive=True,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="14‑period Relative Strength Index."
))
_add_feature(FeatureDefinition(
    name="atr_14",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="14‑period Average True Range."
))
_add_feature(FeatureDefinition(
    name="bollinger_upper",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="Bollinger Band upper (20‑period, 2σ)."
))
_add_feature(FeatureDefinition(
    name="bollinger_middle",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="Bollinger Band middle (20‑period SMA)."
))
_add_feature(FeatureDefinition(
    name="bollinger_lower",
    group=FeatureGroup.TECHNICALS,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="Bollinger Band lower (20‑period, 2σ)."
))
_add_feature(FeatureDefinition(
    name="macd_line",
    group=FeatureGroup.TECHNICALS,
    units="price",
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="MACD line (12‑26 EMA difference)."
))
_add_feature(FeatureDefinition(
    name="macd_signal",
    group=FeatureGroup.TECHNICALS,
    units="price",
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="MACD signal line (9‑period EMA of MACD)."
))
_add_feature(FeatureDefinition(
    name="macd_hist",
    group=FeatureGroup.TECHNICALS,
    units="price",
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_TECHNICALS,
    consumers=CONSUMERS_ALL,
    description="MACD histogram (MACD line - signal)."
))

# ---- Market Regime ----
_add_feature(FeatureDefinition(
    name="regime",
    group=FeatureGroup.MARKET_REGIME,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MARKET,
    consumers=CONSUMERS_ALL,
    description="Market regime label."
))
_add_feature(FeatureDefinition(
    name="trend_regime",
    group=FeatureGroup.MARKET_REGIME,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MARKET,
    consumers=CONSUMERS_ALL,
    description="Trend component of regime."
))
_add_feature(FeatureDefinition(
    name="volatility_regime",
    group=FeatureGroup.MARKET_REGIME,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MARKET,
    consumers=CONSUMERS_ALL,
    description="Volatility regime label."
))
_add_feature(FeatureDefinition(
    name="market_breadth",
    group=FeatureGroup.MARKET_REGIME,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MARKET,
    consumers=CONSUMERS_ALL,
    description="Market breadth (bullish momentum proportion)."
))
_add_feature(FeatureDefinition(
    name="market_sentiment",
    group=FeatureGroup.MARKET_REGIME,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MARKET,
    consumers=CONSUMERS_ALL,
    description="Derived sentiment from breadth."
))
_add_feature(FeatureDefinition(
    name="flow_bias",
    group=FeatureGroup.MARKET_REGIME,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MARKET,
    consumers=CONSUMERS_ALL,
    description="Flow bias from option chain."
))

# ---- OI Aggregates ----
_add_feature(FeatureDefinition(
    name="total_oi",
    group=FeatureGroup.OI,
    units="units",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_OI,
    consumers=CONSUMERS_ALL,
    description="Total open interest across all strikes."
))
_add_feature(FeatureDefinition(
    name="delta_oi",
    group=FeatureGroup.OI,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_OI,
    consumers=CONSUMERS_ALL,
    description="Change in total OI."
))
_add_feature(FeatureDefinition(
    name="oi_change_pct",
    group=FeatureGroup.OI,
    units="%",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_OI,
    consumers=CONSUMERS_ALL,
    description="Percentage change in total OI."
))
_add_feature(FeatureDefinition(
    name="long_oi_pct",
    group=FeatureGroup.OI,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_OI,
    consumers=CONSUMERS_ALL,
    description="Proportion of OI attributed to long buildup."
))
_add_feature(FeatureDefinition(
    name="short_oi_pct",
    group=FeatureGroup.OI,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_OI,
    consumers=CONSUMERS_ALL,
    description="Proportion of OI attributed to short buildup."
))
_add_feature(FeatureDefinition(
    name="oi_imbalance",
    group=FeatureGroup.OI,
    units="%",
    min=-1,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=-1, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_OI,
    consumers=CONSUMERS_ALL,
    description="Long OI % - Short OI %."
))
_add_feature(FeatureDefinition(
    name="oi_strength",
    group=FeatureGroup.OI,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_OI,
    consumers=CONSUMERS_ALL,
    description="Absolute value of oi_imbalance."
))

# ---- PCR ----
_add_feature(FeatureDefinition(
    name="pcr",
    group=FeatureGroup.PCR,
    units="ratio",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_PCR,
    consumers=CONSUMERS_ALL,
    description="Put‑Call Ratio (volume or OI)."
))
_add_feature(FeatureDefinition(
    name="change_pcr",
    group=FeatureGroup.PCR,
    units="points",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_PCR,
    consumers=CONSUMERS_ALL,
    description="Absolute change in PCR."
))
_add_feature(FeatureDefinition(
    name="pcr_change_pct",
    group=FeatureGroup.PCR,
    units="%",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_PCR,
    consumers=CONSUMERS_ALL,
    description="Percentage change in PCR."
))

# ---- Greeks ----
_add_feature(FeatureDefinition(
    name="delta",
    group=FeatureGroup.GREEKS,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_GREEKS,
    consumers=CONSUMERS_ALL,
    description="Weighted average delta (OI‑weighted)."
))
_add_feature(FeatureDefinition(
    name="gamma",
    group=FeatureGroup.GREEKS,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_GREEKS,
    consumers=CONSUMERS_ALL,
    description="Weighted average gamma (OI‑weighted)."
))
_add_feature(FeatureDefinition(
    name="theta",
    group=FeatureGroup.GREEKS,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_GREEKS,
    consumers=CONSUMERS_ALL,
    description="Weighted average theta (OI‑weighted)."
))
_add_feature(FeatureDefinition(
    name="vega",
    group=FeatureGroup.GREEKS,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_GREEKS,
    consumers=CONSUMERS_ALL,
    description="Weighted average vega (OI‑weighted)."
))
_add_feature(FeatureDefinition(
    name="gamma_exposure_pct",
    group=FeatureGroup.GREEKS,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_GREEKS,
    consumers=CONSUMERS_ALL,
    description="Gamma exposure: |gamma| / max(|delta|,1)."
))
_add_feature(FeatureDefinition(
    name="delta_bias",
    group=FeatureGroup.GREEKS,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_GREEKS,
    consumers=CONSUMERS_ALL,
    description="Delta bias (sign of net delta)."
))
_add_feature(FeatureDefinition(
    name="gamma_bias",
    group=FeatureGroup.GREEKS,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_GREEKS,
    consumers=CONSUMERS_ALL,
    description="Gamma bias (sign of net gamma)."
))
_add_feature(FeatureDefinition(
    name="gamma_k",
    group=FeatureGroup.GREEKS,
    units="units",
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.UNAVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.FUTURE,
    producer=PRODUCER_FEATURE_ENGINE_FUTURE,
    consumers=CONSUMERS_PROBABILITY,
    description="Gamma K (if computed)."
))

# ---- Volatility ----
_add_feature(FeatureDefinition(
    name="iv_proxy",
    group=FeatureGroup.VOLATILITY,
    units="%",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Implied volatility proxy (ATM IV or average)."
))
_add_feature(FeatureDefinition(
    name="iv_rank",
    group=FeatureGroup.VOLATILITY,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="IV rank (clamped 0‑1, proxy/100)."
))
_add_feature(FeatureDefinition(
    name="volatility_pct",
    group=FeatureGroup.VOLATILITY,
    units="%",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Volatility percentage (equals iv_proxy)."
))
_add_feature(FeatureDefinition(
    name="iv_state",
    group=FeatureGroup.VOLATILITY,
    units="enum",
    python_type=str,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Volatility state (based on iv_proxy thresholds)."
))
_add_feature(FeatureDefinition(
    name="avg_ce_iv",
    group=FeatureGroup.VOLATILITY,
    units="%",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Average IV of CE options."
))
_add_feature(FeatureDefinition(
    name="avg_pe_iv",
    group=FeatureGroup.VOLATILITY,
    units="%",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Average IV of PE options."
))
_add_feature(FeatureDefinition(
    name="avg_atm_iv",
    group=FeatureGroup.VOLATILITY,
    units="%",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Average IV of ATM strikes."
))
_add_feature(FeatureDefinition(
    name="avg_otm_iv",
    group=FeatureGroup.VOLATILITY,
    units="%",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Average IV of OTM strikes."
))

# ---- Liquidity ----
_add_feature(FeatureDefinition(
    name="spread_pct",
    group=FeatureGroup.LIQUIDITY,
    units="%",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Bid‑ask spread percentage (computed from chain)."
))
_add_feature(FeatureDefinition(
    name="volume_shock",
    group=FeatureGroup.LIQUIDITY,
    units="flag",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,          # stored as float (0.0 or 1.0)
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="1 if volatility_regime == HIGH, else 0."
))

# ---- Market Structure ----
_add_feature(FeatureDefinition(
    name="max_pain_distance",
    group=FeatureGroup.MARKET_STRUCTURE,
    units="points",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_STATE,
    consumers=CONSUMERS_ALL,
    description="Absolute distance between spot and max pain."
))
_add_feature(FeatureDefinition(
    name="magnet_strength",
    group=FeatureGroup.MARKET_STRUCTURE,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_STATE,
    consumers=CONSUMERS_ALL,
    description="Max pain magnet score (from market_data)."
))
_add_feature(FeatureDefinition(
    name="max_pain_drift",
    group=FeatureGroup.MARKET_STRUCTURE,
    units="points",
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,              # None if less than 2 history points
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_STATE,
    consumers=CONSUMERS_ALL,
    description="Drift of max pain (from market_data or state_store)."
))
_add_feature(FeatureDefinition(
    name="max_pain_distance_pct",
    group=FeatureGroup.MARKET_STRUCTURE,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_MAX_PAIN,
    consumers=CONSUMERS_ALL,
    description="Distance to max pain as percentage of spot (capped at 1)."
))
_add_feature(FeatureDefinition(
    name="atm_concentration",
    group=FeatureGroup.MARKET_STRUCTURE,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.UNAVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.FUTURE,
    producer=PRODUCER_FEATURE_ENGINE_FUTURE,
    consumers=CONSUMERS_PROBABILITY,
    description="Concentration of OI at ATM strikes."
))
_add_feature(FeatureDefinition(
    name="atm_concentration_raw",
    group=FeatureGroup.MARKET_STRUCTURE,
    units="units",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.UNAVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.FUTURE,
    producer=PRODUCER_FEATURE_ENGINE_FUTURE,
    consumers=[Layer.LAYER6],
    description="Raw ATM concentration (raw OI at ATM)."
))
_add_feature(FeatureDefinition(
    name="atm_concentration_available",
    group=FeatureGroup.MARKET_STRUCTURE,
    units="bool",
    python_type=bool,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.UNAVAILABLE,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.FUTURE,
    producer=PRODUCER_FEATURE_ENGINE_FUTURE,
    consumers=[Layer.LAYER6],
    description="Whether ATM concentration is available."
))

# ---- State ----
_add_feature(FeatureDefinition(
    name="previous_spot",
    group=FeatureGroup.STATE,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_STATE,
    consumers=CONSUMERS_ALL,
    description="Previous tick's spot price."
))
_add_feature(FeatureDefinition(
    name="previous_max_pain",
    group=FeatureGroup.STATE,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=True,              # None if history insufficient
    availability=FeatureAvailability.WARMING_UP,
    scope=FeatureScope.CHAIN,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_STATE,
    consumers=CONSUMERS_ALL,
    description="Previous tick's max pain."
))
_add_feature(FeatureDefinition(
    name="timestamp",
    group=FeatureGroup.STATE,
    units="datetime",
    python_type=str,
    normalized=False,
    required=True,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_STATE,
    consumers=CONSUMERS_ALL,
    description="Timestamp of feature vector generation."
))
_add_feature(FeatureDefinition(
    name="ltp",
    group=FeatureGroup.STATE,
    units="price",
    min=0,
    python_type=float,
    normalized=False,
    required=True,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_BUILD,
    consumers=CONSUMERS_ALL,
    description="Last traded price of the contract (from market_data)."
))

# ---- Derived (computed by FeatureEngine) ----
_add_feature(FeatureDefinition(
    name="sentiment_score",
    group=FeatureGroup.DERIVED,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_SENTIMENT,
    consumers=CONSUMERS_ALL,
    description="Aggregate sentiment score (0‑1)."
))
_add_feature(FeatureDefinition(
    name="feature_strength",
    group=FeatureGroup.DERIVED,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_FEATURE_STRENGTH,
    consumers=CONSUMERS_ALL,
    description="Overall feature strength (0‑1)."
))
_add_feature(FeatureDefinition(
    name="regime_adjusted_score",
    group=FeatureGroup.DERIVED,
    units="%",
    min=0,
    max=1,
    inclusive=True,
    python_type=float,
    normalized=True,
    normalization=Normalization(clip=True, min=0, max=1, strategy="clip"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_REGIME_ADJUSTED,
    consumers=CONSUMERS_ALL,
    description="Regime‑adjusted feature score (0‑1)."
))
_add_feature(FeatureDefinition(
    name="completeness_score",
    group=FeatureGroup.DERIVED,
    units="%",
    min=0,
    max=100,
    inclusive=True,
    python_type=float,
    normalized=False,
    normalization=Normalization(clip=False, min=0, max=100, strategy="none"),
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_COMPLETENESS,
    consumers=CONSUMERS_ALL,
    description="Feature completeness percentage (0‑100)."
))
_add_feature(FeatureDefinition(
    name="gamma_proxy",
    group=FeatureGroup.DERIVED,
    units="units",
    min=0,
    python_type=float,
    normalized=False,
    required=False,
    nullable=False,
    availability=FeatureAvailability.AVAILABLE,
    scope=FeatureScope.CONTRACT,
    status=FeatureStatus.ACTIVE,
    producer=PRODUCER_FEATURE_ENGINE_VOLATILITY,
    consumers=CONSUMERS_ALL,
    description="Gamma proxy (bollinger_upper fallback)."
))


# ------------------------------------------------------------------
# Derived Scores (all produced by FeatureEngine.compute_derived_scores)
# ------------------------------------------------------------------

DERIVED_SCORES: Dict[str, DerivedScoreDefinition] = {
    "momentum_score": DerivedScoreDefinition(
        name="momentum_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Aggregate momentum from price/oi/volume accelerations."
    ),
    "oi_score": DerivedScoreDefinition(
        name="oi_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Aggregate OI strength from buildup and imbalances."
    ),
    "greeks_score": DerivedScoreDefinition(
        name="greeks_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Aggregate Greeks exposure (delta, gamma, vega, theta, IV)."
    ),
    "market_structure_score": DerivedScoreDefinition(
        name="market_structure_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Aggregate market structure (max pain, magnet, spread, drift)."
    ),
    "liquidity_score": DerivedScoreDefinition(
        name="liquidity_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Aggregate liquidity (spread, volume, depth)."
    ),
    "pcr_score": DerivedScoreDefinition(
        name="pcr_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Aggregate PCR sentiment."
    ),
    "volatility_score": DerivedScoreDefinition(
        name="volatility_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Aggregate volatility (IV rank, state)."
    ),
    "regime_score": DerivedScoreDefinition(
        name="regime_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Regime alignment score (bullish/bearish/neutral)."
    ),
    "pattern_score": DerivedScoreDefinition(
        name="pattern_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Pattern confidence score (from Layer5 patterns)."
    ),
    "risk_score": DerivedScoreDefinition(
        name="risk_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Risk level (higher = more risk)."
    ),
    "feature_quality_score": DerivedScoreDefinition(
        name="feature_quality_score",
        min=0,
        max=1,
        inclusive=True,
        normalized=True,
        producer=PRODUCER_FEATURE_ENGINE_DERIVED,
        consumers=CONSUMERS_PROBABILITY,
        description="Overall feature quality (completeness + stability)."
    ),
}


# ------------------------------------------------------------------
# Metadata (split into PUBLIC and INTERNAL)
# ------------------------------------------------------------------

PUBLIC_METADATA: Dict[str, MetadataDefinition] = {
    "feature_state": MetadataDefinition(
        name="feature_state",
        python_type=str,
        required=True,
        public=True,
        description="Layer 4 warm‑up state (INITIALIZING, WARMING_UP, READY)."
    ),
    "history_status": MetadataDefinition(
        name="history_status",
        python_type=dict,
        required=False,
        public=True,
        description="Diagnostic history lengths for each data series."
    ),
    "history_depth": MetadataDefinition(
        name="history_depth",
        python_type=dict,
        required=False,
        public=True,
        description="Detailed history lengths (close, high, low, volume, oi)."
    ),
    "history_ready": MetadataDefinition(
        name="history_ready",
        python_type=bool,
        required=False,
        public=True,
        description="Boolean indicating whether all required history is present."
    ),
    "warmup_progress": MetadataDefinition(
        name="warmup_progress",
        python_type=float,
        required=False,
        public=True,
        description="Warm‑up progress percentage (0‑100)."
    ),
    "feature_available": MetadataDefinition(
        name="feature_available",
        python_type=bool,
        required=False,
        public=True,
        description="Boolean indicating if features are ready for consumption (READY)."
    ),
    "feature_availability": MetadataDefinition(
        name="feature_availability",
        python_type=dict,
        required=False,
        public=True,
        description="Detailed availability per feature group (e.g., 'momentum', 'greeks')."
    ),
    "feature_version": MetadataDefinition(
        name="feature_version",
        python_type=str,
        required=True,
        public=True,
        description="Version of the feature contract (e.g., '2.0')."
    ),
    "engine": MetadataDefinition(
        name="engine",
        python_type=str,
        required=False,
        public=True,
        description="Engine that produced the features (always 'FeatureEngine')."
    ),
    "generated_at": MetadataDefinition(
        name="generated_at",
        python_type=str,
        required=False,
        public=True,
        description="Timestamp when the feature vector was generated."
    ),
    "symbol": MetadataDefinition(
        name="symbol",
        python_type=str,
        required=True,
        public=True,
        description="Trading symbol of the contract."
    ),
    "underlying": MetadataDefinition(
        name="underlying",
        python_type=str,
        required=True,
        public=True,
        description="Underlying symbol (e.g., 'NIFTY')."
    ),
    "option_type": MetadataDefinition(
        name="option_type",
        python_type=str,
        required=True,
        public=True,
        description="Option type (CE or PE)."
    ),
    "strike": MetadataDefinition(
        name="strike",
        python_type=float,
        required=True,
        public=True,
        description="Strike price."
    ),
    "spot": MetadataDefinition(
        name="spot",
        python_type=float,
        required=True,
        public=True,
        description="Current spot price of the underlying."
    ),
    "expiry": MetadataDefinition(
        name="expiry",
        python_type=str,
        required=False,
        public=True,
        description="Contract expiry date."
    ),
    "feature_explanation": MetadataDefinition(
        name="feature_explanation",
        python_type=dict,
        required=False,
        public=True,
        description="Human‑readable explanation of feature drivers."
    ),
    "contribution_breakdown": MetadataDefinition(
        name="contribution_breakdown",
        python_type=dict,
        required=False,
        public=True,
        description="Detailed breakdown of feature contributions to scores."
    ),
}

INTERNAL_METADATA: Dict[str, MetadataDefinition] = {
    "_availability": MetadataDefinition(
        name="_availability",
        python_type=dict,
        required=False,
        public=False,
        description="Internal availability map used by FeatureEngine (not for downstream)."
    ),
    "_normalization_metadata": MetadataDefinition(
        name="_normalization_metadata",
        python_type=dict,
        required=False,
        public=False,
        description="Internal normalization metadata (not for downstream)."
    ),
    "_normalization": MetadataDefinition(
        name="_normalization",
        python_type=dict,
        required=False,
        public=False,
        description="Normalization rules snapshot produced by FeatureEngine (not for downstream)."
    ),
    "derived_scores": MetadataDefinition(
        name="derived_scores",
        python_type=dict,
        required=False,
        public=False,
        description="Derived scores computed by FeatureEngine.compute_derived_scores."
    ),
    "contribution_breakdown": MetadataDefinition(
        name="contribution_breakdown",
        python_type=dict,
        required=False,
        public=False,
        description="Contribution breakdown computed by FeatureEngine."
    ),
    "feature_explanation": MetadataDefinition(
        name="feature_explanation",
        python_type=dict,
        required=False,
        public=False,
        description="Human-readable explanation of feature drivers."
    ),
    "utilization_score": MetadataDefinition(
        name="utilization_score",
        python_type=float,
        required=False,
        public=False,
        description="Feature utilization percentage (0-100)."
    ),
    "flow_oi_total": MetadataDefinition(
        name="flow_oi_total",
        python_type=float,
        required=False,
        public=False,
        description="Total magnitude of OI flow used for normalization."
    ),
    "oi_buildup_entry": MetadataDefinition(
        name="oi_buildup_entry",
        python_type=dict,
        required=False,
        public=False,
        description="Normalized entry for OI buildup."
    ),
    "long_buildup_entry": MetadataDefinition(
        name="long_buildup_entry",
        python_type=dict,
        required=False,
        public=False,
        description="Normalized entry for long buildup."
    ),
    "short_buildup_entry": MetadataDefinition(
        name="short_buildup_entry",
        python_type=dict,
        required=False,
        public=False,
        description="Normalized entry for short buildup."
    ),
    "long_unwinding_entry": MetadataDefinition(
        name="long_unwinding_entry",
        python_type=dict,
        required=False,
        public=False,
        description="Normalized entry for long unwinding."
    ),
    "short_covering_entry": MetadataDefinition(
        name="short_covering_entry",
        python_type=dict,
        required=False,
        public=False,
        description="Normalized entry for short covering."
    ),
    "momentum_availability": MetadataDefinition(
        name="momentum_availability",
        python_type=dict,
        required=False,
        public=False,
        description="Availability of price/oi/volume momentum series."
    ),
    "atm_concentration_normalized": MetadataDefinition(
        name="atm_concentration_normalized",
        python_type=float,
        required=False,
        public=False,
        description="Normalized ATM concentration (0-1)."
    ),
    "max_pain_drift_abs": MetadataDefinition(
        name="max_pain_drift_abs",
        python_type=float,
        required=False,
        public=False,
        description="Absolute max pain drift."
    ),
    "max_pain_drift_pct": MetadataDefinition(
        name="max_pain_drift_pct",
        python_type=float,
        required=False,
        public=False,
        description="Max pain drift as percentage."
    ),
    "max_pain_drift_available": MetadataDefinition(
        name="max_pain_drift_available",
        python_type=bool,
        required=False,
        public=False,
        description="Whether max pain drift is available."
    ),
}

# Merge for backward compatibility (but downstream should use PUBLIC_METADATA)
FEATURE_METADATA = {**PUBLIC_METADATA, **INTERNAL_METADATA}


# ------------------------------------------------------------------
# Helper Functions
# ------------------------------------------------------------------

def get_feature(name: str) -> Optional[FeatureDefinition]:
    return FEATURES.get(name)


def get_derived_score(name: str) -> Optional[DerivedScoreDefinition]:
    return DERIVED_SCORES.get(name)


def get_metadata(name: str) -> Optional[MetadataDefinition]:
    return FEATURE_METADATA.get(name)


def list_all_features() -> List[str]:
    return sorted(FEATURES.keys())


def list_groups() -> Dict[FeatureGroup, List[str]]:
    return {group: sorted(features) for group, features in FEATURE_GROUPS.items() if features}


# ------------------------------------------------------------------
# Serialization Helper (to avoid duplication)
# ------------------------------------------------------------------

def _serialize_contract() -> Dict[str, Any]:
    return {
        "version": SCHEMA_VERSION,
        "name": CONTRACT_NAME,
        "authoritative_layer": AUTHORITATIVE_LAYER,
        "checksum": globals().get("CONTRACT_CHECKSUM", ""),
        "features": {
            name: {
                "group": f.group.value,
                "units": f.units,
                "min": f.min,
                "max": f.max,
                "inclusive": f.inclusive,
                "python_type": f.python_type.__name__,
                "normalized": f.normalized,
                "normalization": {
                    "clip": f.normalization.clip,
                    "min": f.normalization.min,
                    "max": f.normalization.max,
                    "strategy": f.normalization.strategy,
                },
                "required": f.required,
                "nullable": f.nullable,
                "availability": f.availability.value,
                "scope": f.scope.value,
                "status": f.status.value,
                "producer": f.producer.to_string() if f.producer else None,
                "consumers": [c.name for c in f.consumers],
                "description": f.description,
            }
            for name, f in sorted(FEATURES.items(), key=lambda x: x[0])
        },
        "derived_scores": {
            name: {
                "min": ds.min,
                "max": ds.max,
                "inclusive": ds.inclusive,
                "normalized": ds.normalized,
                "producer": ds.producer.to_string() if ds.producer else None,
                "consumers": [c.name for c in ds.consumers],
                "description": ds.description,
            }
            for name, ds in sorted(DERIVED_SCORES.items(), key=lambda x: x[0])
        },
        "public_metadata": {
            name: {
                "python_type": m.python_type.__name__,
                "required": m.required,
                "public": m.public,
                "description": m.description,
            }
            for name, m in sorted(PUBLIC_METADATA.items(), key=lambda x: x[0])
        },
        "groups": {g.value: sorted(features) for g, features in FEATURE_GROUPS.items() if features},
    }


# ------------------------------------------------------------------
# Implementation functions (called by FeatureRegistry methods)
# ------------------------------------------------------------------

def _validate_contract_impl() -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []

    # Check duplicates across dictionaries
    all_names: Dict[str, str] = {}
    for name in FEATURES:
        if name in all_names:
            errors.append(f"Duplicate feature name: {name}")
        all_names[name] = "feature"
    for name in DERIVED_SCORES:
        if name in all_names:
            errors.append(f"Duplicate derived score name: {name}")
        all_names[name] = "derived_score"
    for name in FEATURE_METADATA:
        if name in all_names:
            errors.append(f"Duplicate metadata name: {name}")
        all_names[name] = "metadata"

    # Check groups
    for f in FEATURES.values():
        if f.group not in FeatureGroup:
            errors.append(f"Feature '{f.name}' has invalid group '{f.group}'")
        elif f.name not in FEATURE_GROUPS.get(f.group, []):
            warnings.append(f"Feature '{f.name}' not listed in FEATURE_GROUPS['{f.group.value}']")

    # Check producer types
    for f in FEATURES.values():
        if f.producer is not None and not isinstance(f.producer, Producer):
            errors.append(f"Feature '{f.name}' producer must be Producer or None")
    for ds in DERIVED_SCORES.values():
        if ds.producer is not None and not isinstance(ds.producer, Producer):
            errors.append(f"Derived score '{ds.name}' producer must be Producer or None")

    # Check consumers
    for f in FEATURES.values():
        if not all(isinstance(c, Layer) for c in f.consumers):
            errors.append(f"Feature '{f.name}' consumers must be list of Layer")
    for ds in DERIVED_SCORES.values():
        if not all(isinstance(c, Layer) for c in ds.consumers):
            errors.append(f"Derived score '{ds.name}' consumers must be list of Layer")

    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def _check_range_impl(value: Any, defn: Union[FeatureDefinition, DerivedScoreDefinition]) -> Optional[str]:
    """Check if value respects min/max with inclusive flag."""
    if not isinstance(value, (int, float)):
        return None
    if defn.min is not None:
        if defn.inclusive:
            if value < defn.min:
                return f"{value} < {defn.min}"
        else:
            if value <= defn.min:
                return f"{value} <= {defn.min}"
    if defn.max is not None:
        if defn.inclusive:
            if value > defn.max:
                return f"{value} > {defn.max}"
        else:
            if value >= defn.max:
                return f"{value} >= {defn.max}"
    return None


def _validate_vector_impl(vector: Dict[str, Any]) -> Dict[str, Any]:
    missing: List[str] = []
    unexpected: List[str] = []
    type_errors: List[str] = []
    range_errors: List[str] = []

    # Check required features
    required_features = [name for name, defn in FEATURES.items() if defn.required]
    for name in required_features:
        if name not in vector:
            missing.append(name)

    # Check unexpected keys (allow metadata keys, both public and internal)
    allowed_metadata = set(FEATURE_METADATA.keys())
    allowed_features = set(FEATURES.keys())
    allowed_all = allowed_features | allowed_metadata
    for key in vector.keys():
        if key not in allowed_all:
            unexpected.append(key)

    # Type and range checks
    for name, value in vector.items():
        if name in FEATURES:
            defn = FEATURES[name]
            # If value is None, check if nullable or warming-up availability
            if value is None:
                if defn.nullable or defn.availability in (
                    FeatureAvailability.WARMING_UP,
                    FeatureAvailability.INITIALIZING,
                ):
                    continue  # acceptable
                else:
                    type_errors.append(
                        f"{name} is None but not nullable (availability={defn.availability.value})"
                    )
                    continue

            # Strict type check: handle bool/int distinction
            if defn.python_type is not None:
                if defn.python_type is bool:
                    if not isinstance(value, bool):
                        type_errors.append(f"{name} expected bool, got {type(value).__name__}")
                elif defn.python_type is int:
                    if isinstance(value, bool):
                        type_errors.append(f"{name} expected int, got bool")
                    elif not isinstance(value, int):
                        type_errors.append(f"{name} expected int, got {type(value).__name__}")
                else:
                    if not isinstance(value, defn.python_type):
                        type_errors.append(f"{name} expected {defn.python_type.__name__}, got {type(value).__name__}")
            # Range check with inclusive flag
            range_err = _check_range_impl(value, defn)
            if range_err:
                range_errors.append(f"{name} = {range_err}")

    return {
        "valid": len(missing) == 0 and len(unexpected) == 0 and len(type_errors) == 0 and len(range_errors) == 0,
        "missing": missing,
        "unexpected": unexpected,
        "type_errors": type_errors,
        "range_errors": range_errors,
    }


def _validate_derived_scores_impl(scores: Dict[str, Any]) -> Dict[str, Any]:
    missing: List[str] = []
    unexpected: List[str] = []
    range_errors: List[str] = []

    required = set(DERIVED_SCORES.keys())
    present = set(scores.keys())
    missing = list(required - present)
    unexpected = list(present - required)

    for name, value in scores.items():
        if name in DERIVED_SCORES:
            defn = DERIVED_SCORES[name]
            # Strict type check: numeric only
            if not isinstance(value, (int, float)):
                range_errors.append(f"{name} must be numeric, got {type(value).__name__}")
            else:
                range_err = _check_range_impl(value, defn)
                if range_err:
                    range_errors.append(f"{name} = {range_err}")

    return {
        "valid": len(missing) == 0 and len(unexpected) == 0 and len(range_errors) == 0,
        "missing": missing,
        "unexpected": unexpected,
        "range_errors": range_errors,
    }


def _coverage_report_impl() -> Dict[str, Any]:
    total = len(FEATURES)
    active = sum(1 for f in FEATURES.values() if f.status == FeatureStatus.ACTIVE)
    deprecated = sum(1 for f in FEATURES.values() if f.status == FeatureStatus.DEPRECATED)
    experimental = sum(1 for f in FEATURES.values() if f.status == FeatureStatus.EXPERIMENTAL)
    future = sum(1 for f in FEATURES.values() if f.status == FeatureStatus.FUTURE)

    normalized = sum(1 for f in FEATURES.values() if f.normalized)
    raw = total - normalized
    contract_scope = sum(1 for f in FEATURES.values() if f.scope == FeatureScope.CONTRACT)
    chain_scope = sum(1 for f in FEATURES.values() if f.scope == FeatureScope.CHAIN)
    required = sum(1 for f in FEATURES.values() if f.required)
    optional = total - required
    nullable = sum(1 for f in FEATURES.values() if f.nullable)

    # Layer usage
    layer_usage: Dict[Layer, int] = {layer: 0 for layer in Layer}
    for f in FEATURES.values():
        for c in f.consumers:
            layer_usage[c] = layer_usage.get(c, 0) + 1

    # Availability distribution
    avail_counts = {}
    for avail in FeatureAvailability:
        avail_counts[avail.value] = sum(1 for f in FEATURES.values() if f.availability == avail)

    # Producer counts
    producer_counts = {}
    for f in FEATURES.values():
        if f.producer:
            key = f.producer.to_string()
            producer_counts[key] = producer_counts.get(key, 0) + 1

    return {
        "total_features": total,
        "active": active,
        "deprecated": deprecated,
        "experimental": experimental,
        "future": future,
        "normalized": normalized,
        "raw": raw,
        "contract_scope": contract_scope,
        "chain_scope": chain_scope,
        "required": required,
        "optional": optional,
        "nullable": nullable,
        "layer_usage": {layer.name: count for layer, count in layer_usage.items() if count > 0},
        "groups": {g.value: len(fs) for g, fs in FEATURE_GROUPS.items() if fs},
        "availability": avail_counts,
        "producer_counts": producer_counts,
    }


# ------------------------------------------------------------------
# Contract Metadata and Checksum
# ------------------------------------------------------------------

SCHEMA_VERSION = "2.0"
CONTRACT_NAME = "Layer4FeatureContract"
AUTHORITATIVE_LAYER = 4

def _compute_checksum() -> str:
    data = _serialize_contract()
    json_str = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(json_str.encode("utf-8")).hexdigest()[:16]


CONTRACT_CHECKSUM = _compute_checksum()

# ---- Chain Aggregate version constant (used by feature_service) ----
CHAIN_AGGREGATE_VERSION = "1.0"

FEATURE_CONTRACT = {
    "version": SCHEMA_VERSION,
    "name": CONTRACT_NAME,
    "authoritative_layer": AUTHORITATIVE_LAYER,
    "schema": "LAYER4_FEATURE_CONTRACT",
    "checksum": CONTRACT_CHECKSUM,
    "created": "2025-01-15",
    "owner": "Layer4 Team",
    "features": FEATURES,
    "derived_scores": DERIVED_SCORES,
    "public_metadata": PUBLIC_METADATA,
    "internal_metadata": INTERNAL_METADATA,
    "groups": FEATURE_GROUPS,
}


# ------------------------------------------------------------------
# Feature Registry Class (canonical, stateful for testing)
# ------------------------------------------------------------------

class FeatureRegistry:
    """Canonical registry for Layer 4 features.

    This is a stateful registry that can be instantiated with custom
    definitions for testing, or used as a singleton via the default instance.
    """

    def __init__(
        self,
        features: Optional[Dict[str, FeatureDefinition]] = None,
        derived_scores: Optional[Dict[str, DerivedScoreDefinition]] = None,
        metadata: Optional[Dict[str, MetadataDefinition]] = None,
        groups: Optional[Dict[FeatureGroup, List[str]]] = None,
    ):
        self._features = features if features is not None else FEATURES
        self._derived_scores = derived_scores if derived_scores is not None else DERIVED_SCORES
        self._metadata = metadata if metadata is not None else FEATURE_METADATA
        self._groups = groups if groups is not None else FEATURE_GROUPS

    def get_feature(self, name: str) -> Optional[FeatureDefinition]:
        return self._features.get(name)

    def get_derived_score(self, name: str) -> Optional[DerivedScoreDefinition]:
        return self._derived_scores.get(name)

    def get_metadata(self, name: str) -> Optional[MetadataDefinition]:
        return self._metadata.get(name)

    def list_features(self) -> List[str]:
        return sorted(self._features.keys())

    def list_derived_scores(self) -> List[str]:
        return sorted(self._derived_scores.keys())

    def list_groups(self) -> Dict[FeatureGroup, List[str]]:
        return {g: sorted(fs) for g, fs in self._groups.items() if fs}

    def list_features_by_def(self) -> Dict[str, FeatureDefinition]:
        return self._features

    # --- Validation methods: call implementation functions directly ---
    def validate_contract(self) -> Dict[str, Any]:
        return _validate_contract_impl()

    def validate_vector(self, vector: Dict[str, Any]) -> Dict[str, Any]:
        return _validate_vector_impl(vector)

    def validate_derived_scores(self, scores: Dict[str, Any]) -> Dict[str, Any]:
        return _validate_derived_scores_impl(scores)

    def coverage_report(self) -> Dict[str, Any]:
        return _coverage_report_impl()

    def export_contract(self) -> Dict[str, Any]:
        return _serialize_contract()


# ------------------------------------------------------------------
# Default Registry Instance
# ------------------------------------------------------------------

default_registry = FeatureRegistry()

# ------------------------------------------------------------------
# Module-level convenience functions (call the registry's methods)
# ------------------------------------------------------------------

def validate_contract() -> Dict[str, Any]:
    return default_registry.validate_contract()


def validate_vector(vector: Dict[str, Any]) -> Dict[str, Any]:
    return default_registry.validate_vector(vector)


def validate_derived_scores(scores: Dict[str, Any]) -> Dict[str, Any]:
    return default_registry.validate_derived_scores(scores)


def coverage_report() -> Dict[str, Any]:
    return default_registry.coverage_report()


def export_contract() -> Dict[str, Any]:
    return default_registry.export_contract()


# ------------------------------------------------------------------
# Exports
# ------------------------------------------------------------------

__all__ = [
    "FeatureAvailability",
    "FeatureState",
    "Layer",
    "FeatureScope",
    "FeatureStatus",
    "FeatureGroup",
    "Producer",
    "Normalization",
    "NORMALIZATION_RULES",
    "FeatureDefinition",
    "DerivedScoreDefinition",
    "MetadataDefinition",
    "FEATURES",
    "DERIVED_SCORES",
    "PUBLIC_METADATA",
    "INTERNAL_METADATA",
    "FEATURE_METADATA",
    "FEATURE_GROUPS",
    "FEATURE_CONTRACT",
    "SCHEMA_VERSION",
    "CONTRACT_NAME",
    "AUTHORITATIVE_LAYER",
    "CONTRACT_CHECKSUM",
    "CHAIN_AGGREGATE_VERSION",
    "get_feature",
    "get_derived_score",
    "get_metadata",
    "list_all_features",
    "list_groups",
    "validate_contract",
    "validate_vector",
    "validate_derived_scores",
    "coverage_report",
    "export_contract",
    "FeatureRegistry",
    "default_registry",
]