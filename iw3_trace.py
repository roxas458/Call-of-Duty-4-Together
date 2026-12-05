"""Compare manually captured neutral IW3 display lines from one map run."""
import argparse
import json
from pathlib import Path
import re

PATTERN = re.compile(r"COD4T shared revision: ([0-9]{1,9}) \| participants: ([0-9]{1,5}) \| world: ([0-9]{1,9}) \| indicator: ([0-2])")
MAX_BYTES = 256 * 1024

def parse_trace(raw):
    if len(raw.encode("utf-8")) > MAX_BYTES:
        raise ValueError("Trace exceeds size limit.")
    frames = {}
    previous = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        match = PATTERN.fullmatch(line.strip())
        if not match:
            raise ValueError("Invalid snapshot line.")
        revision, count, world, indicator = map(int, match.groups())
        if revision < 1 or indicator != world % 3:
            raise ValueError("Invalid snapshot state.")
        state = (count, world, indicator)
        if previous is not None and revision < previous:
            raise ValueError("Use one recording per map run.")
        if revision in frames and frames[revision] != state:
            raise ValueError("Conflicting duplicate snapshot.")
        if previous is not None and revision > previous:
            old_world = frames[previous][1]
            if world < old_world or world - old_world > revision - previous:
                raise ValueError("Invalid world revision sequence.")
        frames[revision] = state
        previous = revision
    return frames

def compare(left, right):
    a, b = parse_trace(left), parse_trace(right)
    overlap = sorted(a.keys() & b.keys())
    mismatches = [rev for rev in overlap if a[rev] != b[rev]]
    status = "mismatch" if mismatches else ("match" if overlap else "no_overlap")
    return {"schema":1,"status":status,"overlap":len(overlap),
            "mismatches":mismatches,"left_frames":len(a),"right_frames":len(b),
            "engine_execution_verified":False}

def read_trace(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Trace exceeds size limit.")
    return raw.decode("utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left")
    parser.add_argument("right")
    args = parser.parse_args()
    try:
        report = compare(read_trace(args.left),read_trace(args.right))
    except (OSError,ValueError) as exc:
        parser.exit(2, f"Trace rejected: {exc}\n")
    print(json.dumps(report,indent=2))
    return 0 if report["status"] == "match" else 1

if __name__ == "__main__":
    raise SystemExit(main())
