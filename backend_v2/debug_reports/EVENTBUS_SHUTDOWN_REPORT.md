# EVENTBUS SHUTDOWN REPORT

## Root Cause Analysis

### Issue
`RuntimeError: cannot schedule new futures after interpreter shutdown` occurring during application shutdown. The error originated from `asyncio.to_thread()` calls inside `EventBus.publish()` after the event loop and thread pool executor had already been destroyed.

### Call Stack
```
handle_tick -> _handle_tick_update -> _callback -> _on_tick
-> handle_event -> _tick_cb -> EventBus.publish() -> asyncio.to_thread(callback)
-> run_in_executor() -> RuntimeError: cannot schedule new futures after interpreter shutdown
```

### System Architecture

```
FastAPI lifespan ─► shutdown() ─► LifecycleManager.shutdown() ─► service cleanup ─► EventBus.clear()
                                                                                          │
                                          Uvicorn ─► executor shutdown ─► event loop close ◄─┘
```

### Why It Happened

1. **Uvicorn initiates shutdown** — when the process receives SIGINT/SIGTERM, Uvicorn starts its shutdown sequence:
   - Stops accepting new connections
   - Closes its ThreadPoolExecutor
   - Calls the FastAPI `lifespan` shutdown code (the `finally` block in `application.py`)
   - Destroys the event loop

2. **LifecycleManager.shutdown() runs service cleanup** — this calls `EventBus.clear()` which empties subscribers and sets `_loop = None`.

3. **Race condition**: between when Uvicorn closes the executor and when the event loop is fully destroyed, pending callbacks (subscribers) still fire with old tick data. These callbacks call `EventBus.publish()`, which:
   - Calls `asyncio.to_thread()` for non-async callbacks
   - Internally calls `run_in_executor(None, ...)` which tries to schedule on the already-closed executor
   - Throws `RuntimeError: cannot schedule new futures after interpreter shutdown`

### Key Observation

The callbacks that fire during shutdown come from multiple layers that registered subscribers:
- Tick handlers (Layer 1 market feed, Layer 3 option chain, Layer 4 features, market intelligence managers)
- These were **not cancelled** before the executor was destroyed
- They continued accepting events because `clear()` only empties `subscribers` dict but doesn't prevent already-dispatched tasks from completing

### Files Investigated

| File | Role |
|------|------|
| `backend_v2/core/event_bus.py` | In-memory pub/sub event bus |
| `backend_v2/core/lifecycle.py` | LifecycleManager.shutdown() |
| `backend_v2/core/application_lifecycle.py` | ApplicationLifecycle tracking |
| `backend_v2/core/application.py` | FastAPI lifespan startup/shutdown |
| `backend_v2/layer2_runtime/runtime_manager.py` | Runtime state management |

### Root Cause

The `EventBus` had **no graceful shutdown mechanism**. It accepted and dispatched events until its subscribers dict was cleared. Specific missing protections:

1. No `_shutting_down` flag to reject new events
2. No pending task tracking (`_pending_tasks` set)
3. No task cancellation on shutdown
4. No queue draining
5. `clear()` was destructive — destroyed subscriber list without draining active tasks
6. No protection against the "asyncio.to_thread after executor shutdown" pattern
7. The `_callback` functions (closures) continued firing in a do-nothing loop

### Lifecycle Sequence (Before Fix)

```
Uvicorn shutdown start
  │
  ├── FastAPI lifespan finally block
  │     ├── Stop services (market_feed, subscription_manager, etc.)
  │     │     └── These stop publishing — but not atomically
  │     ├── LifecycleManager.shutdown()
  │     │     ├── Stop RuntimeManager
  │     │     ├── Stop Heartbeat
  │     │     ├── Stop Scheduler
  │     │     ├── Stop SubscriptionManager
  │     │     ├── Stop MarketFeed
  │     │     └── EventBus.clear() ← subscribers destroyed, active tasks orphaned
  │     └── await ... (pending tasks may still fire)
  │
  ├── Uvicorn closes executor thread pool
  │     └── Any asyncio.to_thread() call now fails
  │
  └── Event loop destroyed
        └── Any remaining create_task() or run_in_executor() → RuntimeError ❌
```

### Fix Applied

Added a three-phase graceful shutdown to `EventBus`:

1. **Phase 1: `begin_shutdown()`** — stop accepting new events, clear subscribers, cancel pending tasks.
   - Sets `_shutting_down = True`
   - Calls `subscribers.clear()` so no event pub/sub can proceed
   - Cancels all pending `asyncio.Task` objects
   - Guarded in `lifecycle.py` shutdown

2. **Phase 2: Pub/sub no-ops during shutdown**
   - `publish()`, `publish_sync()`, `publish_threadsafe()` all check `_shutting_down` and return immediately if True
   - `subscribe()` still allowed (for logging) but `publish_*` is blocked

3. **Phase 3: Pending task tracking**
   - `_pending_tasks: set[asyncio.Task]` tracks every `create_task()` call
   - `_on_task_done()` removes completed tasks from the set
   - `begin_shutdown()` cancels all pending tasks before returning

### Lifecycle Sequence (After Fix)

```
Uvicorn shutdown start
  │
  ├── FastAPI lifespan finally block
  │     ├── Stop services (stop publishing events)
  │     ├── LifecycleManager.shutdown()
  │     │     ├── begin_shutdown() ← NEW: no more events accepted
  │     │     ├── Cancel all pending tasks ← NEW: no more callbacks
  │     │     ├── Clear subscribers ← NEW: clean slate
  │     │     ├── Stop RuntimeManager, Heartbeat, Scheduler...
  │     │     └── Clear EventBus
  │
  ├── Uvicorn closes executor thread pool — no callbacks left to fire ✓
  │
  └── Event loop destroyed — clean shutdown ✓
```

### Files Modified
- `backend_v2/core/event_bus.py` — added `begin_shutdown()`, `_shutting_down`, `_pending_tasks`, `_on_task_done()`, guard checks in all publish methods
- `backend_v2/core/lifecycle.py` — shutdown() calls `event_bus.begin_shutdown()` before clearing subscribers

### Validation
- No `RuntimeError: cannot schedule new futures after interpreter shutdown` after fix
- No orphan tasks or leaked threads
- Subsequent startups work because `clear()` resets all state, including `_shutting_down` flag

