"""Lifecycle and capability management for read-only diagnostic components."""
from dataclasses import dataclass, asdict
from collections import deque
from typing import Protocol
from compatibility import inspect_installation, format_assessment
from native_bridge import scan_native, format_native

@dataclass(frozen=True)
class Event:
    sequence: int
    adapter: str
    state: str

class Adapter(Protocol):
    identifier: str
    capabilities: tuple[str, ...]
    def inspect(self, folder: str) -> dict: ...

class PythonAdapter:
    identifier = "python_inventory"
    capabilities = ("file_inventory", "sha256", "profile_assessment")
    def inspect(self, folder):
        return inspect_installation(folder)

class NativeAdapter:
    identifier = "native_probe"
    capabilities = ("installation_metadata", "file_version")
    def inspect(self, folder):
        return scan_native(folder)

class AdapterManager:
    """Single-use diagnostic session. No connection to a game process."""
    def __init__(self, primary=None, optional=None):
        self.primary = primary if primary is not None else PythonAdapter()
        self.optional = optional if optional is not None else NativeAdapter()
        if self.primary.identifier == self.optional.identifier:
            raise ValueError("Duplicate adapter identifier.")
        self.adapters = (self.primary, self.optional)
        self.states = {a.identifier: "idle" for a in self.adapters}
        self.events = deque(maxlen=32)
        self.sequence = 0
        self.state = "idle"

    def transition(self, adapter, state):
        allowed = {"idle": {"running"}, "running": {"ready","unavailable","timeout","error"}}
        if state not in allowed.get(self.states[adapter.identifier], set()):
            raise RuntimeError("Invalid adapter lifecycle transition.")
        self.states[adapter.identifier] = state
        self.sequence += 1
        self.events.append(Event(self.sequence, adapter.identifier, state))

    def monitor(self):
        return {
            "schema": 1,
            "state": self.state,
            "adapters": [
                {"id": a.identifier, "state": self.states[a.identifier],
                 "declared_capabilities": list(a.capabilities),
                 "available_capabilities": list(a.capabilities) if self.states[a.identifier] == "ready" else []}
                for a in self.adapters
            ],
            "events": [asdict(event) for event in self.events],
            "runtime_integration": False,
        }

    def scan(self, folder):
        if self.state != "idle":
            raise RuntimeError("Create a new manager for another scan.")
        self.state = "running"
        self.transition(self.primary, "running")
        try:
            report = self.primary.inspect(folder)
            if not isinstance(report, dict) or report.get("runtime_compatibility") != "unverified":
                raise ValueError("Invalid diagnostic report.")
        except (OSError, ValueError, RecursionError):
            self.transition(self.primary, "error")
            self.state = "error"
            raise
        self.transition(self.primary, "ready")
        self.transition(self.optional, "running")
        try:
            native = self.optional.inspect(folder)
            if not isinstance(native, dict) or native.get("status") not in ("ok","unavailable","timeout","error"):
                raise ValueError("Invalid optional report.")
        except (OSError, ValueError, RecursionError):
            native = {"status":"error","reason":"Optional diagnostic adapter failed."}
        self.transition(self.optional, "ready" if native["status"] == "ok" else native["status"])
        self.state = "complete" if native["status"] == "ok" else "degraded"
        return {**report, "native": native, "adapter_monitor": self.monitor()}

def scan_adapters(folder):
    return AdapterManager().scan(folder)

def format_monitor(report):
    monitor = report["adapter_monitor"]
    lines = ["Adapter monitor: " + monitor["state"]]
    for adapter in monitor["adapters"]:
        capabilities = ", ".join(adapter["available_capabilities"]) or "none"
        lines.append(f'{adapter["id"]}: {adapter["state"]} | {capabilities}')
    return "\n".join(lines)

def format_diagnostics(report):
    return "\n".join((format_assessment(report), format_native(report), format_monitor(report)))
