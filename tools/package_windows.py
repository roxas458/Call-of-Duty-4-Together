"""Package the diagnostic prototype, not original game content."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from native_bridge import invoke
from server import VERSION

SOURCES = (
    "launcher.py","server.py","client.py","dedicated_server.py","lobby_connection.py",
    "scene_state.py","scene_client.py","session_state.py","map_state.py","canvas_panel.py",
    "app_settings.py","installation.py","compatibility.py","native_bridge.py",
    "engine_adapters.py","installation_validation.py","diagnostic_session.py","session_persistence.py",
    "compatibility_registry.json","dedicated.example.json","Start-COD4T.cmd",
    "Start-Dedicated.cmd","README.md","CHANGELOG.md","docs/WINDOWS_VALIDATION.md","docs/SESSION_PERSISTENCE.md","docs/IW3_PROBE.md","iw3_test/cod4t_probe.gsc","iw3_trace.py","iw3_level_review.py","docs/LEVEL_COMPATIBILITY.md",
)
PROBE = "build/native/Release/cod4t_probe.exe"

def package(probe, destination):
    probe=Path(probe)
    info=invoke(probe,["--bridge-info"])
    if info.get("capability")!="installation_metadata":
        raise ValueError("Unexpected probe capability.")
    entries={name:(ROOT/name).read_bytes() for name in SOURCES}
    entries[PROBE]=probe.read_bytes()
    manifest={"schema":1,"version":VERSION,"runtime_integration":False,
              "files":{name:hashlib.sha256(data).hexdigest() for name,data in entries.items()}}
    entries["MANIFEST.json"]=json.dumps(manifest,indent=2).encode("utf-8")
    destination=Path(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(destination,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in entries.items():
            archive.writestr(name,data)
    verify(destination)
    return destination

def verify(path):
    with zipfile.ZipFile(path) as archive:
        expected=set(SOURCES)|{PROBE,"MANIFEST.json"}
        if set(archive.namelist())!=expected or len(archive.namelist())!=len(expected):
            raise ValueError("Unexpected archive contents.")
        manifest=json.loads(archive.read("MANIFEST.json"))
        if manifest["version"]!=VERSION or manifest["runtime_integration"] is not False:
            raise ValueError("Unexpected package version or scope.")
        if set(manifest["files"])!=expected-{"MANIFEST.json"}:
            raise ValueError("Incomplete manifest.")
        for name,digest in manifest["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest()!=digest:
                raise ValueError("Archive checksum mismatch.")
    return True

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    print(package(args.probe,args.output))

if __name__=="__main__":
    main()
