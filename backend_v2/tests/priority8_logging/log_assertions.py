from typing import List

from backend_v2.core import pipeline_events as events


REQUIRED_SEQUENCE = [
    events.FEATURE_VECTOR_UPDATED_EVENT,
    events.SCANNER_EXECUTED,
    events.CANDIDATE_ENHANCED,
    events.CANDIDATE_RANKED,
    events.PROBABILITY_ENGINE_INVOKED,
    events.SIGNAL_ENGINE_INVOKED,
    events.RISK_ENGINE_INVOKED,
    events.EXECUTION_ENGINE_INVOKED,
    events.EXECUTION_COMPLETED,
]


def extract_event_names(records: List[dict]) -> List[str]:
    return [r.get("event") for r in records]


def assert_no_duplicates(records: List[dict]):
    names = extract_event_names(records)
    for name in REQUIRED_SEQUENCE:
        assert names.count(name) <= 1, f"Duplicate log for {name}: {names.count(name)}"


def assert_all_present(records: List[dict]):
    names = extract_event_names(records)
    for name in REQUIRED_SEQUENCE:
        assert name in names, f"Missing required pipeline event: {name}"


def assert_ordering(records: List[dict]):
    names = extract_event_names(records)
    indices = {n: names.index(n) for n in REQUIRED_SEQUENCE if n in names}
    seq = [indices[n] for n in REQUIRED_SEQUENCE if n in indices]
    assert seq == sorted(seq), "Pipeline events are out of order"
