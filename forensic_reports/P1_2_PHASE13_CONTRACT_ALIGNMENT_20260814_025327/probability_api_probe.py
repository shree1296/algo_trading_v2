
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.service_registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer


lifecycle = LifecycleManager(
    service_registry=ServiceRegistry(),
    dependency_container=DependencyContainer(),
)

lifecycle.bootstrap()

engine = lifecycle.service_registry.get(
    "probability_engine"
)

print(
    "ENGINE:",
    type(engine).__name__,
)

print(
    "ENGINE_METHODS:"
)

for name in sorted(
    name
    for name in dir(engine)
    if not name.startswith("_")
):

    value = getattr(
        engine,
        name,
    )

    if callable(value):

        print(
            " ",
            name,
        )
