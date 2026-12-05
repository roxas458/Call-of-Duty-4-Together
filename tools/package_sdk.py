"""Build a source-only SDK feasibility kit; never compile or modify game files."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from iw3_level_review import template
from server import VERSION

SOURCES=("iw3_test/cod4t_probe.gsc","iw3_trace.py","iw3_level_review.py",
         "docs/IW3_PROBE.md","docs/LEVEL_COMPATIBILITY.md","docs/ALPHA_PREPARATION.md")
RECORD="level-review.json"
MANIFEST="SDK-MANIFEST.json"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def build(destination):
    entries={name:(ROOT/name).read_bytes() for name in SOURCES}
    entries[RECORD]=json.dumps(template(),indent=2).encode("utf-8")
    manifest={"schema":1,"version":VERSION,"scope":"sdk_feasibility_source",
              "gsc_compiled":False,"engine_execution_verified":False,
              "campaign_compatibility":"unverified",
              "files":{name:digest(data) for name,data in entries.items()}}
    entries[MANIFEST]=json.dumps(manifest,indent=2).encode("utf-8")
    destination=Path(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(destination,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in sorted(entries.items()):
            item=zipfile.ZipInfo(name,date_time=(2020,1,1,0,0,0))
            item.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(item,data)
    verify(destination)
    return destination

def verify(path):
    expected=set(SOURCES)|{RECORD,MANIFEST}
    with zipfile.ZipFile(path) as archive:
        names=archive.namelist()
        if len(names)!=len(expected) or set(names)!=expected:
            raise ValueError("Unexpected kit contents.")
        if any(item.file_size>262144 for item in archive.infolist()):
            raise ValueError("Kit entry exceeds size limit.")
        manifest=json.loads(archive.read(MANIFEST))
        if (manifest.get("schema")!=1 or manifest.get("version")!=VERSION
                or manifest.get("scope")!="sdk_feasibility_source"
                or manifest.get("gsc_compiled") is not False
                or manifest.get("engine_execution_verified") is not False
                or manifest.get("campaign_compatibility")!="unverified"
                or set(manifest.get("files",{}))!=expected-{MANIFEST}):
            raise ValueError("Invalid source-kit manifest.")
        for name,checksum in manifest["files"].items():
            if digest(archive.read(name))!=checksum:
                raise ValueError("Kit checksum mismatch.")
        record=json.loads(archive.read(RECORD))
        if record!=template() or record["script_sha256"]!=digest(archive.read("iw3_test/cod4t_probe.gsc")):
            raise ValueError("Evidence template does not match packaged script.")
    return True

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output",type=Path)
    mode.add_argument("--verify",type=Path)
    args=parser.parse_args()
    if args.output:
        print(build(args.output))
    else:
        verify(args.verify)
        print("Source kit verified; engine execution unverified.")

if __name__=="__main__":
    main()
