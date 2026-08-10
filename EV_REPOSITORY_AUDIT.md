# EV REPOSITORY AUDIT — Phase 2A

**Purpose:** Determine whether `EVRepository` is persistence-only or performs domain
mathematics.
**Status:** `PASS` — `EVRepository` is persistence-oriented. It does NOT compute EV.
Its only "math" is aggregation of stored records (win_rate / avg_win / avg_loss),
which is calibration statistics, not EV formula mathematics.

---

## 1. INSPECTION

| | |
|---|---|
| File | `backend_v2/layer19_capital/ev_repository.py` |
| Class | `EVRepository` |
| Constructor | in-memory append-only store `_records`, `_by_opportunity` |

### Methods

| Method | Responsibility | Classification |
|---|---|---|
| `save(record)` | persist an EV record; returns `record_id` | persistence |
| `recent(limit)` | return most recent records | query |
| `for_opportunity(id)` | records for an opportunity | query |
| `history_stats()` | aggregate stored records → win_rate / avg_win / avg_loss | **aggregation (NOT EV computation)** |
| `count()` | number of records | query |

### Explicit search for EV/math methods

| Pattern | Found? |
|---|---|
| `calculate()` | ❌ |
| `recalculate()` | ❌ |
| `refresh_ev()` | ❌ |
| `update_expected_value()` | ❌ |
| `derive_score()` | ❌ |
| `compute_ev()` | ❌ |
| `calculate_ev()` | ❌ |

**No method computes, derives, refreshes, or recomputes EV.** The EV formula lives
only in `EVEngine.compute_ev`. `EVRepository.history_stats()` computes
win_rate / avg_win / avg_loss from *stored* records — this is calibration
aggregation feeding Learning (L14) / Research (L21), and is explicitly documented
as aggregation, not EV mathematics.

---

## 2. DOES IT PERFORM DOMAIN MATHEMATICS?

**No EV mathematics.** The only computation is:
```
win_rate   = wins / total
avg_win    = mean(average_win) over wins
avg_loss   = mean(average_loss) over losses
positive_ev_ratio = count(ev>0) / total
```
These are **statistics over persisted EV outcomes**, not the expectancy formula.
They are legitimate repository aggregation for calibration.

---

## 3. VERDICT

| Criterion | Verdict |
|---|---|
| save() / load-like query / history / query | ✅ PASS |
| Contains no EV formula | ✅ PASS |
| No `calculate_ev`/`compute_ev`/`derive_score` | ✅ PASS |
| Aggregation is calibration stats, not EV math | ✅ PASS |

---

## 4. VIOLATIONS / RISKS

| # | Severity | Finding |
|---|---|---|
| EVR1 | P4 | `history_stats()` relies on `record["outcome"]` being `"win"`/`"loss"`; if upstream never writes `outcome`, stats are always zero. Not a violation — a data-population dependency to document. |

---

## 5. RECOMMENDED REMEDIATION (audit-only)

1. **P4** — No change. Optionally document that `outcome` records must be populated
   by Layer 10 for `history_stats()` to be meaningful.
2. **P3** — Add `ev_repository_validator` (or fold into `ev_ownership_validator`)
   asserting `EVRepository` contains no EV formula (guards against regressions).

---

## DO NOT MODIFY YET

| File | Reason | Dependency / Preceding Decision |
|---|---|---|
| `backend_v2/layer19_capital/ev_repository.py` | Correct; leave intact | None |
| `backend_v2/layer19_capital/ev_engine.py` | Calls `repository.save`; leave intact | None |
