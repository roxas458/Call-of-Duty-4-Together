"""Local read-only subprocess bridge for the separately built COD4T probe."""
from pathlib import Path
import json
import re
import subprocess
from server import VERSION

ROOT = Path(__file__).resolve().parent
SCHEMA = 1
LIMIT = 16384
TIMEOUT = 5
NAMES = ("iw3sp.exe", "iw3mp.exe")

def locate_probe():
    name = "cod4t_probe.exe" if __import__("os").name == "nt" else "cod4t_probe"
    for relative in ("build/native/Release", "build/native"):
        candidate = ROOT / relative / name
        if candidate.is_file():
            return candidate
    return None

def invoke(probe, args):
    result = subprocess.run([str(probe.resolve()), *args], cwd=ROOT, shell=False,
                            stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=TIMEOUT, check=False)
    if result.returncode != 0:
        raise ValueError("Native probe returned an error.")
    if len(result.stdout) > LIMIT:
        raise ValueError("Native response exceeds size limit.")
    data = json.loads(result.stdout.decode("utf-8"))
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != SCHEMA:
        raise ValueError("Unsupported native schema.")
    if data.get("version") != VERSION:
        raise ValueError("Native version mismatch.")
    return data

def validate_scan(data):
    entries = data.get("files")
    if data.get("runtime_compatibility") != "unverified" or not isinstance(entries, list) or len(entries) != 2:
        raise ValueError("Unexpected native report.")
    clean = []
    for name, row in zip(NAMES, entries):
        if not isinstance(row, dict) or row.get("name") != name:
            raise ValueError("Unexpected native filename.")
        if any(type(row.get(k)) is not bool for k in ("present","readable","pe32")):
            raise ValueError("Invalid native flags.")
        if type(row.get("bytes")) is not int or not 0 <= row["bytes"] < 2**64:
            raise ValueError("Invalid native size.")
        version = row.get("file_version")
        if not isinstance(version, str) or not re.fullmatch(r"unavailable|[0-9]{1,5}(\.[0-9]{1,5}){3}", version):
            raise ValueError("Invalid file version.")
        clean.append({k:row[k] for k in ("name","present","readable","pe32","bytes","file_version")})
    return clean

def scan_native(folder, probe=None):
    """Use a project-built helper only; explicit probe argument is for developer tests."""
    probe = Path(probe) if probe is not None else locate_probe()
    if probe is None or not probe.is_file():
        return {"status":"unavailable","reason":"Optional native probe has not been built."}
    try:
        info = invoke(probe, ["--bridge-info"])
        if info.get("capability") != "installation_metadata":
            raise ValueError("Unexpected native capability.")
        data = invoke(probe, ["--json", str(Path(folder).resolve())])
        return {"status":"ok","version":VERSION,"files":validate_scan(data),
                "runtime_compatibility":"unverified"}
    except subprocess.TimeoutExpired:
        return {"status":"timeout","reason":"Native probe exceeded its time limit."}
    except (OSError, ValueError, RecursionError):
        return {"status":"error","reason":"Native probe failed or returned an incompatible response."}

def format_native(report):
    result = report["native"]
    lines = ["Native bridge: " + result["status"]]
    if result["status"] == "ok":
        for row in result["files"]:
            lines.append(row["name"] + " version: " + row["file_version"])
    else:
        lines.append(result["reason"])
    return "\n".join(lines)
