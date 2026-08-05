from archive.backend_legacy.core.application_lifecycle import ApplicationLifecycle


class DummyComponent:
    def __init__(self) -> None:
        self.start_calls = 0
        self.stop_calls = 0

    def start(self) -> None:
        self.start_calls += 1

    def stop(self) -> None:
        self.stop_calls += 1


def test_application_lifecycle_shutdown_is_idempotent() -> None:
    lifecycle = ApplicationLifecycle.instance()
    lifecycle.reset_for_testing()

    component = DummyComponent()
    lifecycle.register(component)

    lifecycle.shutdown()
    lifecycle.shutdown()

    assert component.stop_calls == 1
    assert lifecycle.shutdown_event.is_set()
