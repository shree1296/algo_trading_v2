from pathlib import Path

FILE = Path("backend_v2/core/lifecycle.py")

if not FILE.exists():
    print(f"ERROR: {FILE} not found")
    raise SystemExit(1)

with FILE.open("r", encoding="utf-8") as f:
    lines = f.readlines()

start = None
end = None

for i, line in enumerate(lines):
    if (
        "from backend_v2.layer9_execution.execution_runtime import ExecutionRuntime"
        in line
        and "execution_manager" not in line
    ):
        start = i

    if (
        'execution_manager = self.dependency_container.resolve("execution_manager")'
        in line
    ):
        end = i

print(f"start={start}, end={end}")

if start is None or end is None:
    print("FAILED: Could not locate patch markers.")
    raise SystemExit(1)

new_lines = []

new_lines.append(
    "        from backend_v2.layer9_execution.execution_runtime import ExecutionRuntime\n"
)
new_lines.append("\n")

services = [
    "execution_registry",
    "order_builder",
    "order_validator",
    "broker_router",
    "slippage_engine",
    "execution_monitor",
    "order_manager",
    "position_manager",
    "trailing_stop",
]

for svc in services:
    cls = "".join(part.capitalize() for part in svc.split("_"))

    new_lines.append(
        f'        {svc} = self.dependency_container.resolve("{svc}")\n'
    )
    new_lines.append(f"        if {svc} is None:\n")
    new_lines.append(f"            {svc} = {cls}()\n")
    new_lines.append(
        f'            self.dependency_container.register("{svc}", {svc})\n'
    )
    new_lines.append(
        f'        self.service_registry.register("{svc}", {svc})\n'
    )
    new_lines.append("\n")

new_lines.append(
    '        execution_engine = self.dependency_container.resolve("execution_engine")\n'
)
new_lines.append("        if execution_engine is None:\n")
new_lines.append("            execution_engine = ExecutionEngine(\n")
new_lines.append("                order_builder=order_builder,\n")
new_lines.append("                order_validator=order_validator,\n")
new_lines.append("                broker_router=broker_router,\n")
new_lines.append("                slippage_engine=slippage_engine,\n")
new_lines.append("                execution_monitor=execution_monitor,\n")
new_lines.append("            )\n")
new_lines.append(
    '            self.dependency_container.register("execution_engine", execution_engine)\n'
)
new_lines.append(
    '        self.service_registry.register("execution_engine", execution_engine)\n'
)
new_lines.append("\n")

new_lines.append(
    '        stop_loss_engine = self.dependency_container.resolve("stop_loss_engine")\n'
)
new_lines.append("        if stop_loss_engine is None:\n")
new_lines.append(
    "            from backend_v2.layer8_risk.stoploss_engine import StopLossEngine as SLE\n"
)
new_lines.append("            stop_loss_engine = SLE()\n")
new_lines.append(
    '            self.dependency_container.register("stop_loss_engine", stop_loss_engine)\n'
)
new_lines.append(
    '        self.service_registry.register("stop_loss_engine", stop_loss_engine)\n'
)
new_lines.append("\n")

new_lines.append(
    '        execution_manager = self.dependency_container.resolve("execution_manager")\n'
)

lines[start : end + 1] = new_lines

with FILE.open("w", encoding="utf-8") as f:
    f.writelines(lines)

print("SUCCESS: lifecycle.py patched successfully.")