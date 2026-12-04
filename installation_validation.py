"""Read-only validation of installation metadata; never establishes runtime support."""
from pathlib import Path
import argparse
import json
import re
from engine_adapters import scan_adapters, format_diagnostics

NAMES = ("iw3sp.exe", "iw3mp.exe")
DIGEST = re.compile(r"[0-9a-f]{64}")
MAX_REPORT = 65536

def index_files(entries):
    if not isinstance(entries,list) or len(entries)!=2:
        raise ValueError("Expected two file records.")
    result={}
    for entry in entries:
        if not isinstance(entry,dict):
            raise ValueError("Invalid file record.")
        name=entry.get("name")
        if not isinstance(name,str) or name not in NAMES or name in result:
            raise ValueError("Unexpected or duplicate filename.")
        result[name]=entry
    return result

def validate_report(report):
    """Assess metadata only. Reports are not proof of authenticity."""
    issues=[]
    def result(status, comparison):
        return {"schema":1,"status":status,"cross_check":comparison,
                "issues":issues,"runtime_compatibility":"unverified"}
    if not isinstance(report,dict) or type(report.get("schema")) is not int or report["schema"]!=1 or report.get("runtime_compatibility")!="unverified":
        issues.append("Unsupported report schema or runtime claim.")
        return result("invalid_report","not_performed")
    try:
        records=index_files(report.get("files"))
    except ValueError as exc:
        issues.append(str(exc))
        return result("invalid_report","not_performed")
    complete=True
    for name in NAMES:
        entry=records[name]
        if entry.get("status")!="readable":
            issues.append(name+": inventory incomplete.")
            complete=False
            continue
        size=entry.get("size")
        digest=entry.get("sha256")
        if type(size) is not int or size<=0 or not isinstance(digest,str) or not DIGEST.fullmatch(digest):
            issues.append(name+": invalid size or fingerprint.")
            return result("invalid_report","not_performed")
        if entry.get("architecture")!="x86 PE32":
            issues.append(name+": expected header not detected.")
            complete=False
    dirs=report.get("directories")
    if not isinstance(dirs,dict) or any(type(dirs.get(k)) is not bool for k in ("main","zone","mods")):
        issues.append("Invalid directory inventory.")
        return result("invalid_report","not_performed")
    if not dirs["main"]:
        complete=False
        issues.append("main directory not detected.")
    native=report.get("native")
    if not isinstance(native,dict) or native.get("status")!="ok":
        issues.append("Native cross-check unavailable.")
        return result("metadata_only" if complete else "incomplete","not_performed")
    if native.get("runtime_compatibility")!="unverified":
        issues.append("Unexpected native runtime claim.")
        return result("invalid_report","not_performed")
    try:
        other=index_files(native.get("files"))
    except ValueError as exc:
        issues.append(str(exc))
        return result("invalid_report","not_performed")
    discrepancies=False
    for name in NAMES:
        entry, row=records[name],other[name]
        if any(type(row.get(k)) is not bool for k in ("present","readable","pe32")) or type(row.get("bytes")) is not int or row["bytes"]<0:
            issues.append(name+": invalid native record.")
            return result("invalid_report","not_performed")
        if entry.get("status")=="readable" and (
            not row["present"] or not row["readable"] or
            row["bytes"]!=entry["size"] or
            row["pe32"]!=(entry.get("architecture")=="x86 PE32")
        ):
            discrepancies=True
            issues.append(name+": Python and native metadata disagree.")
        elif entry.get("status")=="missing" and row["present"]:
            discrepancies=True
            issues.append(name+": file presence differs.")
    if discrepancies:
        return result("discrepancy","mismatch")
    if not complete:
        return result("incomplete","partial")
    return result("metadata_consistent","match")

def scan_validated(folder):
    report=scan_adapters(folder)
    return {**report,"validation":validate_report(report)}

def format_validated(report):
    validation=report["validation"]
    return "\n".join((format_diagnostics(report),
                      "Installation validation: "+validation["status"],
                      "Native cross-check: "+validation["cross_check"],
                      *validation["issues"]))

def load_report(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(MAX_REPORT+1)
    if len(raw)>MAX_REPORT:
        raise ValueError("Report exceeds size limit.")
    return json.loads(raw.decode("utf-8"))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--folder")
    mode.add_argument("--report",type=Path)
    args=parser.parse_args()
    try:
        result=scan_validated(args.folder) if args.folder else validate_report(load_report(args.report))
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,RecursionError) as exc:
        parser.exit(2,f"Validation failed: {exc}\n")

if __name__=="__main__":
    main()
