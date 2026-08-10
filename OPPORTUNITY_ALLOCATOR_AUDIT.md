# OPPORTUNITY_ALLOCATOR AUDIT — Phase 2A

**Purpose:** Determine whether `OpportunityAllocator` is a proper orchestration /
ranking component (PASS) or has drifted into a duplicate intelligence engine (FAIL).
**Status:** `PASS` — it consumes EV from the EV Engine and ranks; it does NOT
recompute EV, probability, risk, confidence, features, signals, or prediction.

---

## 1. INSPECTION

| | |
|---|---|
| File | `backend_v2/layer19_capital/opportunity_allocator.py` |
| Class | `OpportunityAllocator` |
| Producer | `rank_all(payload)` (line 42), `prioritize(payload)` (line 76) |
| Dependency | `self.ev_engine = ev_engine or EVEngine()` (line 30) |

### What it does (from code)

1. Reads `payload["opportunities"]` (line 50).
2. For each opportunity calls `self.ev_engine.enrich(item)` (line 60) — **the EV
   Engine computes EV; this class does NOT**.
3. Sorts by `(expected_value, confidence)` descending (lines 62-66) — EV-first
   ranking.
4. `prioritize` returns the top-5 ranked (line 78-80).

### What it DOES NOT do (no code evidence)

- ❌ Does NOT compute EV (no EV formula present)
- ❌ Does NOT compute probability (no probability math)
- ❌ Does NOT compute risk
- ❌ Does NOT compute confidence
- ❌ Does NOT compute brain score
- ❌ Does NOT build market regime / features / signals / prediction

It has no intelligence formula of its own — only reads `expected_value`/`confidence`
that the EV Engine wrote.

---

## 2. TARGET vs ACTUAL

### Target
```
Scoring engines
      ↓
Scored Opportunities
      ↓
OpportunityAllocator   ← orchestration / ranking only
      ↓
Competition / Ranking
      ↓
AllocationPlan
```

### Actual (code-backed)
```
Scanners (Layer 5) ──► Candidates
Probability (Layer 6) ──► probability / confidence / brain_score
SignalEngine (Layer 7) ──► raw signal (BUY/SELL/NEUTRAL)
EVEngine (Layer 19) ──► ExpectedValueResult (EV, decision)
        └─────► OpportunityAllocator.rank_all()  ← reads EV, sorts
                   └─────► ranked/EVector ranks
```

OpportunityAllocator sits at the "Competition / Ranking" boundary — it ranks by the
EV that the EV Engine produced. It does not perform capital competition itself
(that is CapitalCompetition) and does not construct an AllocationPlan (that is
CapitalEngine / CapitalCompetition). Its output feeds those.

---

## 3. VERDICT

| Criterion | Verdict | Evidence |
|---|---|---|
| Receives already-scored opportunities | ✅ PASS | reads `payload["opportunities"]` |
| Ranks opportunities | ✅ PASS | sorts by `expected_value` |
| Compares opportunities | ✅ PASS | sorting comparator |
| Performs capital competition | ✅ NO (correct) | delegates to CapitalCompetition/CapitalEngine |
| Constructs allocation plans | ✅ NO (correct) | only ranked list; capital is added by CapitalCompetition |
| Improperly calculates EV/probability/risk/confidence/brain/regime/features/signals/prediction | ✅ NO | no such code |

**OpportunityAllocator is a proper orchestration/ranking component. It is NOT a
second intelligence engine.**

---

## 4. VIOLATIONS / RISKS

| # | Severity | Finding |
|---|---|---|
| OA1 | P3 | `prioritize` silently truncates to 5 (`ranked[:5]`) — a presentational default embedded in a "business" class; acceptable but should be documented |
| OA2 | P3 | It depends on `EVEngine`'s `enrich` writing `expected_value`/`expectedValue`/`decision`/`decision_state` into the item dict — an implicit contract that should be protected by a validator (an "enricher" side-effect not visible in the signature) |

---

## 5. RECOMMENDED REMEDIATION (audit-only)

1. **P3** — No functional change needed. Optionally document `prioritize`'s top-5
   default.
2. **P3** — Add an architecture validator asserting `OpportunityAllocator`
   (a) calls `EVEngine` for EV and (b) contains no EV/probability/risk formula.
3. **P3** — Consider making the `enrich` side-effect explicit (e.g. `enrich` returns
   a typed `ExpectedValueResult` alongside the enriched item) to avoid future drift.

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/layer19_capital/opportunity_allocator.py` | Correct; leave intact | None |
| `backend_v2/layer19_capital/ev_engine.py` | Used by allocator; leave intact | None |
| `backend_v2/layer19_capital/capital_competition.py` | Delegates from allocator; leaving intact | None |

