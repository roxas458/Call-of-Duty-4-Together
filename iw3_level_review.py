"""Offline review of a developer test-map evidence record, not an engine verifier."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from iw3_trace import compare, read_trace

ROOT=Path(__file__).resolve().parent
LIMIT=16384
CHECKS=("sdk_compilation","map_load","single_init","membership_change",
        "late_join","map_restart")
LABEL=re.compile(r"[A-Za-z0-9][A-Za-z0-9_. -]{0,79}")
DIGEST=re.compile(r"[0-9a-f]{64}")

def source_digest():
    return hashlib.sha256((ROOT/"iw3_test"/"cod4t_probe.gsc").read_bytes()).hexdigest()

def validate(record):
    keys={"schema","scope","game_version","sdk_version","test_level","script_sha256","observations"}
    if not isinstance(record,dict) or set(record)!=keys:
        raise ValueError("Unexpected review fields.")
    if type(record["schema"]) is not int or record["schema"]!=1 or record["scope"]!="private_developer_map":
        raise ValueError("Unsupported review scope.")
    for key in ("game_version","sdk_version","test_level"):
        value=record[key]
        if not isinstance(value,str) or not LABEL.fullmatch(value):
            raise ValueError("Invalid metadata label.")
    digest=record["script_sha256"]
    if not isinstance(digest,str) or not DIGEST.fullmatch(digest):
        raise ValueError("Invalid script fingerprint.")
    observations=record["observations"]
    if not isinstance(observations,dict) or set(observations)!=set(CHECKS):
        raise ValueError("Unexpected observation fields.")
    if any(not isinstance(value,str) or value not in ("pass","fail","untested") for value in observations.values()):
        raise ValueError("Invalid observation status.")
    return record

def template():
    return {"schema":1,"scope":"private_developer_map",
            "game_version":"unrecorded","sdk_version":"unrecorded",
            "test_level":"unrecorded","script_sha256":source_digest(),
            "observations":dict.fromkeys(CHECKS,"untested")}

def review(record,left=None,right=None):
    record=validate(record)
    checks=record["observations"]
    pending=[k for k in CHECKS if checks[k]=="untested"]
    failed=[k for k in CHECKS if checks[k]=="fail"]
    current=record["script_sha256"]==source_digest()
    trace=compare(left,right) if left is not None and right is not None else None
    missing_metadata=any(record[k]=="unrecorded" for k in ("game_version","sdk_version","test_level"))
    if not current:
        status="source_mismatch"
    elif failed or (trace and trace["status"]=="mismatch"):
        status="review_failed"
    elif pending or missing_metadata or not trace or trace["status"]!="match" or trace["overlap"]<2:
        status="evidence_incomplete"
    else:
        status="reported_test_consistent"
    return {"schema":1,"status":status,"script_matches":current,
            "pending":pending,"failed":failed,"metadata_missing":missing_metadata,
            "trace":trace,"engine_execution_verified":False,
            "campaign_compatibility":"unverified"}

def load_record(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Review record exceeds size limit.")
    return json.loads(raw.decode("utf-8"))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--template",action="store_true")
    mode.add_argument("--review",type=Path)
    parser.add_argument("--left",type=Path)
    parser.add_argument("--right",type=Path)
    args=parser.parse_args()
    if bool(args.left)!=bool(args.right):
        parser.error("Provide both client traces or neither.")
    try:
        if args.template:
            result=template()
        else:
            result=review(load_record(args.review),
                          read_trace(args.left) if args.left else None,
                          read_trace(args.right) if args.right else None)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,RecursionError) as exc:
        parser.exit(2,f"Review rejected: {exc}\n")

if __name__=="__main__":
    main()
