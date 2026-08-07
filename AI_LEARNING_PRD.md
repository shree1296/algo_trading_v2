# AI Learning — Product Requirements Document

**Status:** Reverse-Engineered from the production AI Learning page mockup
**Page Identity:** This is **NOT** a developer tool. It is the **AI's self-improvement center**.
**Core Question:** *"What has the AI learned, how has it improved, and what should change next?"*

The entire page is a **read-model of the learning pipeline's state and progress**. It
must answer three sub-questions continuously:
1. **What has the AI learned?** — patterns discovered, library, knowledge base.
2. **How has it improved?** — accuracy, calibration, feature/weight evolution, model versions.
3. **What should change next?** — learning queue, promotion queue, recommendations, self-review.

---

# 0. Page Architecture Principles (applies to every widget)

| Principle | Definition |
|-----------|-----------|
| **Single Ownership** | Every metric is produced by exactly ONE authoritative engine. No widget computes, derives, or narrates its own content. |
| **Projection-Only** | The page reads last-known authoritative engine snapshots via `LearningService`. It never calculates accuracy, win rate, calibration, importance, or generates narratives. |
| **Zero-Fallback Policy** | If an authoritative event has never been received, the service returns `{status: "unavailable", reason: ...}`. The page must show a defined "unavailable" state — never fabricated values. |
| **Event-Driven Truth** | Each widget reflects the latest event from its owning engine. The page refreshes by polling the projection, which itself is only as fresh as the engine's last published event. |
| **Session Reset** | On `MARKET_CLOSE` / `MARKET_OPEN`, the learning read-model is cleared so stale state never leaks into a new session. Widgets must handle the reset as an "empty/unavailable" state. |

## Approved Owner Registry (mapped to real backend modules)

| PRD Owner | Real Backend Engine / Layer |
|-----------|------------------------------|
| Outcome Engine | Layer 10 — OutcomeManager (`OUTCOME_RESOLVED_EVENT`) |
| Analytics Engine | Layer 11 — AccuracyEngine, CalibrationEngine (`ANALYTICS_UPDATED_EVENT`) |
| Pattern Engine | Layer 12 — PatternDiscovery, PatternManager, FeatureImportance (`PATTERN_DISCOVERED_EVENT`, `PATTERN_LIBRARY_UPDATED_EVENT`) |
| Library Engine | Layer 13 — PatternLibrary, PatternRepository, PatternVersioning |
| Learning Engine | Layer 14 — LearningManager, AdaptiveLearning, WeightOptimizer, ThresholdOptimizer, ModelVersionManager (`LEARNING_PROGRESS_EVENT`, `LEARNING_QUALITY_EVENT`, `MODEL_UPDATED_EVENT`) |
| Explainability Engine | Layer 16 — ExplainabilityEngine (AI explanations) |
| Promotion Engine | Layer 22 — PromotionEngine (production promotion) |
| Probability Engine | Layer 6 — ConfidenceEngine (`confidence_score`) |
| Projection Owner | Layer `services` — `LearningService` (read-model, assembles only) |

> **Design note.** The `LearningService` is the single projection read-model. It
> subscribes to 7 authoritative event types and caches the last-known payload per
> type. Every widget below is a projection of one or more of these cached snapshots.

## The 7 authoritative event sources (drives everything)

| Event | Producer | Populates |
|-------|----------|-----------|
| `ANALYTICS_UPDATED_EVENT` | Analytics Engine (L11) | accuracy, calibration, confidence |
| `PATTERN_LIBRARY_UPDATED_EVENT` | Pattern/Library (L12/L13) | patterns, feature importance |
| `PATTERN_DISCOVERED_EVENT` | Pattern Engine (L12) | discovery + importance |
| `LEARNING_PROGRESS_EVENT` | Learning Engine (L14) | learning queue, today's improvements |
| `LEARNING_QUALITY_EVENT` | Learning Engine (L14) | optimizer quality, factors, recommendation |
| `MODEL_UPDATED_EVENT` | Learning Engine (L14) | model version, active model, events |
| `OUTCOME_RESOLVED_EVENT` | Outcome Engine (L10) | outcomes cache (win/loss) |

---

# SECTION 1 — Learning Overview

**Purpose of the section.** A one-glance strip of the AI's learning state: how many
trades/patterns it has learned from, how current the model is, how accurate/confident
it is, and whether learning is healthy today. It answers *"is the AI's learning on
track?"* before the user digs into any detail.
Decisions it supports: whether to trust current model outputs, whether to review
learning quality, and whether to take action on the promotion pipeline.

**Rendered by:** `LearningKPIBar` (8 metrics) + `LearningInsightsPanel` (narrative).

---

## 1.1 LearningKPIBar (8 metrics)

### 1. Business Purpose
Compress the entire learning state into a single horizontal strip of 8 authoritative
numbers. It is the "vital signs" of the AI's self-improvement. It answers *"is the
learning engine healthy, current, and improving?"* in one glance.

### 2. Owner
**Projection Owner** (`LearningService`) assembling pass-throughs from:
- **Learning Engine** (L14) → modelVersion, learningQueue, todayImprovements
- **Analytics Engine** (L11) → accuracy, confidence
- **Library Engine** (L13) → activePatterns, pendingPatterns, promotionQueue

### 3. Data Source
`GET /api/v2/learning/summary` → `LearningService.get_summary()`.

### 4. Required Data Fields
```
modelVersion: string
overallAccuracy: number
activePatterns: number
pendingPatterns: number
learningQueue: number
promotionQueue: number
confidenceScore: number
todayImprovements: number
updatedAt: string
```
Each metric also needs a color rule (see KPIs).

### 5. Refresh Strategy
**Polling** via `useLearningPolling` (short interval, e.g. 5–10s). The projection is
event-driven upstream, so polling only re-reads the latest cached snapshot. Effective
cadence: **5–10s**. Pause when the projection reports `unavailable` (no session).

### 6. Loading States
| State | Behavior |
|-------|----------|
| Loading | Every metric shows `--` (dash) |
| Empty / Unavailable | All values `--`; this is the "no authoritative event yet" state |
| Error | Metrics show `--`; a subtle error is surfaced (no fabricated value) |
| Market Closed | KPI bar freezes at last session values or shows `--` after session reset |
| Backend Unavailable | `--` placeholders; page should not show stale numbers |

### 7. User Interactions
- **Hover** on any metric → exact field name + source engine in a tooltip.
- **Click** Model → scroll to Model Accuracy / Version History.
- **Click** Active/Pending Patterns → scroll to Pattern Library.
- **Click** Learning Q / Promotion Q → scroll to the respective queue.

### 8. Backend Dependencies
```
LearningEngine (modelVersion, learningQueue, todayImprovements)
   │
   ▼
AnalyticsEngine (accuracy, confidence)
   │
   ▼
LibraryEngine (activePatterns, pendingPatterns, promotionQueue)
   │
   ▼
LearningService.get_summary() ──► KPI bar
```
The KPI bar is complete only after Analytics + Library + Learning snapshots exist.

### 9. KPIs
- **Accuracy color:** ≥90 green, ≥80 amber, else red. *(Present; thresholds assumed.)*
- **Confidence color:** ≥85 green, ≥70 amber, else red. *(Present; thresholds assumed.)*
- **Today** shown as `+N` (green). *(Present.)*
- **FLAG:** `todayImprovements` is passed through from `LEARNING_PROGRESS_EVENT`
  (`progress.today_improvements`). The definition of "an improvement" is owned by the
  Learning Engine and must be documented there.
- **FLAG:** `promotionQueue` is mapped from `promoted_patterns` (pass-through). The
  KPI label "Promotion Q" implies *pending* promotions, but the source field is
  `promoted_patterns` (already-promoted). This naming is ambiguous — must be clarified
  by the Library/Promotion owner.

### 10. Future Expansion
The strip is data-driven; add new KPIs (e.g., win rate, EV, feature drift) as new
projections without redesign. Add a sparkline per metric for trend context.

---

# SECTION 2 — Learning Pipeline

**Purpose of the section.** Explain the **end-to-end learning loop** the AI runs, and
visualize where each stage currently stands. It answers *"how does a trade become a
learned pattern, and where is the pipeline today?"*
This is the mental model for the whole page — every other section is a zoom into one
stage.

**Rendered by:** A conceptual pipeline visualization (not currently a separate widget;
the queues and library are the concrete stages).

## 2.1 Stage-by-stage definition

| Stage | What happens | Input | Output | Owner |
|-------|--------------|-------|--------|-------|
| **1. Trades** | Executed/closed positions are recorded | Execution Engine events | Trade records | Execution Engine (L9) |
| **2. Outcome** | The result of each trade (win/loss, P&L, R multiple) is resolved | Trade records | Resolved outcomes | Outcome Engine (L10) |
| **3. Dataset** | Outcomes + market context are assembled into a labeled training set | Resolved outcomes + features | Learning dataset | Learning Engine (L14) |
| **4. Feature Extraction** | Engineered features are (re)computed for the dataset | Feature store + dataset | Feature vectors | Feature Engineering (L4) |
| **5. Pattern Discovery** | Recurring feature→outcome relationships are detected | Feature vectors + outcomes | Discovered patterns | Pattern Engine (L12) |
| **6. Weight Update** | Model/feature/strategy weights are adjusted to reflect new evidence | Patterns + outcomes | Updated weights | Learning Engine (L14) WeightOptimizer |
| **7. Model Validation** | The updated model is validated for accuracy/calibration | Updated model | Validation metrics | Analytics Engine (L11) |
| **8. Production Promotion** | Validated patterns are promoted to live use | Validated patterns | Active patterns | Promotion Engine (L22) |

### Backend Dependency Chain (event ordering)
```
ExecutionEngine ─► OUTCOME_RESOLVED_EVENT ─► OutcomeEngine (L10)
   │
   ▼
FeatureEngineering (L4) ─► dataset/features
   │
   ▼
PatternDiscovery (L12) ─► PATTERN_DISCOVERED_EVENT
   │
   ▼
LearningManager/WeightOptimizer (L14) ─► LEARNING_QUALITY_EVENT, MODEL_UPDATED_EVENT
   │
   ▼
AccuracyEngine/CalibrationEngine (L11) ─► ANALYTICS_UPDATED_EVENT
   │
   ▼
PromotionEngine (L22) ─► PROMOTION (patterns promoted)
```
Each downstream stage depends on its upstream completing. The page must convey the
current stage of each step (waiting / running / complete) using the snapshot coverage
(`has_analytics`, `has_pattern_library`, `has_learning_progress`, etc.).

### KPIs / Flags
- **Pipeline completeness indicator:** derived from which authoritative snapshots exist
  (`LearningService.get_runtime()` exposes `has_*` flags). The page can show each stage
  as waiting/running/complete.
- **FLAG:** There is no explicit "per-stage progress" payload. The pipeline stage
  status must be inferred from snapshot presence — a new projection is recommended so
  the UI does not infer business meaning itself.

---

# SECTION 3 — Pattern Discovery

**Purpose of the section.** Show the **new patterns** the AI has discovered and their
quality. It answers *"what new recurring edge has the AI found?"* This is the "what
has the AI learned" evidence.

**Rendered by:** `PatternDiscoveryPanel` (searchable/filterable list of discovered
patterns).

---

## 3.1 PatternDiscoveryPanel (Pattern / Discovered / Occurrences / Confidence / Regime / Instrument / Strategy / Status)

### 1. Business Purpose
Surface newly discovered patterns with their occurrence count, confidence, regime,
instrument, and strategy context. Answers *"what is the AI discovering and how
confident is it in each discovery?"* and lets the user spot high-confidence emerging
patterns before they reach the queues.

### 2. Owner
**Pattern Engine** (L12, `PatternDiscovery`) — data projected by `LearningService.get_pattern_discovery()`.

### 3. Data Source
`GET /api/v2/learning/pattern-discovery` ← `PATTERN_DISCOVERED_EVENT` /
`PATTERN_LIBRARY_UPDATED_EVENT`.

### 4. Required Data Fields
```
patternName: string
discoveryTime: string
occurrences: number
confidence: number
marketRegime: string
instrument: string
strategy: string
currentStatus: 'New'|'Trending'|'Pending Promotion'
```

### 5. Refresh Strategy
**Polling** via `useLearningPolling` (short interval, 5–10s). Upstream is
event-driven on discovery.

### 6. Loading States
| State | Behavior |
|-------|----------|
| Loading (no data) | `Loading pattern discovery...` |
| Empty | Table with zero rows; `No patterns discovered` |
| Error | `Pattern discovery unavailable` (retained on error, no fabrication) |
| Market Closed | Discovery resets; shows empty until next session |
| Unavailable | `{status:'unavailable'}` → empty table |

### 7. User Interactions
- **Search** patterns by name (case-insensitive).
- **Filter** by status (All / New / Trending / Pending Promotion).
- **Drill-down** a pattern row → its detail (winning/failure conditions, Section 3.3).

### 8. Backend Dependencies
```
PatternDiscovery (L12) ─► PATTERN_DISCOVERED_EVENT
   │
   ▼
LearningService.get_pattern_discovery() ─► panel
```
Requires the pattern discovery snapshot to exist.

### 9. KPIs
- **Confidence color:** ≥90 green, ≥80 amber, else muted. *(Present; thresholds assumed.)*
- **Occurrences:** raw count. *(Present.)*
- **Status color:** New=blue, Trending=green, Pending Promotion=amber. *(Present.)*
- **FLAG:** "confidence" here is per-pattern discovery confidence (from the pattern
  payload). It is distinct from the model `confidenceScore` in the KPI bar. The source
  and scale must be documented by the Pattern Engine.

### 10. Future Expansion
Add per-pattern quality sparkline, a "winning/failure conditions" expandable detail,
and sortable columns — data-driven.

---

## 3.2 Pattern Quality / Frequency / Stability

### 1. Business Purpose
Quantify how *good*, *how often*, and *how stable* each discovered pattern is. These
three dimensions decide whether a pattern is a real edge or noise. Answers *"which
patterns are reliable enough to pursue?"*

### 2. Owner
**Pattern Engine** (L12) + **Analytics Engine** (L11) for quality metrics.

### 3. Data Source
Derived from pattern + accuracy + confidence snapshots (not currently a dedicated
widget — define as a projection).

### 4. Required Data Fields
```
pattern: string
qualityScore: number        (composite)
frequency: number           (occurrences / window)
stability: number           (consistency over time)
accuracy: number
winRate: number
profitFactor: number
```

### 5. Refresh Strategy
**Polling** (10s) or event-driven on pattern update.

### 6. Loading States
Standard loading / empty / error / unavailable.

### 7. User Interactions
- **Sort** by Quality / Frequency / Stability.
- **Drill-down** → pattern detail with the three decomposed metrics.

### 8. Backend Dependencies
```
PatternDiscovery (L12) ─► pattern count/frequency
AccuracyEngine (L11) ─► quality/accuracy
   │
   ▼
Projection (new) ─► pattern quality tile
```

### 9. KPIs
- **Quality Score:** **FLAG** — composite formula not defined on the page; must be
  owned by the Pattern/Analytics engine.
- **Frequency:** occurrences per unit time. **FLAG** — the window is not specified.
- **Stability:** **FLAG** — definition (e.g., variance of accuracy across windows)
  must be owned by the engine.

### 10. Future Expansion
Add a pattern-quality matrix (quality vs frequency) and a stability trend line.

---

## 3.3 Winning Conditions / Failure Conditions

### 1. Business Purpose
For each pattern, state the **conditions under which it wins and under which it
fails**. This is the explainability layer of pattern discovery — it answers *"when
should I trust this pattern and when should I avoid it?"*

### 2. Owner
**Explainability Engine** (L16) + **Pattern Engine** (L12).

### 3. Data Source
Explainability output over pattern outcomes (not currently rendered as a dedicated
widget — required).

### 4. Required Data Fields
```
pattern: string
winningConditions: string[]   (regime, feature ranges present on wins)
failureConditions: string[]   (regime, feature ranges present on losses)
confidence: number
```

### 5. Refresh Strategy
Event-driven on pattern update; low frequency.

### 6. Loading States
Standard; empty → "No conditions extracted yet".

### 7. User Interactions
- **Expand** a pattern → toggle Winning vs Failure conditions.
- **Hover** a condition → the feature/value it references.

### 8. Backend Dependencies
```
Pattern Engine (L12) ─► pattern
   │
   ▼
ExplainabilityEngine (L16) ─► winning/failure conditions
```

### 9. KPIs
- **FLAG:** condition extraction logic is owned by L16. The page renders the lists
  verbatim; no metric is computed.

### 10. Future Expansion
Add a "conditions coverage" %, and a drill into the underlying feature ranges.

---

# SECTION 4 — Strategy Evolution

**Purpose of the section.** Show how the AI's **strategies** are performing and
evolving. It answers *"which strategies are working, which are failing, and which are
being promoted or retired?"* This is the "what should change next" for the strategy
layer.

**Status:** **Not rendered** as a dedicated widget in the current page. The building
blocks exist in the backend (strategy layer, weight optimizer). Required widgets:

## 4.1 Strategy Performance
- **Purpose:** Rank strategies by their live/validated performance.
- **Owner:** **Analytics Engine** (L11) + **Strategy Engine** (L17).
- **Fields:** `strategy, totalTrades, winRate, profitFactor, avgReturn, sharpe, accuracy, status`.
- **Refresh:** Polling 10–30s / event-driven.
- **Loading:** standard; **Empty:** "No strategy performance"; **Error/Unavailable:** standard.

## 4.2 Best Strategies / Worst Strategies
- **Purpose:** Highlight the top and bottom performers to focus attention.
- **Owner:** **Analytics Engine** (L11) — ranking.
- **Fields:** `strategy, metric, rank, delta`.
- **Interaction:** click → strategy detail.

## 4.3 Improving Strategies / Degrading Strategies
- **Purpose:** Show strategies trending up/down to trigger review or promotion/retirement.
- **Owner:** **Learning Engine** (L14) WeightOptimizer (trend) + Analytics (metric deltas).
- **Fields:** `strategy, metricBefore, metricAfter, deltaPct, trend`.
- **KPI Flag:** improvement threshold is not defined on the page; must be owned by the engine.

## 4.4 Strategy Health
- **Purpose:** A composite health score per strategy (accuracy + stability + drawdown).
- **Owner:** **Analytics/Strategy Engine.**
- **Fields:** `strategy, healthScore, healthLabel (Healthy|Degrading|At Risk)`.
- **KPI Flag:** health formula must be defined by the engine.

## 4.5 Strategy Retirement / Strategy Promotion
- **Purpose:** Show which strategies are retired (degraded) vs promoted (validated).
- **Owner:** **Promotion Engine** (L22) + **Strategy Engine** (L17).
- **Fields:** `strategy, action (Promote|Retire), reason, effectiveDate, confidence`.
- **Interaction:** expand → evidence for promotion/retirement decision.

> **Flags:** Section 4 is **missing** from the current page. It is required to fully
> answer "what should change next." All metrics are engine-owned (L11/L14/L17/L22);
> the page only projects them.

---

# SECTION 5 — Feature Intelligence

**Purpose of the section.** Show which **features** drive the AI's decisions and how
they are evolving. It answers *"what is the AI paying attention to, and is that
changing (drifting)?"* This is critical for trust and for detecting model degradation.

**Rendered by:** `FeatureImportancePanel`.

---

## 5.1 FeatureImportancePanel (Feature / Importance / Direction / Trend)

### 1. Business Purpose
Rank features by their contribution to the AI's predictions, with direction and trend.
Answers *"which signals matter most, are they positive or negative drivers, and are
they becoming more or less important?"*

### 2. Owner
**Pattern Engine** (L12, `FeatureImportance`) — projected by `LearningService.get_feature_importance()`.

### 3. Data Source
`GET /api/v2/learning/feature-importance` ← `PATTERN_LIBRARY_UPDATED_EVENT` /
`PATTERN_DISCOVERED_EVENT` (`feature_importance` list).

### 4. Required Data Fields
```
feature: string
importance: number
contribution: number
direction: 'Positive'|'Negative'|'Neutral'
stability: number
trend: 'Rising'|'Falling'|'Stable'
```

### 5. Refresh Strategy
**Polling** (10s). Upstream event-driven on pattern/library update.

### 6. Loading States
Loading (no data) → `Loading feature importance...`; Empty → `No features`; Error/Unavailable → standard.

### 7. User Interactions
- **Sort** by importance descending (default).
- **Hover** a feature bar → exact importance %, contribution, stability.
- **Drill-down** a feature → how it is used and its trend history.

### 8. Backend Dependencies
```
FeatureEngineering (L4) ─► features
   │
   ▼
FeatureImportance (L12) ─► importance/contribution/direction/stability/trend
   │
   ▼
LearningService.get_feature_importance() ─► panel
```

### 9. KPIs
- **Importance bar width:** `importance / maxImportance * 100`. *(Present.)*
- **Direction color:** Positive=green, Negative=red, Neutral=muted. *(Present.)*
- **Trend color:** Rising=green, Falling=red, Stable=muted. *(Present.)*
- **FLAG:** `importance` and `contribution` are distinct fields; the page renders
  `importance` as the %. The relationship between them (and their scale) must be
  documented by the FeatureImportance engine.

### 10. Future Expansion
Add a feature-importance history chart, a drift overlay, and correlation grouping.

---

## 5.2 Feature Drift / Feature Correlation / Feature Stability / Feature Evolution

### 1. Business Purpose
Detect when the **distribution of features shifts** (drift), how features correlate,
how stable each feature is, and how importance evolves over time. Answers *"is the
market changing in a way that invalidates what the AI learned?"*

### 2. Owner
**Learning Engine** (L14, drift/stability) + **Pattern Engine** (L12, correlation/importance).

### 3. Data Source
Feature importance history + feature store distributions (not currently rendered as
dedicated widgets — required).

### 4. Required Data Fields
```
feature: string
driftScore: number
driftSeverity: 'Low'|'Moderate'|'High'
correlations: { feature, coefficient }[]
stability: number
importanceHistory: { date, importance }[]
```

### 5. Refresh Strategy
Polling 10–30s; drift recomputed on a slower cadence (e.g., daily/rolling).

### 6. Loading States
Standard; empty → "No drift data yet".

### 7. User Interactions
- **Toggle** matrix view (drift vs correlation vs evolution).
- **Drill-down** a feature → its importance history + drift trend.

### 8. Backend Dependencies
```
FeatureEngineering (L4) ─► feature distributions
   │
   ▼
LearningEngine (L14) ─► drift/stability
Pattern Engine (L12) ─► correlation/importance evolution
```

### 9. KPIs
- **Drift Score:** **FLAG** — formula (e.g., PSI / KL divergence) must be defined by
  the engine.
- **Correlation:** Pearson/Spearman coefficient — **FLAG** ownership.
- **Stability:** **FLAG** — variance-based metric, engine-owned.

### 10. Future Expansion
Add an automated drift alert and a "features at risk" callout — data-driven.

---

# SECTION 6 — Model Performance

**Purpose of the section.** The **quantitative health** of the AI's predictive model.
It answers *"how accurate is the model, how well calibrated, and is it improving
across versions?"* This is the "how has it improved" evidence.

**Rendered by:** `ModelAccuracyPanel` + `ConfidenceCalibrationPanel`.

---

## 6.1 ModelAccuracyPanel (Overall / 7 Day / 30 Day / Prediction / Bull / Bear / Neutral / Execution Accuracy + Accuracy Trend + Version History)

### 1. Business Purpose
Show model accuracy across horizons, directions, and execution, plus the accuracy
trend and version history. Answers *"is the model getting more or less accurate, in
which conditions, and across which versions?"*

### 2. Owner
**Analytics Engine** (L11, `AccuracyEngine`) — projected by `LearningService.get_model_accuracy()`.

### 3. Data Source
`GET /api/v2/learning/model-accuracy` ← `ANALYTICS_UPDATED_EVENT` (`accuracy` payload).

### 4. Required Data Fields
```
overallAccuracy: number
accuracy7Day: number
accuracy30Day: number
predictionAccuracy: number
bullAccuracy: number
bearAccuracy: number
neutralAccuracy: number
executionAccuracy: number
accuracyTrend: { date, accuracy }[]
rollingAccuracy: { window, accuracy }[]
versionComparison: { version, accuracy }[]
updatedAt: string
```

### 5. Refresh Strategy
**Polling** (10s). Upstream event-driven on analytics update.

### 6. Loading States
Loading (no accuracy) → `Loading model accuracy...`; Empty → `No accuracy data`;
Error/Unavailable → standard.

### 7. User Interactions
- **Hover** trend point → date + accuracy.
- **Hover** version → version + accuracy.
- **Sort** version history (optional).

### 8. Backend Dependencies
```
OutcomeEngine (L10) ─► resolved outcomes
   │
   ▼
AccuracyEngine (L11) ─► ANALYTICS_UPDATED_EVENT
   │
   ▼
LearningService.get_model_accuracy() ─► panel
```

### 9. KPIs
- **Color rule:** accuracy ≥90 green, else amber (overall/7d/30d/prediction). *(Present; threshold assumed.)*
- **Bull/Neutral/Execution** always blue/green by label. *(Present; cosmetic.)*
- **Bear** always red. *(Present; cosmetic.)*
- **FLAG:** The `executionAccuracy` field is in the contract but **not rendered** in
  the current panel (only 8 of the 9 metrics show). It should be surfaced for
  completeness.
- **FLAG:** Accuracy formulas (correct predictions / total) are passed through from
  L11 — the page must not re-derive. The engine must document the exact definition.

### 10. Future Expansion
Add a rolling-accuracy line chart, per-regime accuracy, and a version-diff delta.

---

## 6.2 Model Precision / Recall / F1

### 1. Business Purpose
Beyond accuracy, show the model's **precision** (how many predicted winners actually
won) and **recall** (how many real winners it caught). F1 balances both. Answers
*"is the model precise but missing opportunities, or broad but noisy?"*

### 2. Owner
**Analytics Engine** (L11, `AccuracyEngine`).

### 3. Data Source
Analytics snapshot classification metrics (not currently rendered — required).

### 4. Required Data Fields
```
precision: number
recall: number
f1: number
truePositive: number
falsePositive: number
trueNegative: number
falseNegative: number
```

### 5. Refresh Strategy
Polling on analytics update.

### 6. Loading States
Standard; empty → "No classification metrics".

### 7. User Interactions
- **Hover** → definition + confusion matrix counts.

### 8. Backend Dependencies
```
OutcomeEngine (L10) ─► labels
AccuracyEngine (L11) ─► precision/recall/F1
```

### 9. KPIs
- **Precision** = TP/(TP+FP); **Recall** = TP/(TP+FN); **F1** = 2·P·R/(P+R). **FLAG:**
  formulas are engine-owned; the page must not compute them.

### 10. Future Expansion
Add a confusion matrix tile and a precision-recall curve.

---

## 6.3 ConfidenceCalibrationPanel (Cal. Error / Overconfidence / Underconfidence + Calibration Table)

### 1. Business Purpose
Verify that the AI's **stated confidence matches reality**. A well-calibrated model
that says 90% should win ~90% of the time. Answers *"can I trust the AI's confidence
numbers, or is it over/underconfident?"* This is the trust anchor for the whole platform.

### 2. Owner
**Analytics Engine** (L11, `CalibrationEngine`) — projected by `LearningService.get_confidence_calibration()`.

### 3. Data Source
`GET /api/v2/learning/confidence-calibration` ← `ANALYTICS_UPDATED_EVENT` (`calibration` payload).

### 4. Required Data Fields
```
calibration: { predictedConfidence, actualSuccess, calibrationError, overconfidence, underconfidence }[]
overallCalibrationError: number   (ECE)
overconfidenceBias: number
underconfidenceBias: number
updatedAt: string
```

### 5. Refresh Strategy
**Polling** (10s). Upstream on analytics update.

### 6. Loading States
Loading (no calibration) → `Loading calibration...`; Empty → `No calibration data`;
Error/Unavailable → standard.

### 7. User Interactions
- **Hover** a calibration row → predicted vs actual and error.
- **Sort** by error (optional).

### 8. Backend Dependencies
```
OutcomeEngine (L10) ─► outcomes
   │
   ▼
CalibrationEngine (L11) ─► buckets + ECE + bias
   │
   ▼
LearningService.get_confidence_calibration() ─► panel
```
Note: `overconfidenceBias` / `underconfidenceBias` are in the frontend contract but
the service only passes `ece` (`overallCalibrationError`) and `buckets`. These two
bias fields are **not currently populated** — see KPI flag.

### 9. KPIs
- **Cal. Error color:** ≤3% green, ≤5% amber, else red. *(Present; thresholds assumed.)*
- **Overconfidence color:** ≤3% green, else red. *(Present.)*
- **Underconfidence color:** ≤3% green, else amber. *(Present.)*
- **Row error color:** |error|≤2 green, ≤5 amber, else red. *(Present.)*
- **Assessment:** overconfident → red, underconfident → amber, else Excellent (green). *(Present.)*
- **ECE:** `overallCalibrationError` = expected calibration error from L11. Passed
  through as `ece`. **FLAG:** `overconfidenceBias` and `underconfidenceBias` are part
  of the frontend contract but the service does not project them — they must be added.
  Their formulas (e.g., mean error where predicted>actual, and vice versa) are engine-owned.

### 10. Future Expansion
Add a calibration reliability diagram (predicted vs actual line) and a confidence-bin
histogram.

---

## 6.4 Expected Value / Brain Score Accuracy

### 1. Business Purpose
Show the AI's **expected value (EV)** performance and how accurate its **brain score**
ranking is. Answers *"is the AI's edge actually producing positive expected value, and
does its central score rank opportunities correctly?"*

### 2. Owner
**Analytics Engine** (L11) + **Probability Engine** (L6, BrainScore).

### 3. Data Source
Outcome + analytics premium (not currently rendered — required).

### 4. Required Data Fields
```
expectedValueActual: number
expectedValuePredicted: number
evError: number
brainScoreAccuracy: number
brainScoreCorrelation: number
```

### 5. Refresh Strategy
Polling on analytics/outcome update.

### 6. Loading States
Standard.

### 7. User Interactions
- **Hover** → EV calculation note / brain-score definition.

### 8. Backend Dependencies
```
OutcomeEngine (L10) ─► realized outcomes
ProbabilityEngine (L6) ─► predicted EV / brain score
AnalyticsEngine (L11) ─► accuracy of the score
```

### 9. KPIs
- **EV:** mean realized R multiple vs predicted. **FLAG:** formula ownership (L6/L11).
- **Brain Score Accuracy:** how often a higher brain score predicted a better outcome.
  **FLAG:** correlation/accuracy formula must be defined.

### 10. Future Expansion
Add an EV-over-time chart and a brain-score calibration curve.

---

# SECTION 7 — Trade Review

**Purpose of the section.** The **after-action review** of the AI's trades. It answers
*"did the AI win, why did it win/lose, and what did it miss (or falsely chase)?"*
This is the raw material for learning.

**Status:** **Not rendered** as a dedicated widget. The `OUTCOME_RESOLVED_EVENT`
cache (`LearningService._outcomes`, bounded to 5000) is the source. Required widgets:

## 7.1 Winning Trades / Losing Trades
- **Purpose:** List winning and losing trades with metrics.
- **Owner:** **Outcome Engine** (L10).
- **Fields:** `symbol, direction, entry, exit, pnl, rMultiple, outcome, duration, timestamp`.
- **Refresh:** Event-driven on outcome resolve; poll 10–30s.
- **Interactions:** filter by outcome, sort by P&L/R-multiple.

## 7.2 Why AI Won / Why AI Lost
- **Purpose:** Explain the contributing factors for each win/loss.
- **Owner:** **Explainability Engine** (L16).
- **Fields:** `predictionId, factors, regimeAtTime, featureContribution`.
- **Interaction:** expand a trade → contributing factors.

## 7.3 Counterfactual Analysis
- **Purpose:** Show what would have happened if the AI had acted differently (e.g.,
  held longer, taken a different size, or skipped the trade).
- **Owner:** **Outcome Engine** (L10) / **Backtest/Replay**.
- **Fields:** `predictionId, alternative, result, pnlDelta`.
- **Interaction:** toggle alternative scenarios.

## 7.4 Missed Opportunities
- **Purpose:** Show opportunities the AI did not take that would have been profitable.
- **Owner:** **Scanner/Probability Engine** (missed signals) + **Outcome Engine** (L10).
- **Fields:** `symbol, signalTime, missedSignal, wouldBePnl, reasonMissed`.
- **KPI Flag:** "missed" definition (below a probability threshold, or not allocated)
  must be owned by the scanner/allocation engine.

## 7.5 False Positives / False Negatives
- **Purpose:** Surface the specific errors: predicted win but lost (FP), and actual
  win not predicted (FN).
- **Owner:** **Analytics Engine** (L11) via confusion matrix; **Outcome Engine** (L10).
- **Fields:** `predictionId, type (FP|FN), symbol, predicted, actual, impact`.
- **KPI Flag:** FP/FN classification is the confusion-matrix output of L11.

> **Flags:** Section 7 is **missing** and is the highest-value "learning" content. All
> data already exists in the `OUTCOME_RESOLVED_EVENT` cache; the page needs projections
> of it.

---

# SECTION 8 — Weight Evolution

**Purpose of the section.** Show how the AI's **internal weights** change over time.
It answers *"what is the AI trusting more or less after learning?"* This makes the
learning process transparent and auditable.

**Status:** **Not rendered.** The `WeightOptimizer` (L14) is the owner. Required widgets:

## 8.1 Weight Changes
- **Purpose:** Log of weight updates (which weight, from→to, when, why).
- **Owner:** **Learning Engine** (L14, WeightOptimizer).
- **Fields:** `weightName, from, to, delta, trigger, timestamp`.
- **Refresh:** Event-driven on `LEARNING_QUALITY_EVENT`.

## 8.2 Feature Weight Drift
- **Purpose:** Show how feature weights shift across model versions.
- **Owner:** **Learning Engine** (L14).
- **Fields:** `feature, weightBefore, weightAfter, deltaPct, version`.

## 8.3 Strategy Weight Drift
- **Purpose:** Show how strategy-weights shift (which strategies gain/lose trust).
- **Owner:** **Learning Engine** (L14).
- **Fields:** `strategy, weightBefore, weightAfter, deltaPct, version`.

## 8.4 Brain Weight Drift
- **Purpose:** Show how the brain-score component weights evolve.
- **Owner:** **Probability Engine** (L6, BrainScore) + **Learning Engine** (L14).
- **Fields:** `brainComponent, weightBefore, weightAfter, deltaPct`.

### Backend Dependencies (all)
```
LearningEngine/WeightOptimizer (L14) ─► weight snapshots
ProbabilityEngine (L6) ─► brain weights
   │
   ▼
Projection (new) ─► weight evolution tiles
```

### KPIs / Flags
- **Delta:** `weightAfter − weightBefore` rendered with sign. **FLAG:** the trigger
  reasoning for each weight change must come from L14 (not inferred by the page).

---

# SECTION 9 — Knowledge Base

**Purpose of the section.** The AI's **accumulated memory and institutional
knowledge**. It answers *"what does the AI know, across patterns, regimes, and market
behaviour?"* This is the durable asset the AI has built through learning.

**Rendered by:** `PatternLibraryPanel` (the concrete knowledge base) + other library assets.

---

## 9.1 PatternLibraryPanel (Pattern / Category / Regime / Occurrences / Accuracy / Confidence / Version / Status)

### 1. Business Purpose
The **canonical library** of all patterns the AI has learned and their current
validation status. Answers *"what is the AI's full inventory of learned patterns, and
which are active, promoted, retired, or candidates?"*

### 2. Owner
**Library Engine** (L13, `PatternLibrary`) — projected by `LearningService.get_pattern_library()`.

### 3. Data Source
`GET /api/v2/learning/pattern-library?page&pageSize` ← `PATTERN_LIBRARY_UPDATED_EVENT`.

### 4. Required Data Fields
```
patternName: string
category: string
marketRegime: string
occurrences: number
accuracy: number
confidence: number
profitFactor: number
version: string
status: 'Promoted'|'Active'|'Candidate'|'Retired'|'Archived'
createdAt: string
updatedAt: string
totalCount / page / pageSize / totalPages
```

### 5. Refresh Strategy
**Polling** via `usePatternLibrary` (10s interval, fetches page 1). Upstream
event-driven on library update.

### 6. Loading States
Loading (no data) → `Loading pattern library...`; Empty → `0 patterns`; Error/Unavailable → standard.

### 7. User Interactions
- **Search** by pattern name.
- **Filter** by status (Promoted / Active / Candidate / Retired).
- **Pagination** (page 1 shown by default; page controls).
- **Drill-down** a pattern → full detail (conditions, history, version).

### 8. Backend Dependencies
```
PatternDiscovery (L12) ─► discovered patterns
PatternVersioning (L13) ─► version
   ▼
PatternLibrary (L13) ─► PATTERN_LIBRARY_UPDATED_EVENT
   ▼
LearningService.get_pattern_library() ─► panel
```

### 9. KPIs
- **Accuracy color:** ≥85 green, else amber. *(Present; threshold assumed.)*
- **Confidence color:** ≥85 green, else amber. *(Present.)*
- **Status color:** Promoted=green, Active=blue, Candidate=amber, Retired=red,
  Archived=muted. *(Present.)*
- **FLAG:** The full `profitFactor` field is in the contract but **not rendered** in
  the current table. It should be added for pattern quality comparison.
- **FLAG:** `category` defaults to "Technical" and `marketRegime` defaults to "NORMAL"
  when not provided by the engine — these are engine defaults, not page inferences.

### 10. Future Expansion
Add advanced filters (category/regime), sortable columns, and a pattern detail drawer.

---

## 9.2 Market Memory / Historical Regimes / Institutional Behaviour

### 1. Business Purpose
The AI's **long-term memory** of market regimes and institutional behaviour, used to
contextualize current patterns. Answers *"what similar situations has the AI seen
before, and how did they resolve?"*

### 2. Owner
**Learning Engine** (L14, adaptive memory) + **Pattern Engine** (L12, market_behavior).

### 3. Data Source
Historical regime/behaviour store (not currently rendered — required).

### 4. Required Data Fields
```
memoryEntry: string
regime: string
historicalOutcome: string
behaviorPattern: string
occurrences: number
similarityToCurrent: number
```

### 5. Refresh Strategy
Polling 30s / event-driven on memory update.

### 6. Loading States
Standard; empty → "No memory yet".

### 7. User Interactions
- **Filter** by regime/behaviour.
- **Drill-down** → historical examples.

### 8. Backend Dependencies
```
LearningEngine (L14) ─► memory
PatternEngine (L12, market_behavior) ─► historical regimes
```

### 9. KPIs
- **FLAG:** "similarityToCurrent" is a new metric owned by the engine.

### 10. Future Expansion
Add a memory timeline and regime-memory heatmap.

---

## 9.3 Failure Library / Success Library

### 1. Business Purpose
Curated libraries of what **failed** and what **succeeded**, so the AI (and user) can
avoid repeating mistakes and reinforce wins. Answers *"what should the AI never do
again, and what should it double down on?"*

### 2. Owner
**Pattern Engine** (L12) + **Outcome Engine** (L10) + **Explainability Engine** (L16).

### 3. Data Source
Outcome + pattern conditions (not currently rendered — required).

### 4. Required Data Fields
```
entry: string
type: 'Success'|'Failure'
pattern: string
condition: string
occurrences: string
avgOutcome: number
lesson: string   (from L16)
```

### 5. Refresh Strategy
Event-driven on outcome/pattern update.

### 6. Loading States
Standard; empty → "No failures recorded" / "No successes recorded".

### 7. User Interactions
- **Toggle** Success / Failure library.
- **Drill-down** → the underlying pattern and conditions.

### 8. Backend Dependencies
```
OutcomeEngine (L10) ─► outcomes
ExplainabilityEngine (L16) ─► lesson
Pattern Engine (L12) ─► classification into success/failure
```

### 9. KPIs
- **FLAG:** success/failure classification and the "lesson" text are engine-owned.

### 10. Future Expansion
Add severity/impact weighting and a "lessons applied" tracker.

---

# SECTION 10 — Promotion Pipeline

**Purpose of the section.** Show the **path from a newly discovered pattern to a
promoted, production pattern**. It answers *"what is ready to go live, and what must
happen before it does?"* This enforces the "what should change next" governance.

**Rendered by:** `LearningQueuePanel` (pending learning) + `PromotionQueuePanel` (ready
for promotion).

---

## 10.1 The promotion journey (stage by stage)

| Stage | What happens | Input | Output | Owner |
|-------|--------------|-------|--------|-------|
| **1. New Pattern** | A pattern is discovered | PatternDiscovery (L12) | New pattern (status=New) | Pattern Engine (L12) |
| **2. Shadow Strategy** | The pattern runs in shadow (no live capital) alongside live | New pattern + market data | Shadow results | Strategy Engine (L17) |
| **3. Paper Trading** | The pattern trades on paper to accumulate samples | Shadow results | Paper P&L | Execution/Simulation |
| **4. Performance Validation** | Accuracy/win rate/EV validated against thresholds | Paper results | Performance metrics | Analytics Engine (L11) |
| **5. Risk Validation** | Risk/position sizing validated | Performance + risk model | Risk approval | Risk Engine (L8) |
| **6. Production Approval** | Pattern is approved and promoted to live | Risk approval | Promoted pattern (status=Promoted) | Promotion Engine (L22) |

### Main flow
```
New Pattern (L12)
   ▼
LearningQueuePanel ← LEARNING_PROGRESS_EVENT (samples being collected)
   ▼
PromotionQueuePanel ← patterns ready (accuracy/win/risk meet threshold)
   ▼
Production Approval (L22) ─► Pattern Library status = Promoted
```

### Backend Dependency Chain
```
PatternDiscovery (L12) ─► New Pattern
   ▼
LearningManager (L14) ─► LEARNING_PROGRESS_EVENT (queue)
   ▼
AnalyticsEngine (L11) ─► performance validation
   ▼
RiskEngine (L8) ─► risk validation
   ▼
PromotionEngine (L22) ─► production approval
```

---

## 10.2 LearningQueuePanel (Pattern / Confidence / Progress / Est. Complete / Status)

### 1. Business Purpose
Show patterns **still collecting samples** before they can be validated. Answers
*"what is the AI currently learning, and how far along is it?"* This is the "learning
in progress" stage.

### 2. Owner
**Learning Engine** (L14, `LearningManager`) — projected by `LearningService.get_learning_queue()`.

### 3. Data Source
`GET /api/v2/learning/learning-queue` ← `LEARNING_PROGRESS_EVENT`.

### 4. Required Data Fields
```
pattern: string
currentConfidence: number
requiredSamples: number
collectedSamples: number
learningProgress: number   (0–100)
estimatedCompletion: string
currentStatus: string
```

### 5. Refresh Strategy
**Polling** (10s). Upstream event-driven on progress.

### 6. Loading States
Loading (no data) → `Loading learning queue...`; Empty → `No patterns in learning`;
Error/Unavailable → standard.

### 7. User Interactions
- **Hover** progress → collected/required samples.
- **Sort** by confidence / progress.

### 8. Backend Dependencies
```
LearningManager (L14) ─► LEARNING_PROGRESS_EVENT
   ▼
LearningService.get_learning_queue() ─► panel
```

### 9. KPIs
- **Confidence color:** ≥80 green, ≥60 amber, else red. *(Present; thresholds assumed.)*
- **Progress color:** ≥80 green, ≥50 amber, else blue. *(Present.)*
- **Progress bar width:** `learningProgress`%. *(Present.)*
- **FLAG:** `learningProgress` is passed through from the engine. The exact formula
  (collected/required samples) is engine-owned; the page must not compute it.

### 10. Future Expansion
Add an ETA estimate and a "stalled" indicator for patterns not progressing.

---

## 10.3 PromotionQueuePanel (Pattern / Acc / Conf / Win Rate / Risk / Status / Approval)

### 1. Business Purpose
Show patterns **ready for production promotion**, with their validation metrics and
approval status. Answers *"what is ready to go live, and has it been approved?"* This
is the final governance gate.

### 2. Owner
**Promotion Engine** (L22) / **Library Engine** (L13) — projected by `LearningService.get_promotion_queue()`.

### 3. Data Source
`GET /api/v2/learning/promotion-queue` ← patterns with `status=CANDIDATE` from
`PATTERN_LIBRARY_UPDATED_EVENT` / `PATTERN_DISCOVERED_EVENT`.

### 4. Required Data Fields
```
pattern: string
accuracy: number
confidence: number
winRate: number
profitFactor: number
risk: number
promotionStatus: 'Ready'|'Waiting'|'Rejected'|'Promoted'
approvalStatus: 'Approved'|'Pending'|'Review'|'Rejected'
```

### 5. Refresh Strategy
**Polling** (10s). Upstream event-driven on library/promotion update.

### 6. Loading States
Loading (no data) → `Loading promotion queue...`; Empty → `No patterns awaiting
promotion`; Error/Unavailable → standard (the service returns "promotion queue not
published" unless the source carries `promotionQueue`/`promotion_queue`).

### 7. User Interactions
- **Hover** → metric detail.
- **Drill-down** → pattern detail + validation evidence.
- **Sort** by accuracy / risk.

### 8. Backend Dependencies
```
PatternDiscovery/Library (L12/L13) ─► candidate patterns
AnalyticsEngine (L11) ─► accuracy/winRate
RiskEngine (L8) ─► risk
PromotionEngine (L22) ─► promotionStatus + approvalStatus
   ▼
LearningService.get_promotion_queue() ─► panel
```

### 9. KPIs
- **Accuracy color:** ≥85 green, else amber. *(Present; threshold assumed.)*
- **Confidence color:** ≥85 green, else amber. *(Present.)*
- **Win Rate color:** ≥70 green, else amber. *(Present; threshold assumed.)*
- **Risk color:** ≥20 red, ≥15 amber, else green. *(Present; thresholds assumed.)*
- **Promotion Status color:** Ready=green, Waiting=amber, Rejected=red, Promoted=blue. *(Present.)*
- **Approval Status color:** Approved=green, Pending=amber, Review=blue, Rejected=red. *(Present.)*
- **FLAG:** This is the only widget whose data source is **currently fragile** — the
  service only returns the queue if the source payload carries a `promotionQueue` or
  `promotion_queue` field verbatim. The Promotion Engine (L22) must publish a canonical
  promotion snapshot for this widget to be reliable.

### 10. Future Expansion
Add approval actions (approve/reject) and a promotion history log.

---

# SECTION 11 — AI Self Review

**Purpose of the section.** The AI's **own reflective summary** of its learning. It
answers the page's core question in narrative form: *"what changed, what improved,
what degraded, what surprised me, and what should I learn next?"*

**Rendered by:** `LearningInsightsPanel` (translatable to the five self-review prompts).

---

## 11.1 LearningInsightsPanel (Model Version / Confidence / Today's Learning / Summary / Recommendation / Key Factors)

### 1. Business Purpose
Provide an authoritative, explainable narrative of the AI's recent learning state.
Answers *"in one reading, what is the AI learning, how confident is it, and what does
it recommend next?"* This is the interpretive layer on top of the raw metrics.

### 2. Owner
**Explainability Engine** (L16) + **Learning Engine** (L14) — projected by `LearningService.get_insights()`.

### 3. Data Source
`GET /api/v2/learning/insights` ← `LEARNING_QUALITY_EVENT`, `MODEL_UPDATED_EVENT`,
`ANALYTICS_UPDATED_EVENT`.

### 4. Required Data Fields
```
modelVersion: string
todayLearning: string
currentRecommendation: string
summary: string
confidence: number
factors: string[]
updatedAt: string
```

### 5. Refresh Strategy
**Polling** (10s). Upstream event-driven on quality/model update.

### 6. Loading States
Loading (no summary) → `Loading insights...`; Empty → `No insights available`;
Error/Unavailable → standard (no fabricated narrative).

### 7. User Interactions
- **Hover** confidence badge → exact confidence %.
- **Read** the recommendation; **drill** → the underlying factors.

### 8. Backend Dependencies
```
LearningEngine (L14) ─► LEARNING_QUALITY_EVENT (quality, recommendation, factors)
ModelVersionManager (L14) ─► MODEL_UPDATED_EVENT (version)
ExplainabilityEngine (L16) ─► narrative/explanation
   ▼
LearningService.get_insights() ─► panel
```

### 9. KPIs
- **Confidence badge:** ≥90 High, ≥75 Moderate, else Low. *(Present; thresholds assumed.)*
- **Confidence color:** green/amber by badge. *(Present.)*
- **FLAG:** The narrative fields (`todayLearning`, `summary`, `currentRecommendation`,
  `factors`) must be **authoritatively generated** by L14/L16 and passed through. The
  page must never compose them. If the engine does not publish them, the panel shows
  empty (not generated text).

### 10. Future Expansion
Map the five self-review prompts to explicit fields:
- **What changed today?** → `todayLearning`
- **What improved?** → summary/factors (improvement deltas)
- **What degraded?** → quality note (degradation)
- **What surprised AI?** → unexpected outcomes (from L16)
- **What should AI learn next?** → `currentRecommendation`
Add dedicated fields so the five questions are unambiguously surfaced.

---

## 11.2 Mapping the five Self-Review questions to data (explicit requirements)

| Prompt | Required Display | Owner | Status |
|--------|------------------|-------|--------|
| **What changed today?** | A dated summary of today's learning events | Learning Engine (L14) | Partial — `todayImprovements` (count) + `todayLearning` (narrative) |
| **What improved?** | Deltas of accuracy/confidence/weights/EV | Analytics (L11) + Learning (L14) | Partial — accuracy/calibration panels; no explicit "delta" summary |
| **What degraded?** | Degradation deltas + warning | Analytics (L11) + Learning (L14) | **Missing** — no dedicated degradation callout |
| **What surprised AI?** | Unexpected outcomes / model surprises | Explainability (L16) + Outcome (L10) | **Missing** |
| **What should AI learn next?** | Prioritized next learning targets | Learning Engine (L14) | Partial — `currentRecommendation` |

**Recommendation:** Add a dedicated "AI Self Review" panel that renders these five
fields explicitly, each fed by its owning engine, so the page directly answers its
core question with no inference.

---

# 12. Cross-Section Data Flow & Refresh Summary

```
ExecutionEngine (L9) ─► trades
   ▼
OutcomeEngine (L10) ─► OUTCOME_RESOLVED_EVENT ─► outcomes cache
   ▼
FeatureEngineering (L4) ─► features
   ▼
PatternDiscovery (L12) ─► PATTERN_DISCOVERED_EVENT ─► discovered patterns
   ▼
LearningManager/WeightOptimizer (L14) ─► LEARNING_PROGRESS_EVENT / LEARNING_QUALITY_EVENT / MODEL_UPDATED_EVENT
   ▼
AccuracyEngine / CalibrationEngine (L11) ─► ANALYTICS_UPDATED_EVENT
   ▼
PatternLibrary (L13) ─► PATTERN_LIBRARY_UPDATED_EVENT
   ▼
PromotionEngine (L22) ─► production promotion
   │
   ▼
LearningService (projection read-model) ─► 9 REST endpoints
   │
   ▼
AI Learning Page (renders only, polls the projection)
```

### Refresh strategy by widget
| Widget | Strategy | Effective interval |
|--------|----------|--------------------|
| LearningKPIBar | Polling | 5–10s |
| PatternDiscovery | Polling | 5–10s |
| LearningQueue | Polling | 5–10s |
| PromotionQueue | Polling | 5–10s |
| ModelAccuracy | Polling | 5–10s |
| ConfidenceCalibration | Polling | 5–10s |
| FeatureImportance | Polling | 5–10s |
| PatternLibrary | Polling (page 1) | 10s |
| LearningInsights | Polling | 5–10s |
| (New) Timeline / Self Review | Event-driven | On event |

> All widgets **poll the projection**; the projection is **event-driven** from the
> engines. This two-layer design means the page never needs streaming — it reads the
> latest cached authoritative snapshot.

---

# 13. Missing-Formula & Assumption Register

| # | Metric | Status | Required Owner |
|---|--------|--------|----------------|
| 1 | Accuracy / precision / recall / F1 definitions | Not exposed | Analytics Engine (L11) |
| 2 | ECE / overconfidenceBias / underconfidenceBias | Over/under bias not projected | Analytics Engine (L11) |
| 3 | Feature importance vs contribution scale | Ambiguous | Pattern Engine (L12) |
| 4 | Feature drift / stability / correlation | Missing entirely | Learning Engine (L14) / Pattern Engine (L12) |
| 5 | Pattern quality / frequency / stability | Missing entirely | Pattern + Analytics |
| 6 | Winning / failure conditions | Missing entirely | Explainability Engine (L16) |
| 7 | Strategy performance / health / promotion·retirement | Missing entirely | Analytics / Strategy / Promotion |
| 8 | EV / Brain Score accuracy | Missing entirely | Analytics (L11) / Probability (L6) |
| 9 | Trade review (win/loss/why/counterfactual/missed/FP/FN) | Missing entirely | Outcome (L10) / Explainability (L16) / Analytics (L11) |
| 10 | Weight evolution (feature/strategy/brain) | Missing entirely | Learning Engine (L14) / Probability (L6) |
| 11 | Promotion queue canonical snapshot | Fragile (verbatim key) | Promotion Engine (L22) |
| 12 | AI Self Review 5 questions | Partial (only recommendation/narrative) | Learning (L14) / Explainability (L16) |
| 13 | `todayImprovements` definition | Not exposed | Learning Engine (L14) |
| 14 | `promotionQueue` vs `promotedPatterns` naming | Ambiguous | Library / Promotion |
| 15 | `executionAccuracy` field | In contract, not rendered | Analytics Engine (L11) |
| 16 | `profitFactor` field | In contract, not rendered | Pattern Library (L13) |

---

# 14. Final Definition

The **AI Learning page** is the AI's **self-improvement center**. It must answer
*"What has the AI learned, how has it improved, and what should change next?"* by:

1. **Stating learning health** (accuracy, confidence, counts, today's gains) —
   Section 1.
2. **Explaining the learning loop** from trades to production promotion — Section 2.
3. **Showing newly discovered patterns and their quality/conditions** — Section 3.
4. **Tracking strategy evolution** (best/worst/improving/degrading, promotion/
   retirement) — Section 4 (to be added).
5. **Revealing feature intelligence** (importance, drift, correlation, evolution) —
   Section 5.
6. **Quantifying model performance** (accuracy, precision/recall/F1, calibration,
   EV, brain-score accuracy) — Section 6.
7. **Reviewing trades** (wins/losses, why, counterfactuals, missed, FP/FN) —
   Section 7 (to be added).
8. **Showing weight evolution** (feature/strategy/brain weight drift) — Section 8
   (to be added).
9. **Curating the knowledge base** (pattern library, market memory, regimes,
   institutional behaviour, success/failure libraries) — Section 9.
10. **Governing the promotion pipeline** (shadow → paper → validation → approval) —
    Section 10.
11. **Providing an AI self-review** (what changed / improved / degraded / surprised /
    what to learn next) — Section 11.

Every value is a **single-owner projection** of an authoritative engine event. The
page never computes accuracy, calibration, importance, weights, or narratives — it
renders the AI's learning state and progress, and it explicitly shows an
"unavailable" state rather than fabricating data when an engine has not yet produced
an answer.
