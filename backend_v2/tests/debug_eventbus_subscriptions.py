from __future__ import annotations

import inspect

from backend_v2.core.event_bus import event_bus
from backend_v2.core.lifecycle import LifecycleManager


WATCH_EVENTS = [
    "FEATURE_VECTOR_UPDATED_EVENT",
    "SCANNER_CANDIDATE_EVENT",
    "PROBABILITY_UPDATED_EVENT",
    "SIGNAL_GENERATED_EVENT",
    "RISK_APPROVED_EVENT",
    "EXECUTION_CREATED_EVENT",
]


def dump_subscribers(title: str):
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)

    for event in WATCH_EVENTS:

        callbacks = event_bus.subscribers.get(event, [])

        print(f"\nEVENT : {event}")
        print(f"Subscribers : {len(callbacks)}")

        for i, cb in enumerate(callbacks, start=1):

            try:

                if inspect.ismethod(cb):
                    obj = cb.__self__
                    cls = obj.__class__.__name__
                    instance_id = id(obj)
                    fn = cb.__func__.__name__
                    file = inspect.getsourcefile(cb.__func__)
                    line = inspect.getsourcelines(cb.__func__)[1]

                    print(f" {i}. {cls}@{instance_id}.{fn}")
                    print(f"     object : {obj!r}")
                    print(f"     file   : {file}:{line}")

                else:

                    file = inspect.getsourcefile(cb)
                    line = inspect.getsourcelines(cb)[1]

                    print(
                        f" {i}. {cb.__name__}"
                    )
                    print(
                        f"     {file}:{line}"
                    )

            except Exception:

                print(f" {i}. {cb}")


def compare(before, after):

    print("\n")
    print("=" * 100)
    print("DIFFERENCE")
    print("=" * 100)

    for e in WATCH_EVENTS:

        b = before.get(e, 0)
        a = after.get(e, 0)

        if b != a:

            print(f"{e}")
            print(f"   Before : {b}")
            print(f"   After  : {a}")
            print()


def snapshot():

    return {
        e: len(event_bus.subscribers.get(e, []))
        for e in WATCH_EVENTS
    }


def main():

    print("\nBOOTSTRAP #1")

    lm1 = LifecycleManager()
    lm1.bootstrap()

    dump_subscribers("AFTER BOOTSTRAP #1")

    snap1 = snapshot()

    print("\nBOOTSTRAP #2")

    lm2 = LifecycleManager()
    lm2.bootstrap()

    dump_subscribers("AFTER BOOTSTRAP #2")

    snap2 = snapshot()

    compare(snap1, snap2)


if __name__ == "__main__":
    main()