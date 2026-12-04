"""Local diagnostic session with bounded, path-free event journal."""
import argparse
from collections import deque
from dataclasses import dataclass, asdict
import json
from time import monotonic
from installation_validation import scan_validated, format_validated
from server import VERSION

@dataclass(frozen=True)
class Event:
    sequence: int
    component: str
    status: str
    elapsed_ms: int

class Journal:
    def __init__(self):
        self.started = monotonic()
        self.events = deque(maxlen=32)
        self.sequence = 0

    def add(self, component, status):
        self.sequence += 1
        self.events.append(Event(self.sequence, component, status,
                                 max(0, int((monotonic()-self.started)*1000))))

    def snapshot(self):
        return [asdict(event) for event in self.events]

class DiagnosticFailure(ValueError):
    def __init__(self, journal):
        super().__init__("Installation scan failed. Check the selected directory.")
        self.report = {"schema":1,"version":VERSION,"status":"error",
                       "code":"scan_failed","events":journal.snapshot(),
                       "runtime_compatibility":"unverified"}

def run_diagnostics(folder):
    journal=Journal()
    journal.add("session","started")
    try:
        report=scan_validated(folder)
    except (OSError,ValueError,RecursionError) as exc:
        journal.add("session","error")
        raise DiagnosticFailure(journal) from exc
    for event in report["adapter_monitor"]["events"]:
        journal.add(event["adapter"],event["state"])
    validation=report["validation"]
    journal.add("validation",validation["status"])
    status = "review_required" if validation["status"] in (
        "invalid_report","discrepancy","incomplete") else (
        "metadata_checked" if validation["status"]=="metadata_consistent" else "partial")
    journal.add("session",status)
    summary={"schema":1,"version":VERSION,"status":status,
             "events":journal.snapshot(),"runtime_compatibility":"unverified"}
    return {**report,"diagnostic_session":summary}

def format_session(report):
    if "diagnostic_session" not in report:
        return "Diagnostic session: error\n"+report["code"]+"\nRuntime compatibility: UNVERIFIED"
    session=report["diagnostic_session"]
    lines=[format_validated(report),"Diagnostic session: "+session["status"],"Diagnostic events:"]
    for event in session["events"]:
        lines.append(f'{event["sequence"]:02d} | {event["component"]} | {event["status"]}')
    return "\n".join(lines)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    args=parser.parse_args()
    try:
        report=run_diagnostics(args.folder)
    except DiagnosticFailure as exc:
        print(json.dumps(exc.report,indent=2))
        return 2
    print(json.dumps(report,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
