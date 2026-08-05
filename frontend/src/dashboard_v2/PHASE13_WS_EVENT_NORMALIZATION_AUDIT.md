# Phase 13 — WebSocket Event Normalization Audit (Enterprise Review)

> **Date:** 2025-01-XX  
> **Scope:** All WebSocket event payloads — backend producers (EventBus, BotLogService, IndexWebSocketHandler, OptionChainWebSocketHandler, LegacyWebSocketCompatibilityAdapter) and frontend consumers (useTradingCockpitStream, candidateFromEvent, logItemFromEvent, deriveTrades, deriveScannerStages)  
> **Methodology:** Static analysis of backend (Python) and frontend (TypeScript) source code. No runtime packet capture performed.  

---

## Table of Contents

1. [Event Inventory](#1-event-inventory)
2. [Payload Schema Review](#2-payload-schema-review)
3. [Standard Event Contract](#3-standard-event-contract)
4. [Instrument Normalization](#4-instrument-normalization)
5. [Scanner Metadata](#5-scanner-metadata)
6. [Metadata Consistency](#6-metadata-consistency)
7. [Traceability](#7-traceability)
8. [Timestamp Normalization](#8-timestamp-normalization)
9. [Latency Reporting](#9-latency-reporting)
10. [Event Naming](#10-event-naming)
11. [Event Evolution](#11-event-evolution)
12. [Frontend Parsing](#12-frontend-parsing)
13. [Multi-Asset Compatibility](#13-multi-asset-compatibility)
14. [Error Handling](#14-error-handling)
15. [Observability](#15-observability)
16. [Event Schema Matrix](#event-schema-matrix)
17. [Standard Event Contract (Recommended)](#standard-event-contract-recommended)
18. [Final Classification](#final-classification)

---

## 1. Event Inventory

### WebSocket Endpoints

| Endpoint | Handler | Protocol | Purpose |
|---|---|---|---|
| `/api/v2/ws/bot-log` | `BotLogService` | JSON envelope `{type, data}` | Primary dashboard stream — all pipeline events |
| `/api/v1/ws/index-stream` | `IndexWebSocketHandler` | JSON envelope `{type, symbol, data, server_ts}` | Index tick + analytics + option chain streaming |
| `/api/v1/ws/option-chain` | `OptionChainWebSocketHandler` | JSON envelope `{type, timestamp, chain, ...}` | Dedicated option chain streaming |
| `/api/v1/ws/market` | `LegacyWebSocketCompatibilityAdapter` | JSON envelope `{timestamp, event_type, layer, payload, ...}` | Legacy market stream |
| `/api/v1/ws/signals` | `LegacyWebSocketCompatibilityAdapter` | Same as above | Legacy signal stream |
| `/api/v1/ws/scanner` | `LegacyWebSocketCompatibilityAdapter` | Same as above | Legacy scanner stream |
| `/market-stream` | `LegacyWebSocketCompatibilityAdapter` | Same as above | Legacy market stream |
| `/sim-stream` | `LegacyWebSocketCompatibilityAdapter` | Same as above | Legacy signal stream |

### BotLog Events (subscribed by BotLogService ~ 32 event types)

| # | Event Constant | Producer Layer | Consumer | Purpose |
|---|---|---|---|---|
| 1 | `MARKET_CONNECTED` | LAYER1-Market | BotLog | Market data connection established |
| 2 | `WEBSOCKET_CONNECTED` | LAYER1-Market | BotLog | Broker WebSocket connected |
| 3 | `MARKET_OPEN` | LAYER1-Market | BotLog | Market session opened |
| 4 | `MARKET_CLOSE` | LAYER1-Market | BotLog | Market session closed |
| 5 | `TICK_UPDATE_EVENT` | LAYER1-Market | BotLog | Individual tick received |
| 6 | `OPTION_CHAIN_UPDATED_EVENT` | LAYER3-OptionChain | BotLog, IndexWS, OptionChainWS | Option chain refreshed |
| 7 | `SCANNER_CANDIDATE_EVENT` | LAYER3-Scanner | BotLog | Scanner found a candidate |
| 8 | `SCANNER_PROGRESS_EVENT` | LAYER3-Scanner | BotLog | Scanner progress update |
| 9 | `SCANNER_STAGE_EVENT` | LAYER3-Scanner | BotLog | Scanner stage transition |
| 10 | `SCANNER_REJECT_EVENT` | LAYER3-Scanner | BotLog | Scanner rejected candidate |
| 11 | `FEATURE_VECTOR_UPDATED_EVENT` | LAYER4-Features | BotLog | Feature vector computed |
| 12 | `PROBABILITY_UPDATED_EVENT` | LAYER6-Probability | BotLog | Probability engine scored candidate |
| 13 | `PROBABILITY_ENGINE_FAILED` | LAYER6-Probability | BotLog | Probability engine failed |
| 14 | `SIGNAL_GENERATED_EVENT` | LAYER7-Brain | BotLog | Brain engine decision |
| 15 | `RISK_ENGINE_INVOKED` | LAYER8-Risk | BotLog | Risk engine started |
| 16 | `RISK_APPROVED_EVENT` | LAYER8-Risk | BotLog | Risk approved |
| 17 | `RISK_BLOCKED_EVENT` | LAYER8-Risk | BotLog | Risk blocked |
| 18 | `AUTO_TRADING_APPROVED_EVENT` | LAYER9-Execution | BotLog | Auto trading approved |
| 19 | `AUTO_TRADING_BLOCKED_EVENT` | LAYER9-Execution | BotLog | Auto trading blocked |
| 20 | `ORDER_BUILD_STARTED` | LAYER9-Execution | BotLog | Order building started |
| 21 | `ORDER_VALIDATED` | LAYER9-Execution | BotLog | Order validated |
| 22 | `ORDER_SUBMITTED` | LAYER9-Execution | BotLog | Order submitted to broker |
| 23 | `ORDER_REJECTED` | LAYER9-Execution | BotLog | Order rejected by broker |
| 24 | `EXECUTION_CREATED_EVENT` | LAYER9-Execution | BotLog | Execution created |
| 25 | `ORDER_EXECUTED_EVENT` | LAYER9-Execution | BotLog | Broker execution received |
| 26 | `POSITION_OPENED` | LAYER9-Execution | BotLog | Position opened |
| 27 | `POSITION_CLOSED` | LAYER9-Execution | BotLog | Position closed |
| 28 | `TRADE_RECORDED` | LAYER9-Execution | BotLog | Trade journal recorded |
| 29 | `EDGE_RECALCULATED` | LAYER9-Execution | BotLog | Winning Edge recalculated |
| 30 | `SYSTEM_HEARTBEAT` | SYSTEM | BotLog | Backend alive (every 5s) |

### BotLog Events NOT subscribed (defined but unused in stream)

| Event Constant | Producer | Notes |
|---|---|---|
| `SCAN_STARTED` | LAYER3-Scanner | Not subscribed — but frontend looks for "SCAN_STARTED" |
| `SCAN_COMPLETED` | LAYER3-Scanner | Not subscribed |
| `OPTION_CHAIN_DOWNLOADED` | LAYER3-Scanner | Not subscribed |
| `PCR_COMPUTED` | LAYER5-Institutional | Not subscribed |
| `MAX_PAIN_COMPUTED` | LAYER5-Institutional | Not subscribed |
| `GAMMA_COMPUTED` | LAYER5-Institutional | Not subscribed |
| `OI_BUILDUP_COMPUTED` | LAYER5-Institutional | Not subscribed |
| `FEATURES_COMPUTED` | LAYER4-Features | Not subscribed |
| `ADAPTIVE_FILTER_PASS` | LAYER8-Risk | Not subscribed — frontend uses "ADAPTIVE" matching |
| `ADAPTIVE_FILTER_FAIL` | LAYER8-Risk | Not subscribed — frontend uses "ADAPTIVE" matching |
| `TRAILING_SL_UPDATED` | LAYER9-Execution | Not subscribed |
| `STOPLOSS_HIT` | LAYER9-Execution | Not subscribed |
| `TARGET_HIT` | LAYER9-Execution | Not subscribed — frontend has matching logic |
| `MODEL_UPDATED` | LAYER14-Learning | Not subscribed |

### Index Stream Message Types

| Message Type | Payload | Purpose |
|---|---|---|
| `snapshot` | `{indices, analytics, option_chains}` | Full state on connect |
| `tick` | `{symbol, data: {ltp, volume, oi, timestamp}, server_ts}` | Index tick update |
| `analytics_update` | `{symbol, data: {pcr, max_pain, sentiment, regime, ...}, server_ts}` | Analytics update |
| `option_chain_update` | `{symbol, data: {atm, spot, pcr, max_pain, expiry, chain}, server_ts}` | Option chain update |
| `heartbeat` | `{server_ts, status, connection, market_open}` | Connection keepalive |

### Legacy Stream Message Types

| Message Type | Payload | Purpose |
|---|---|---|
| `connection_established` | `{timestamp, event_type, layer, payload, correlation_id, version, stream}` | On connect |
| Per-event | Same as above with `event_type` set to event constant | Live event stream |
| `heartbeat` (via send, not receive) | N/A | Connection keepalive |

---

## 2. Payload Schema Review

### Schema A — BotLog Envelope (frontend receives)

```json
{
  "type": "replay | event",
  "events"?: [                        // only present for "replay" type
    {
      "timestamp": "2026-07-21T09:15:23.532Z",
      "layer": "LAYER3",
      "stage": "Scanner",
      "event": "SCANNER_CANDIDATE_EVENT",
      "symbol": "NIFTY",
      "message": "Evaluating NIFTY 25000 CE",
      "level": "INFO",
      "metadata": { ... }
    }
  ],
  "data"?: {                          // only present for "event" type
    // same structure as events[] items above
  }
}
```

**Required fields (inner event):** `timestamp`, `layer`, `stage`, `event`, `symbol`, `message`, `level`  
**Optional fields:** `metadata` (defaults to `{}`)  
**Missing fields:** `trace_id`, `instrument`, `scanner`, `latency`

### Schema B — Index Stream Envelope

```json
{
  "type": "snapshot | tick | analytics_update | option_chain_update | heartbeat",
  "symbol": "NIFTY",
  "data": { ... },
  "server_ts": 1700000000.0,
  "timestamp"?: 1700000000.0,
  "indices"?: { ... },
  "analytics"?: { ... },
  "option_chains"?: { ... },
  "status"?: "LIVE" | "DATA",        // heartbeat only
  "connection"?: "connected",          // heartbeat only
  "market_open"?: true                 // heartbeat only
}
```

**Required fields:** `type`  
**Optional fields:** All others depend on `type`  
**Missing fields (relative to standard contract):** `trace_id`, `instrument`, `scanner`, `metadata`, `latency`

### Schema C — Legacy Adapter Envelope

```json
{
  "timestamp": "2026-07-21T09:15:23.532000+00:00",
  "event_type": "TICK_UPDATE_EVENT",
  "layer": "api",
  "payload": { ... },
  "correlation_id": null,
  "version": 1,
  "stream": "market"
}
```

**Required fields:** `timestamp`, `event_type`, `layer`, `payload`, `version`, `stream`  
**Optional fields:** `correlation_id`  
**Missing fields:** `trace_id`, `instrument`, `scanner`, `metadata`, `latency`

### Schema D — Option Chain WS Envelope

```json
{
  "type": "snapshot | option_chain_update | heartbeat",
  "timestamp": 1700000000.0,
  "NIFTY"?: { ... },
  "BANKNIFTY"?: { ... },
  "chain"?: [ ... ],
  "atm"?: number,
  "spot"?: number,
  "pcr"?: number,
  "max_pain"?: number,
  "expiry"?: string,
  "server_ts"?: number
}
```

**Required fields:** `type`  
**Missing fields:** `trace_id`, `instrument`, `scanner`, `metadata`, `latency`

---

## 3. Standard Event Contract

### Field Coverage Per Producer

| Field | BotLogService | IndexWSHandler | OptionChainWSHandler | LegacyAdapter |
|---|---|---|---|---|
| `type` (message type) | ✅ `replay`/`event` | ✅ `tick`/`snapshot`/etc | ✅ `snapshot`/`option_chain_update` | ❌ no top-level type |
| `event` (event type) | ✅ e.g. `SCANNER_CANDIDATE_EVENT` | ❌ | ❌ | ✅ `event_type` |
| `instrument` | 🟡 In metadata, schema varies | 🟡 `symbol` field only | 🟡 `symbol` field only | 🟡 In payload, schema varies |
| `scanner` | 🟡 In metadata, schema varies | ❌ N/A | ❌ N/A | ❌ N/A |
| `metadata` | ✅ Freeform dict | ❌ | ❌ | ❌ |
| `trace_id` | 🟡 Attempts extraction but depends on producer | ❌ | ❌ | ❌ `correlation_id` instead |
| `timestamp` | ✅ ISO-8601 string | ❌ Unix timestamp (float) | ❌ Unix timestamp (float) | ✅ ISO-8601 string |
| `latency` | ❌ N/A | ❌ N/A | ❌ N/A | ❌ N/A |
| `level` | ✅ INFO/SUCCESS/WARNING/ERROR | ❌ | ❌ | ❌ |

### 🟡 Finding: Four different addressing schemes for event identity

1. **BotLog**: `{ type: "event", data: { event: "SCANNER_CANDIDATE_EVENT" } }` — event type is *inside* data
2. **Index Stream**: `{ type: "tick", symbol: "NIFTY" }` — message type IS the event identity
3. **Legacy**: `{ event_type: "TICK_UPDATE_EVENT" }` — named `event_type`, not `event`
4. **Option Chain**: `{ type: "option_chain_update" }` — no event identity beyond message type

---

## 4. Instrument Normalization

### Current Instrument Fields Across Events

| Field | Events Where Present | Consistency |
|---|---|---|
| `symbol` | All BotLog events, Index Stream ticks | ✅ Consistent top-level string |
| `instrument` (nested object) | 🟡 Only when producers include it in metadata | ❌ Schema varies per producer |
| `instrumentId` | 🟡 In metadata | ❌ Multiple variants: `instrumentId`, `instrument_id`, `instrumentToken`, `instrument_token`, etc. |
| `tradingSymbol` | 🟡 Sometimes in metadata | ❌ Multiple variants: `tradingSymbol`, `tradingsymbol` |
| `strike` | 🟡 In metadata | ❌ Multiple variants: `strike`, `selected_strike`, `strikePrice` |
| `option_type` | 🟡 In metadata | ❌ Multiple variants: `option_type`, `optionType`, `side` |
| `expiry` | 🟡 In metadata | ❌ Multiple variants: `expiry`, `expiry_date`, `expiryDate` |
| `exchange` | ❌ Missing in all events | ❌ Not present |
| `segment` | ❌ Missing in all events | ❌ Not present |

### 🔴 Finding: No standardized instrument object

The frontend's `candidateFromEvent()` has a **16-level fallback chain** to resolve `instrumentId`:

```
metadata.instrumentId
  → metadata.instrument_id
    → metadata.instrumentToken
      → metadata.instrument_token
        → metadata.securityId
          → metadata.security_id
            → metadata.exchangeInstrumentId
              → metadata.exchange_instrument_id
                → instrument.id
                  → instrument.instrument_token
                    → instrument.security_id
                    → instrument.tradingSymbol
                      → instrument.tradingsymbol
                        → metadata.tradingSymbol
                          → metadata.tradingsymbol
                            → `${symbol}-${expiry}-${strike}-${side}` (synthetic fallback)
                              → "UNKNOWN"
```

This fallback chain is a symptom of **no canonical instrument object** in the event schema. Every producer may emit different field names, and the frontend must guess which one contains the identifier.

---

## 5. Scanner Metadata

### Current Scanner Fields

| Field | Where Present | Notes |
|---|---|---|
| `scanner` (nested object) | 🟡 Metadata, when producer includes it | Not present in all events |
| `scanner.name` or `scanner.id` | 🟡 Sometimes | Inconsistently populated |
| `strategy` / `strategy_name` | 🟡 Metadata | Multiple naming variants |
| `probability` | 🟡 Metadata | Sometimes at top level, sometimes nested |
| `confidence` / `confidence` | 🟡 Metadata | Multiple naming variants (`confidence`, `brainScore`, `brain_score`) |
| `regime` | 🟡 Metadata | Present in some scanner events |
| `signal source` | ❌ Missing | Not explicitly tracked |

### Frontend Resolution Complexity

The frontend resolves scanner-related fields through fallback chains:

- **Probability**: `metadata.probability ?? metadata.score ?? metadata.confidence`
- **Brain Score**: `metadata.brainScore ?? metadata.brain_score ?? metadata.confidence`
- **Risk Score**: `metadata.riskScore ?? metadata.risk_score ?? metadata.risk`
- **Strategy**: `metadata.strategy ?? metadata.strategy_name ?? scanner.name ?? scanner.id ?? metadata.scanner ?? metadata.engine`

---

## 6. Metadata Consistency

### Metadata Object: Fields Found Across Events

| Field(s) | Event Types | Consistency Issue |
|---|---|---|
| `probability`, `score`, `confidence` | PROBABILITY_UPDATED_EVENT, SCANNER_CANDIDATE_EVENT | ❌ Three different names for the same concept |
| `brainScore`, `brain_score`, `confidence` | SIGNAL_GENERATED_EVENT | ❌ Different naming conventions (camelCase vs snake_case) |
| `riskScore`, `risk_score`, `risk` | RISK_BLOCKED_EVENT, SCANNER_REJECT_EVENT | ❌ Three different names |
| `latencyMs`, `latency_ms`, `latency` | Multiple | ❌ Inconsistent naming |
| `instrumentId`, `instrument_id`, `instrumentToken`, `instrument_token` | SCANNER_CANDIDATE_EVENT | ❌ No canonical key |
| `reason`, `reasons`, `error` | REJECT/BLOCKED events | ❌ Three different names for rejection reason |
| `trace_id`, `traceId`, `candidate_id`, `signal_id` | Multiple | ❌ Four different names for trace ID |

### Nested Object Structures

The metadata can contain arbitrarily nested objects:

```json
{
  "metadata": {
    "instrument": { "id": "...", "strike": "...", "option_type": "...", ... },
    "scanner": { "name": "...", "id": "...", ... },
    "probability": 82.5,
    "confidence": 0.91
  }
}
```

**Finding:** The `instrument` and `scanner` nested objects are **optional and producer-dependent**. Not all events include them. When they are present, their internal schema is not enforced by any backend validator.

---

## 7. Traceability

### Current State

| Identifier | Producer | Consumer | Status |
|---|---|---|---|
| `trace_id` | Some events (execution pipeline) | BotLogService attempts to extract | 🟡 Inconsistent |
| `traceId` | Some events (camelCase variant) | BotLogService's `_extract_trace_id` checks both | 🟡 Inconsistent |
| `candidate_id` | Scanner events | BotLogService's `_extract_trace_id` checks | 🟡 Different semantic meaning |
| `signal_id` | Signal events | BotLogService's `_extract_trace_id` checks | 🟡 Different semantic meaning |
| `correlation_id` | Legacy adapter | Not forwarded to BotLog | ❌ Siloed to legacy stream |

### 🔴 Finding: No end-to-end execution traceability

Events belonging to the same execution (scanner → probability → risk → order → fill → position → close) **cannot be reliably correlated** by the frontend. The frontend's `deriveTrades()` uses symbol-based grouping as a heuristic:

```typescript
const bySymbol = new Map<string, ExecutionLogItem[]>();
items.forEach((item) => {
  const key = item.symbol === "--" ? "SYSTEM" : item.symbol;
  bySymbol.set(key, [...(bySymbol.get(key) || []), item]);
});
```

This means:
- If two executions share the same symbol, events merge incorrectly
- If events arrive out of order, the heuristic breaks
- There is no reliable way to trace a specific signal_id → order_id → execution_id → position_id

---

## 8. Timestamp Normalization

### Current Timestamp Formats

| Producer | Format | Example | Timezone |
|---|---|---|---|
| `BotLogService` | `strftime("%Y-%m-%dT%H:%M:%S.") + f"{microsecond // 1000:03d}Z"` | `2026-07-21T09:15:23.532Z` | UTC (explicit `Z`) |
| `IndexWebSocketHandler` | `time.time()` | `1700000000.0` | UTC (Unix epoch) |
| `OptionChainWebSocketHandler` | `time.time()` | `1700000000.0` | UTC (Unix epoch) |
| `LegacyWebSocketCompatibilityAdapter` | `datetime.now(timezone.utc).isoformat()` | `2026-07-21T09:15:23.532000+00:00` | UTC (explicit offset) |

### Finding: Three different timestamp conventions

1. **ISO-8601 with milliseconds and Z suffix** — BotLog ✅ Correct for browser consumption
2. **ISO-8601 with microseconds and +00:00 suffix** — Legacy Adapter 🟡 Valid but inconsistent with BotLog
3. **Unix epoch float** — Index Stream + Option Chain 🟡 Valid but requires client-side conversion

### Finding: No consistent `received_at` / `broker_ts` split

Events don't distinguish between **broker timestamp** (when the event occurred at the exchange) and **server timestamp** (when the backend processed it). This makes latency analysis unreliable.

---

## 9. Latency Reporting

### Current Latency Fields

| Field | Where Generated | Units | Used By |
|---|---|---|---|
| `latencyMs` | Metadata (producer-dependent) | ms (assumed) | Frontend `logItemFromEvent`, `deriveScannerStages` |
| `latency_ms` | Metadata (producer-dependent) | ms (assumed) | Same as above |
| `latency` | Metadata (producer-dependent) | ms (assumed) | Same as above |
| `risk_latency_ms` | Risk events | ms (assumed) | Not consumed by frontend |
| `server_ts` (in envelope) | IndexWebSocketHandler | Unix epoch sec | Frontend can compute latency, but doesn't |

### 🟡 Finding: Latency unit assumed, not declared

There is no explicit unit declaration (e.g., `{ "latency_ms": 42 }` vs `{ "latency": { "value": 42, "unit": "ms" } }`). The frontend assumes all latency values are milliseconds. This is **probably correct** but not verifiable from the schema.

### ❌ Finding: No server-side total pipeline latency

The backend tracks individual stage latencies but never computes or emits a **total end-to-end pipeline latency** for an execution. The frontend's Latency widget has a `TOTAL` entry, but it computes this by summing individual item latencies — which may miss stages.

---

## 10. Event Naming

### Naming Convention Analysis

| Convention | Examples | Used Where | Consistent? |
|---|---|---|---|
| `SCREAMING_SNAKE_CASE` | `SCANNER_CANDIDATE_EVENT`, `ORDER_EXECUTED_EVENT` | Event type constants | ✅ Consistent across bot_log_events.py |
| `snake_case` | `tick`, `analytics_update`, `option_chain_update` | WebSocket message type (`type` field) | ✅ Consistent within each handler |
| `camelCase` | `instrumentId`, `brainScore`, `traceId` | Metadata field names | ❌ Mixed with snake_case |
| `PascalCase` | None | N/A | N/A |

### Finding: Event type constants ✅ consistent, but:

1. **Event type suffix inconsistency** — Some events have `_EVENT` suffix, some don't:
   - `SCANNER_CANDIDATE_EVENT` — has suffix
   - `MARKET_OPEN` — no suffix
   - `POSITION_OPENED` — no suffix, past tense
   - `ORDER_EXECUTED_EVENT` — has suffix

2. **Legacy adapter uses `event_type` field** while BotLog uses `event` field — same concept, different field names across streams

3. **No version marker in event names** — e.g., `SCANNER_CANDIDATE_EVENT_V2` would allow graceful migration

---

## 11. Event Evolution

### Extensibility Assessment

| Aspect | BotLog | Index Stream | Legacy Adapter | Option Chain |
|---|---|---|---|---|
| **Backward compatible** | ✅ `metadata` is freeform dict — new fields can be added without breaking | 🟡 `data` is freeform — backward compatible | ✅ `payload` is freeform | 🟡 `data` is freeform |
| **Optional fields** | ✅ All fields except standard 7 are optional | ✅ All fields are essentially optional | ✅ All fields are essentially optional | ✅ All fields are essentially optional |
| **Versioning strategy** | ❌ No version field in schema | ❌ No version field | ✅ Has `version: 1` but never incremented | ❌ No version field |
| **Forward compatibility** | 🟡 Frontend parsing uses string matching (`event.includes(...)`) which is fragile | ✅ Not heavily parsed | 🟡 Not heavily parsed | ✅ Thin parsing |

### 🟡 Finding: Frontend string matching is NOT forward-compatible

The frontend's `lifecycleMessage()` and `stageLabel()` functions use `event.includes("SCANNER_PROGRESS")`, `event.includes("CANDIDATE")`, etc. If a new event type contains the same substring (e.g., `SCANNER_PROGRESS_V2`), it would match the old handler — potentially causing incorrect behavior.

---

## 12. Frontend Parsing

### Parser Analysis

#### `candidateFromEvent()`

```typescript
// Entry condition — string matching on event name
if (!event.includes("CANDIDATE") && !event.includes("SIGNAL") && !event.includes("PROBABILITY"))
  return null;
```

| Risk | Assessment |
|---|---|
| **False positives** | An event with "SIGNAL" in its name but no candidate data will still enter this function and produce a malformed candidate |
| **Fallback chain fragility** | 16-level fallback for instrumentId — any newly added key name won't be recognized |
| **Metadata namespace pollution** | The function accesses `metadata.probability`, `metadata.score`, `metadata.confidence` — all three names for the same concept. If a producer changes from `score` to `confidence_score`, it will silently return null |

#### `logItemFromEvent()`

```typescript
const latencyMs = numberValue(metadata.latencyMs ?? metadata.latency_ms ?? metadata.latency);
```

| Risk | Assessment |
|---|---|
| **Triple field name resolution** | Same concept, three different key names. If a producer uses `processingTimeMs`, it will be silently ignored |

#### `statusFromEvent()`

```typescript
const raw = `${evt.level} ${evt.message} ${evt.event}`.toUpperCase();
if (raw.includes("FAIL") || raw.includes("REJECT") || evt.level === "ERROR") return "FAIL";
if (raw.includes("PASS") || raw.includes("APPROVED") || raw.includes("FILLED") || evt.level === "SUCCESS") return "PASS";
if (raw.includes("RUNNING") || raw.includes("START") || raw.includes("SUBMITTED")) return "RUNNING";
```

| Risk | Assessment |
|---|---|
| **⚠️ String matching on concatenated input** | This concatenates three fields and searches for substrings. A message like "FAILOVER initiated" would incorrectly return FAIL. An event named `ORDER_PASSED` would incorrectly return PASS |
| **⚠️ No semantic status field** | The backend emits a `level` field (INFO/SUCCESS/SUCCESS/WARNING/ERROR) but the frontend derives status from string matching instead of using a dedicated `status` field |

#### `deriveScannerStages()`

```typescript
const idx = stages.findIndex((stage) =>
  label.toUpperCase().includes(stage.label.toUpperCase()) ||
  stage.label.toUpperCase().includes(label.toUpperCase())
);
```

| Risk | Assessment |
|---|---|
| **⚠️ Bidirectional substring match** | If any event partially matches a stage label, it will be assigned to that stage. "Scanner Running" and "Scanner Evaluating" would both match "Scanner" |

#### `deriveTrades()`

```typescript
const bySymbol = new Map<string, ExecutionLogItem[]>();
items.forEach((item) => {
  const key = item.symbol === "--" ? "SYSTEM" : item.symbol;
  bySymbol.set(key, [...(bySymbol.get(key) || []), item]);
});
```

| Risk | Assessment |
|---|---|
| **🔴 Symbol-based grouping** | Two distinct trades on the same symbol will merge into one. No trade_id or execution_id correlation |

### 🟡 Finding: `level` is a semantic field already present

The backend already emits a `level` field with values `INFO`, `SUCCESS`, `WARNING`, `ERROR`. This is *almost* equivalent to `status` (PASS/FAIL/RUNNING). The frontend could derive status from `level` directly instead of the brittle string matching:

```
level="ERROR"     → status="FAIL"
level="SUCCESS"   → status="PASS"
level="WARNING"   → status="FAIL"?? or "RUNNING"? — ambiguous
level="INFO"      → status="RUNNING"
```

However, there is an **ambiguity**: `WARNING` doesn't neatly map to PASS or FAIL. And the backend's `level` represents log severity, not pipeline status. Adding a dedicated `status` field would be cleaner.

---

## 13. Multi-Asset Compatibility

### Current Schema Support

| Asset Class | Symbol Field | Instrument Object | Exchange | Segment | Current Support |
|---|---|---|---|---|---|
| **Index** | ✅ `symbol` = "NIFTY" | ❌ No instrument object needed for indices | ❌ Missing | ❌ Missing | ✅ Works (symbol only) |
| **Equity** | ✅ `symbol` = "RELIANCE" | ❌ No standardized instrument object | ❌ Missing | ❌ Missing | 🟡 Symbol-only. No exchange (NSE/BSE) distinction |
| **Futures** | ✅ `symbol` = "NIFTY" | ❌ No `expiry` as part of instrument identity | ❌ Missing | ❌ Missing | ❌ Cannot distinguish futures from index |
| **Options** | 🟡 `symbol` = "NIFTY" | ❌ `strike`, `option_type`, `expiry` spread across metadata | ❌ Missing | ❌ Missing | 🟡 Works via 16-level fallback, but fragile |
| **Currency** | ❌ Not tested | ❌ Missing | ❌ Missing | ❌ Missing | ❌ No support |
| **Commodity** | ❌ Not tested | ❌ Missing | ❌ Missing | ❌ Missing | ❌ No support |

### 🔴 Finding: No instrument identity standardization

Every producer could emit instrument identifiers differently. The frontend's 16-level fallback is evidence that:

1. There is no canonical instrument identity schema
2. Different producers use different field names for the same concept
3. Expanding to new asset classes would require updating the fallback chain

**Recommendation:** Add a canonical `instrument` object to all events that reference a tradeable entity:

```json
{
  "instrument": {
    "id": 260105,
    "symbol": "BANKNIFTY",
    "exchange": "NSE",
    "segment": "OPTIONS",
    "expiry": "2026-07-31",
    "strike": 50000,
    "option_type": "CE"
  }
}
```

---

## 14. Error Handling

### Malformed Event Handling

| Component | Validation | Missing Fields | Fallback | Robustness |
|---|---|---|---|---|
| **BotLogService._normalize_event()** | Checks `payload is None` | `symbol` defaults to `—`, `level` defaults to `INFO`, `message` falls back to `_business_message()` | Generates message from event type + payload | ✅ Good |
| **IndexWebSocketHandler._on_tick()** | Checks `symbol`, `ltp`, `connections` | Returns silently | None | ✅ Good |
| **Frontend: text() helper** | Checks `typeof value === "string"`, `typeof value === "number"` | Returns `"--"` | Static fallback string | ✅ Good |
| **Frontend: numberValue()** | Checks `typeof value === "number"`, regex parsing for strings | Returns `null` | Caller handles null | ✅ Good |
| **Frontend: candidateFromEvent()** | No validation of extracted fields beyond `null` checks | Returns `null` if event name doesn't match | Caller filters nulls | 🟡 Multiple fallback chains |
| **Frontend: deriveTrades()** | No validation of extracted values | Defaults like `"--"`, `true` for pnlPositive | Caller displays defaults | 🟡 Heuristic-based |

### 🔴 Finding: No event validation at any boundary

There is no:
- JSON Schema validation of incoming/outgoing events
- TypeScript runtime validation (zod, io-ts, etc.) on the frontend
- Backend Pydantic model for emitted events
- Logging of malformed events

This means a bug in a producer could silently propagate corrupted data to the dashboard.

---

## 15. Observability

### Current Observability Support

| Requirement | BotLog | Index Stream | Legacy | Option Chain |
|---|---|---|---|---|
| **Debugging** | ✅ All events logged + ring buffer for replay | ❌ No event-level logging | ❌ Silent | ❌ Silent |
| **Production support** | ✅ Heartbeat + connection count in metadata | ✅ Heartbeat | ❌ No heartbeat | ✅ Heartbeat |
| **Monitoring** | 🟡 `bot_log_service.health_check()` missing | ❌ No health check endpoint | ❌ | ❌ |
| **Audit trails** | ✅ 500-event ring buffer for replay | ❌ No buffer | ❌ | ❌ |
| **Replay on reconnect** | ✅ 500-event replay sent | ✅ Snapshot sent on connect | ❌ No replay | ✅ Snapshot sent on connect |
| **Analytics** | 🟡 Events contain metadata that could power analytics | ❌ No event-level data stored | ❌ | ❌ |

### 🟡 Finding: No health check endpoint for WebSocket handlers

`BotLogService` does not expose a health check. The `EventBus` has `health_check()`, but `BotLogService` (which is the primary dashboard stream) has no equivalent. There is no way to monitor:
- Current connection count
- Event throughput
- Reconnect rate
- Ring buffer size

---

## Event Schema Matrix

| Event / Message | Instrument Object | Scanner Object | Metadata Dict | Trace ID | Timestamp | Latency | Verdict |
|---|---|---|---|---|---|---|---|
| **BotLog: replay** | ❌ Not in schema | ❌ Not in schema | ✅ Freeform | 🟡 Optional extraction | ✅ ISO-8601 UTC | ❌ Not in schema | 🟡 |
| **BotLog: event** | 🟡 In metadata (schema varies) | 🟡 In metadata (schema varies) | ✅ Freeform | 🟡 Optional extraction | ✅ ISO-8601 UTC | 🟡 In metadata (naming varies) | 🟡 |
| **Index: snapshot** | ❌ `symbol` only | ❌ N/A | ❌ N/A | ❌ Missing | ❌ Unix epoch | ❌ Missing | ❌ |
| **Index: tick** | ❌ `symbol` only | ❌ N/A | ❌ N/A | ❌ Missing | ❌ Unix epoch | ❌ Missing | ❌ |
| **Index: analytics_update** | ❌ `symbol` only | ❌ N/A | ❌ N/A | ❌ Missing | ❌ Unix epoch | ❌ Missing | ❌ |
| **Index: option_chain_update** | ❌ `symbol` only | ❌ N/A | ❌ N/A | ❌ Missing | ❌ Unix epoch | ❌ Missing | ❌ |
| **Index: heartbeat** | ❌ N/A | ❌ N/A | ❌ N/A | ❌ Missing | ❌ Unix epoch | ❌ Missing | ❌ |
| **Option Chain: snapshot** | ❌ `symbol` only | ❌ N/A | ❌ N/A | ❌ Missing | ❌ Unix epoch | ❌ Missing | ❌ |
| **Option Chain: update** | ❌ `symbol` only | ❌ N/A | ❌ N/A | ❌ Missing | ❌ Unix epoch | ❌ Missing | ❌ |
| **Legacy: all** | 🟡 In payload (varies) | 🟡 In payload (varies) | 🟡 In payload | ❌ `correlation_id` instead | ✅ ISO-8601 offset | ❌ Missing | ❌ |

---

## Standard Event Contract (Recommended)

> **Note:** This is only recommended if new events are being designed or existing events need schema unification. If the current system is working reliably for the dashboard's current scope, the effort may not be justified.

**Only implement if:**
1. Adding new asset classes (equity, futures, currency, commodity)
2. Adding cross-event traceability (correlating scanner → execution → position)
3. Adding analytics pipelines that consume the event stream
4. Frequent bugs from frontend string matching

### Canonical Event Schema

```json
{
  "version": 1,
  "type": "SCANNER_CANDIDATE_EVENT",
  "timestamp": "2026-07-21T09:15:23.532Z",
  "level": "INFO",
  "status": "PASS",

  "instrument": {
    "id": 260105,
    "symbol": "BANKNIFTY",
    "trading_symbol": "BANKNIFTY24JUL50000CE",
    "exchange": "NSE",
    "segment": "OPTIONS",
    "expiry": "2026-07-31",
    "strike": 50000,
    "option_type": "CE"
  },

  "scanner": {
    "name": "MomentumScanner",
    "strategy": "TrendFollowing",
    "regime": "TRENDING"
  },

  "score": {
    "probability": 82.5,
    "confidence": 0.91,
    "brain_score": 78.3,
    "risk_score": 65.0,
    "liquidity_score": 90.0
  },

  "metadata": {
    "pipeline_stage": "Probability",
    "rejection_reason": null,
    "threshold_used": 60.0,
    "actual_value": 82.5
  },

  "trace_id": "exec-20260721-abc123",
  "correlation_id": "scan-20260721-xyz789",

  "latency": {
    "pipeline_ms": 18,
    "processing_ms": 12,
    "broker_ms": null
  },

  "producer": {
    "layer": "LAYER6",
    "stage": "Probability Engine",
    "instance": "node-01"
  }
}
```

### Key Design Decisions

1. **`type` as the event identity** — consistent with current enum values in bot_log_events.py. No `_EVENT` suffix inconsistency.
2. **`instrument` as a first-class object** — eliminates 16-level fallback chain
3. **`status` field** — eliminates brittle string matching in `statusFromEvent()`
4. **`score` as a grouped object** — eliminates triple naming for probability/confidence/scores
5. **`latency` as a structured object** — eliminates unit ambiguity
6. **`trace_id` + `correlation_id`** — enables end-to-end execution tracing
7. **`version` at top level** — enables schema evolution without breaking consumers
8. **All producer-specific fields stay in `metadata`** — ensures backward compatibility

---

## Final Classification

| # | Checklist Item | Classification | Key Reason |
|---|---|---|---|
| 1 | **Event Inventory** | ✅ Already Correct | All events documented, no unknown events |
| 2 | **Payload Schema Review** | 🟡 Optional Improvement | Three different schemas but each is self-consistent within its stream |
| 3 | **Standard Event Contract** | ❌ Needs Normalization | Four different event addressing schemes; no canonical schema across streams |
| 4 | **Instrument Normalization** | ❌ Needs Normalization | 16-level frontend fallback chain is evidence of no canonical instrument object |
| 5 | **Scanner Metadata** | ❌ Needs Normalization | Triple naming for probability/confidence/score; no canonical scanner object |
| 6 | **Metadata Consistency** | ❌ Needs Normalization | Same concepts use 2-3 different names: `latencyMs`/`latency_ms`/`latency`, `reason`/`reasons`/`error` |
| 7 | **Traceability** | ❌ Needs Normalization | No cross-event correlation; `deriveTrades()` uses fragile symbol-based grouping |
| 8 | **Timestamp Normalization** | 🟡 Optional Improvement | BotLog and Legacy use ISO-8601; Index/OptionChain use Unix epoch. Both are valid, but inconsistency increases frontend complexity |
| 9 | **Latency Reporting** | ❌ Needs Normalization | Triple naming for latency fields; no unit declaration; no end-to-end pipeline latency |
| 10 | **Event Naming** | ✅ Already Correct | `SCREAMING_SNAKE_CASE` consistent for event type constants |
| 11 | **Event Evolution** | 🟡 Optional Improvement | `metadata` is freeform (backward compatible), but frontend string matching is fragile |
| 12 | **Frontend Parsing** | ❌ Needs Normalization | `statusFromEvent()` string matching is fragile; 16-level instrumentId fallback; bidirectional substring in `deriveScannerStages()` |
| 13 | **Multi-Asset Compatibility** | ❌ Needs Normalization | No `exchange` or `segment` fields; options identity scattered across metadata |
| 14 | **Error Handling** | 🟡 Optional Improvement | Good fallback text/`numberValue()` helpers, but no schema validation at any boundary |
| 15 | **Observability** | 🟡 Optional Improvement | BotLog has replay + heartbeat; no health check endpoint for WebSocket handlers |

---

---

## Recommended Implementation Order (Agreed)

### 🔴 P0 — Implement Now

These fix real architectural problems or remove fragile frontend logic.

| # | Fix | File(s) | Reason | Effort |
|---|---|---|---|---|
| **1** | **Add canonical instrument object** to execution/scanner events | BotLogService + all event producers | Eliminates 16-level frontend fallback chain. Enables multi-asset support. Standardizes instrument identity across all events. | 1-2 weeks |
| **2** | **Add `trace_id` to execution pipeline events** | All execution-scoped event producers | Enables end-to-end correlation: Scanner → Probability → Signal → Risk → Order → Execution → Position. Replace symbol-based grouping in `deriveTrades()`. | 1 week |
| **3** | **Add explicit `status` field** to BotLog events | `bot_log_events.py` + `_normalize_event()` | Replaces fragile frontend string matching (`event.includes("FAIL")`, `event.includes("PASS")`, `event.includes("APPROVED")`). Backend owns pipeline state; frontend renders it. | 2-3 days |

### 🟡 P1 — Implement (phased)

| # | Fix | File(s) | Reason | Effort |
|---|---|---|---|---|
| **4** | **Standardize score object** | Scanner/Probability producers + `candidateFromEvent()` | Replace triple naming (`probability`/`score`/`confidence`, `brainScore`/`brain_score`) with `score: {probability, confidence, brain_score, risk_score}` | 3-5 days |
| **5** | **Standardize latency object** | All latency-emitting producers + `logItemFromEvent()` | Replace triple naming (`latency`/`latencyMs`/`latency_ms`) with `latency: {pipeline_ms, processing_ms}`. Removes parser ambiguity. | 3-5 days |
| **6** | **Add `version` field** to BotLog events | `BotLogService._normalize_event()` | Small change. Enables future protocol evolution. `{"version": 1}` | 0.5 day |
| **7** | **Add `exchange` & `segment`** to instrument object | All producers | Only implement if expanding to Equity, Futures, Currency, Commodity. Otherwise defer. | 1 week |

### 🟢 P2 — Optional / Deferred

| # | Fix | File(s) | Reason | Effort |
|---|---|---|---|---|
| **8** | **Normalize timestamps** to ISO-8601 with Z suffix across all streams | IndexWebSocketHandler, OptionChainWSHandler | Three valid formats exist (ISO-8601, Unix Epoch, ISO-8601+Offset). Not worth touching unless already modifying those producers. | 2 days |
| **9** | **Add WebSocket health endpoint** | BotLogService | Useful operational improvement (connection count, throughput, buffer size). Not needed for Dashboard V2 operation. | 1 day |

### ❌ Skip (not justified for current scope)

| Recommendation | Reason |
|---|---|
| **Replace every metadata field immediately** | Frontend already supports variants through fallbacks. No need for large migration. Deprecate old names gradually. |
| **JSON Schema validation everywhere** | Good engineering practice. Not worth the implementation effort today. Only justified if external systems produce events. |
| **Merge WebSocket streams** | Keep current architecture: BotLog WS, Index Stream WS, Option Chain WS serve different consumers with different performance characteristics. |
| **Rewrite frontend parsers before backend normalization** | Current parser works. Only simplify after backend normalization to avoid unnecessary churn. |

---

*End of Phase 13 Report*

