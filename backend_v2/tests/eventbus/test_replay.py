"""Phase 1 — Replay tests.

Validates deterministic replay: snapshot restore + ordered log re-apply, with
idempotent ack so replay can be run repeatedly without double side effects.

Scenario: publish → persist → replay → projection rebuilt → output identical.
"""

from __future__ import annotations

from backend_v2.eventbus.envelope import build_envelope
from backend_v2.eventbus.event_store import EventStore
from backend_v2.eventbus.idempotency import IdempotencyStore
from backend_v2.eventbus.replay import ReplayService
from backend_v2.eventbus.snapshot import SnapshotStore


class TestReplayService:
    def _setup(self):
        store = EventStore()
        idem = IdempotencyStore()
        snaps = SnapshotStore()
        rs = ReplayService(store, idem, snaps)
        return store, idem, snaps, rs

    def test_replay_applies_events_in_order(self):
        store, _, _, rs = self._setup()
        for i in range(5):
            store.append(build_envelope(
                "EVENT.MARKET.OPEN", {"seq": i}, producer="ENG.MARKET.DATA"
            ))
        applied = rs.replay_from("projection.dashboard", 0)
        assert [r["payload"]["seq"] for r in applied] == [0, 1, 2, 3, 4]

    def test_replay_is_idempotent(self):
        store, _, _, rs = self._setup()
        store.append(build_envelope("EVENT.MARKET.OPEN", {"seq": 1}, producer="ENG.MARKET.DATA"))
        store.append(build_envelope("EVENT.MARKET.OPEN", {"seq": 2}, producer="ENG.MARKET.DATA"))
        first = rs.replay_from("projection.dashboard", 0)
        # Second replay: no new events applied (idempotent ack).
        second = rs.replay_from("projection.dashboard", 0)
        assert len(first) == 2
        assert second == []

    def test_replay_from_offset(self):
        store, _, _, rs = self._setup()
        for i in range(5):
            store.append(build_envelope("EVENT.MARKET.OPEN", {"seq": i}, producer="ENG.MARKET.DATA"))
        applied = rs.replay_from("projection.dashboard", 3)
        assert [r["payload"]["seq"] for r in applied] == [3, 4]

    def test_snapshot_restore_and_put(self):
        _, _, snaps, rs = self._setup()
        snaps.put("agg-A", {"state": "started", "_seq": 5})
        restored = rs.restore_snapshot("agg-A")
        assert restored["state"] == "started"
        assert restored["_seq"] == 5
        assert rs.snapshot_summary()["count"] == 1

    def test_snapshot_get_returns_copy(self):
        _, _, snaps, _ = self._setup()
        snaps.put("agg-A", {"state": "x"})
        snaps.get("agg-A")["state"] = "mutated"
        assert snaps.get("agg-A")["state"] == "x"

    def test_replay_projection_identical_output(self):
        """Publish → persist → replay → projection rebuilt → output identical."""
        store, idem, snaps, rs = self._setup()
        events = [
            build_envelope("EVENT.MARKET.OPEN", {"market": "NIFTY", "ts": 1}, producer="ENG.MARKET.DATA"),
            build_envelope("EVENT.MARKET.OPEN", {"market": "NIFTY", "ts": 2}, producer="ENG.MARKET.DATA"),
            build_envelope("EVENT.MARKET.OPEN", {"market": "NIFTY", "ts": 3}, producer="ENG.MARKET.DATA"),
        ]
        for e in events:
            store.append(e)

        # Rebuild projection via replay.
        projection = []
        for rec in store.read_all():
            projection.append(rec["payload"]["ts"])
        assert projection == [1, 2, 3]

        # Replay reconstructs identical output deterministically.
        replay_output = []
        for rec in rs.replay_from("projection.dashboard", 0):
            replay_output.append(rec["payload"]["ts"])
        assert replay_output == projection == [1, 2, 3]
