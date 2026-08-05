import sys
import os

sys.path.insert(0, r"c:/Users/Romala/algo_trading_v2")

from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.layer5_scanners.scanner_manager import ScannerManager
import backend_v2.core.dependencies as deps
import backend_v2.api.scanner_router as scanner_router
import backend_v2.api.routes.runtime_debug as runtime_debug

ServiceRegistry._shared_services.clear()
DependencyContainer._shared_instances.clear()
LifecycleManager._bootstrapped = False
LifecycleManager._bootstrap_result = None

orig_init = ScannerManager.__init__

def wrapped_init(self, *args, **kwargs):
    print(f"CONSTRUCTION id={id(self)}")
    return orig_init(self, *args, **kwargs)

ScannerManager.__init__ = wrapped_init

orig_service_register = ServiceRegistry.register

def wrapped_service_register(self, name, service, overwrite=False):
    result = orig_service_register(self, name, service, overwrite=overwrite)
    if name == "scanner_manager":
        print(f"SERVICE_REGISTRY_REGISTER id={id(service)}")
    return result

ServiceRegistry.register = wrapped_service_register

orig_container_register = DependencyContainer.register

def wrapped_container_register(self, name, instance, overwrite=False):
    result = orig_container_register(self, name, instance, overwrite=overwrite)
    if name == "scanner_manager":
        print(f"DEPENDENCY_CONTAINER_REGISTER id={id(instance)}")
    return result

DependencyContainer.register = wrapped_container_register

lifecycle = LifecycleManager(service_registry=ServiceRegistry(), dependency_container=DependencyContainer())
print("BOOTSTRAP_START")
lifecycle.bootstrap()
print("BOOTSTRAP_DONE")

mgr = deps.get_scanner_manager()
print(f"DEPENDENCIES_GET_SCANNER_MANAGER id={id(mgr)}")
scanner_router.scanner_candidates(scanner_manager=mgr)
print(f"API_ROUTER_RESOLUTION id={id(mgr)}")
rt_mgr = runtime_debug.deps.get_scanner_manager()
print(f"DEBUG_RUNTIME_RESOLUTION id={id(rt_mgr)}")
