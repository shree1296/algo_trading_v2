# PHASE 2C — LEARNING INPUT AUDIT

**Scope:** Identify all current consumers of DecisionTrace, DecisionState,
CapitalAllocationResult, execution results, trade outcomes, PnL, signals, predictions.
Determine whether Learning consumes the canonical DecisionTrace or reconstructs decision
information from other sources.
**Constraint:** Audit-only. NO Learning wiring.

---

## 1. CONSUMERS FOUND

| Consumer | File | Consumes | Classification |
|---|---|---|---|
| `LearningDatasetBuilder` | `layer10_outcomes/learning_dataset_builder.py` | prediction + evaluation | **REGISTERED / NOT INVOKED / DEAD RUNTIME PATH** |
| `LearningManager` | `layer14_learning/learning_manager.py` | analytics/pattern-derived metrics | **DUPLICATE_RECONSTRUCTION** (does not consume DecisionTrace) |
| `LearningRuntime` | `layer14_learning/learning_runtime.py` | reads analytics/patterns | **RESEARCH / PERSISTENCE** |
| `AdaptiveLearning` | `layer14_learning/adaptive_learning.py` | probability/analytics | **RESEARCH** |
| `LearningService` | `services/learning_service.py` | analytics, patterns, research | **RESEARCH / API projection** |
| `LearningRepository` | `storage/learning_repository.py` | analytics/pattern records | **PERSISTENCE** |
| `LearningRegistry` | `layer14_learning/learning_registry.py` | registry | **PERSISTENCE** |
| `PatternDiscovery` | `layer12_patterns/pattern_discovery.py` | scanner/outcome stats | **RESEARCH** |
| `PatternManager` | `layer12_patterns/pattern_manager.py` | market behavior | **RESEARCH** |
| `CalibrationEngine` | `layer11_analytics/calibration_engine.py` | EVRepository records | **RESEARCH** |
| `AccuracyEngine` | `layer11_analytics/accuracy_engine.py` | analytics | **RESEARCH** |
| `PerformanceEngine` | `layer11_analytics/performance_engine.py` | analytics/outcomes | **RESEARCH** |
| `BacktestProjectionService` | `services/backtest_projection_service.py` | EVRepository | **RESEARCH** |
| `ResearchRuntime` | `layer21_research/research_runtime.py` | market memory | **RESEARCH** |

---

## 2. DECISIONTRACE AS CANONICAL INPUT TO LEARNING

**Does Learning consume the canonical `DecisionTrace`?**

**NO.** Reviewing the Layer 14 learning stack and the analytics/calibration engines:

- `LearningManager` / `LearningRuntime` / `AdaptiveLearning` consume **analytics-derived
  metrics** (accuracy, calibration, pattern statistics, market behavior) — **not** the
  `DecisionTrace`.
- `CalibrationEngine` reads `EVRepository` records (which embeds a `DecisionTrace` in
  `ExpectedValueResult.to_dict()`), so it is the **closest** canonical consumer — but it
  reads the persisted EV record, not the live decision/execution lineage.
- `LearningDatasetBuilder` *would* consume `prediction + evaluation`, but it is **never
  invoked** in the runtime.

---

## 3. RECONSTRUCTION vs CANONICAL

| Concern | Classification |
|---|---|
| Learning consumes canonical DecisionTrace | **MISSING** — no runtime learning path consumes the DecisionTrace |
| Learning reconstructs decision info from other sources | **DUPLICATE_RECONSTRUCTION** — LearningManager reconstructs signal/decision context from analytics/pattern/metrics rather than the canonical trace |
| CalibrationEngine reads EVRepository (embeds DecisionTrace) | **CANONICAL_CONSUMER (read path)** — the only place the persisted DecisionTrace feeds calibration |
| LearningDatasetBuilder (prediction + evaluation) | **REGISTERED / NOT INVOKED / DEAD RUNTIME PATH** |
| Research/backtest reads EVRepository | **RESEARCH** |
| Analytics/metrics | **RESEARCH / PERSISTENCE** |

---

## 4. LEARNABLE INPUT COVERAGE

The platform's analytics/calibration layer can derive **win-rate / accuracy / calibration**
from EV records and outcomes, but there is **no runtime path** that assembles a complete
learning record from `DecisionTrace + Execution + Outcome`.

---

## 5. VERDICT

- `LearningDatasetBuilder` is **registered but has zero live invocation paths**
  (REGISTERED / NOT INVOKED / DEAD RUNTIME PATH).
- `LearningManager` / `AdaptiveLearning` reconstruct decision context from analytics/pattern
  metrics rather than the canonical `DecisionTrace` (DUPLICATE_RECONSTRUCTION).
- The only canonical DecisionTrace consumer is `CalibrationEngine` on the **read/EVRepository**
  path — not the live execution lineage.

No learning wiring is performed in this phase.
