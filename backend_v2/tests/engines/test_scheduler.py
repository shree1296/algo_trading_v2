"""Unit tests for the Phase 2 cadence scheduler."""

import time

from backend_v2.layer2_runtime.scheduler import CADENCE_INTERVALS, ScheduledEngine, Scheduler


def test_cadence_intervals_present():
    assert CADENCE_INTERVALS["EVENT"] == 0.0
    assert CADENCE_INTERVALS["FAST"] == 1.0
    assert CADENCE_INTERVALS["NORMAL"] == 15.0
    assert CADENCE_INTERVALS["SLOW"] == 60.0


def test_scheduled_engine_interval_mapping():
    eng = ScheduledEngine("ENG.X", lambda: None, "FAST")
    assert eng.interval == 1.0
    assert eng.cadence == "FAST"


def test_event_cadence_never_due():
    eng = ScheduledEngine("ENG.X", lambda: None, "EVENT")
    assert eng.interval == 0.0
    assert eng.due(999999.0) is False


def test_fast_cadence_due_after_interval():
    eng = ScheduledEngine("ENG.X", lambda: None, "FAST")
    eng.next_due = 100.0
    assert eng.due(100.0) is True
    assert eng.due(99.0) is False


def test_run_increments_counter():
    calls = []
    eng = ScheduledEngine("ENG.X", lambda: calls.append(1), "FAST")
    eng.run(time.monotonic())
    assert eng.runs == 1
    assert len(calls) == 1


def test_run_counts_errors():
    def boom():
        raise RuntimeError("fail")

    eng = ScheduledEngine("ENG.X", boom, "FAST")
    eng.run(time.monotonic())
    assert eng.errors == 1


def test_scheduler_add_remove_ids():
    s = Scheduler()
    s.add_engine("ENG.X", lambda: None, "NORMAL")
    s.add_engine("ENG.Y", lambda: None, "SLOW")
    assert s.scheduled_ids() == ["ENG.X", "ENG.Y"]
    s.remove_engine("ENG.X")
    assert s.scheduled_ids() == ["ENG.Y"]


def test_scheduler_snapshot_shape():
    s = Scheduler()
    s.add_engine("ENG.X", lambda: None, "NORMAL")
    snap = s.snapshot()
    assert "ENG.X" in snap
    assert snap["ENG.X"]["cadence"] == "NORMAL"
    assert snap["ENG.X"]["runs"] == 0


def test_scheduler_start_stop():
    s = Scheduler()
    s.add_engine("ENG.X", lambda: None, "SLOW")
    s.start()
    s.stop()
    assert s._thread is None
