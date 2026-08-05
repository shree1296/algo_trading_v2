# Backtest Scalability Architecture
## Purpose
Document the scalability architecture for the distributed backtesting subsystem, including thread model, worker model, queue model, scheduler, memory ownership, CPU ownership, horizontal scaling roadmap, performance targets, and capacity planning.
---
## Scalability Goals
- Support 5,000+ concurrent backtests.
- Support 10,000+ strategies.
- Support millions of simulated trades.
- Support multi-year, multi-asset, multi-expiry replay.
- Support walk-forward optimization and portfolio-level backtesting.
- Support future distributed execution across multiple nodes.
- Design each component so scale can be achieved without major redesign.
---
## Thread Model
- Use isolated worker runtimes for each backtest partition.
- Prefer thread-safe shared services only for read-only runtime data.
- Use worker-local state for in-progress simulation and checkpoints.
- Keep strategy sandbox execution isolated from shared interpreter state.
- Avoid global mutable state in replay, execution, and analytics.

### Worker Threads
- Each `BacktestWorkerRuntime` can run on a dedicated execution thread or process.
- Worker threads should own replay state, strategy sandbox state, and temporary computation buffers.
- Shared services such as `DatasetRegistry`, `StrategyRegistry`, and `ReplayClock` should be read-only or protected by concurrency primitives.
---
## Worker Model
- `ExperimentRuntime` creates experiment groups.
- `BacktestOrchestrator` manages worker batches for each experiment and run.
- Workers are assigned by `ResourceScheduler` based on capacity and priority.
- Each worker handles one run partition at a time.
- Worker lifecycles are tracked with `BACKTEST_WORKER_STARTED`, `BACKTEST_WORKER_FINISHED`, and `BACKTEST_WORKER_FAILED`.
- Workers support checkpointing and resume.
---
## Queue Model
- Introduce prioritized queues for: `experiment`, `run`, `strategy`, and `resource`.
- `ResourceScheduler` fills worker capacity from the highest-priority ready queue.
- Support preemption for higher-priority experiment work.
- Support backpressure and throttling when CPU/RAM budgets are exceeded.
- Maintain fair scheduling across experiments and strategy classes.
---
## Scheduler
- `ResourceScheduler` is responsible for CPU, RAM, GPU, and worker allocation.
- The scheduler considers:
  - current utilization
  - run priority
  - experiment SLAs
  - strategy compute cost
  - dataset size
  - memory pressure
- Scheduler decisions are published as `WORKER_ASSIGNED` events.
- The scheduler should be pluggable for future distributed execution.
---
## Memory Ownership
- Worker runtimes own transient simulation memory.
- Shared caches are read-only or versioned.
- Replay data is streamed from `ReplayMarketFeed` and not fully materialized per worker unless needed.
- Checkpoints are serialized to durable storage, not kept only in memory for long runs.
- Strategy sandbox state is tenant-specific and isolated from other workers.
---
## CPU Ownership
- CPU-intensive work is owned by worker runtimes during active simulation.
- Shared services should offload heavy work to workers or batch processing.
- Runtime schedulers should limit the active worker count based on available CPU.
- Use profiling to identify hotspots in feature engineering, strategy execution, replay decoding, and outcome evaluation.
---
## Horizontal Scaling Roadmap
- Phase 1: single-node orchestrated workers with local thread/process isolation.
- Phase 2: multi-node resource scheduling with shared event store and registry services.
- Phase 3: distributed replay feed and partitioned dataset access.
- Phase 4: global experiment execution across multiple compute clusters.
- Design components so the same API surface and event topology can operate in distributed mode.
---
## Performance Targets
- 5,000+ concurrent runs on target production hardware.
- 10,000+ strategy definitions in the registry.
- 1M+ trades per day across the subsystem.
- Multi-year replay with bounded memory growth.
- Replay clock latency within acceptable execution bounds for deterministic results.
- Experiment completion within SLA windows for optimization workloads.
---
## Capacity Planning
- Model resource usage by run type and simulation mode.
- Estimate worker capacity per CPU core and per available RAM.
- Track dataset access patterns and plan dataset cache sizing.
- Track event store throughput and persistence latency.
- Monitor queue depth, worker contention, and replay feed lag.
---
## Validation Requirements
- CPU scaling across cores and machines.
- Memory stability for long runs.
- Worker isolation under load.
- Replay feed consistency and clock determinism.
- Event store performance for high event rates.
- Scheduler fairness and priority enforcement.
- Checkpoint and restart recovery.
- Experiment reproducibility.
- Promotion reproducibility.
