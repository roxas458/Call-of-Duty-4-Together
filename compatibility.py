"""Read-only diagnostic adapter and reviewed installation inventory registry.

An inventory match identifies a recorded file set, never runtime support.
No game process, executable code, or engine memory is accessed.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Protocol
import json
import re
from installation import inventory, format_report

REGISTRY = Path(__file__).with_name("compatibility_registry.json")
DIGEST = re.compile(r"[0-9a-f]{64}")
REQUIRED = ("iw3sp.exe", "iw3mp.exe")

@dataclass(frozen=True)
class Profile:
    identifier: str
    fingerprints: tuple[str, str]

class DiagnosticAdapter(Protocol):
    def inspect(self, folder: str) -> dict: ...

class InstallationAdapter:
    def inspect(self, folder: str) -> dict:
        return inventory(folder)

def load_registry(path=REGISTRY):
    if path.stat().st_size > 65536:
        raise ValueError("Registry exceeds size limit.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("Unsupported registry schema.")
    rows = data.get("profiles")
    if not isinstance(rows, list) or len(rows) > 128:
        raise ValueError("Invalid registry profiles.")
    profiles = []
    identifiers, pairs = set(), set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid registry entry.")
        identifier, hashes = row.get("id"), row.get("sha256")
        if not isinstance(identifier, str) or not re.fullmatch(r"[a-z0-9_-]{1,48}", identifier):
            raise ValueError("Invalid profile identifier.")
        if not isinstance(hashes, dict) or set(hashes) != set(REQUIRED):
            raise ValueError("Incomplete file fingerprints.")
        pair = tuple(hashes[name] for name in REQUIRED)
        if not all(isinstance(h, str) and DIGEST.fullmatch(h) for h in pair):
            raise ValueError("Invalid fingerprint.")
        if identifier in identifiers or pair in pairs:
            raise ValueError("Duplicate registry profile.")
        identifiers.add(identifier)
        pairs.add(pair)
        profiles.append(Profile(identifier, pair))
    return tuple(profiles)

@dataclass(frozen=True)
class Assessment:
    status: str
    profile: str | None = None
    runtime_compatibility: str = "unverified"
    reason: str = ""

def assess(report, profiles):
    if not isinstance(report, dict) or report.get("schema") != 1:
        return Assessment("invalid_inventory", reason="Unsupported inventory schema.")
    entries = report.get("files")
    if not isinstance(entries, list) or len(entries) != len(REQUIRED):
        return Assessment("invalid_inventory", reason="Unexpected file list.")
    indexed = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            return Assessment("invalid_inventory", reason="Invalid file entry.")
        name = entry["name"]
        if name not in REQUIRED or name in indexed:
            return Assessment("invalid_inventory", reason="Unexpected or duplicate filename.")
        indexed[name] = entry
    hashes = []
    for name in REQUIRED:
        entry = indexed[name]
        if entry.get("status") != "readable":
            return Assessment("incomplete", reason=f"{name} could not be fully inventoried.")
        if entry.get("architecture") != "x86 PE32":
            return Assessment("unexpected_header", reason=f"{name} has an unexpected header.")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
            return Assessment("incomplete", reason=f"{name} has no valid fingerprint.")
        hashes.append(digest)
    for profile in profiles:
        if tuple(hashes) == profile.fingerprints:
            return Assessment("inventory_match", profile.identifier, reason="Exact recorded file fingerprints; runtime not tested.")
    return Assessment("unknown_build", reason="No matching reviewed inventory profile.")

def inspect_installation(folder, adapter=None, registry=REGISTRY):
    report = (adapter if adapter is not None else InstallationAdapter()).inspect(folder)
    try:
        assessment = assess(report, load_registry(registry))
    except (OSError, ValueError, RecursionError):
        assessment = Assessment("registry_unavailable", reason="Registry missing or invalid.")
    return {**report, "compatibility": asdict(assessment)}

def format_assessment(report):
    result = report["compatibility"]
    return (format_report(report) + "\nInventory status: " + result["status"]
            + "\nProfile: " + (result["profile"] or "none")
            + "\n" + result["reason"])
