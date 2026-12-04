"""Read-only local installation inventory. No runtime engine access."""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib
import json
import struct
import argparse

NAMES = ("iw3sp.exe", "iw3mp.exe")
MAX_HASH_BYTES = 256 * 1024 * 1024

@dataclass(frozen=True)
class FileInfo:
    name: str
    status: str
    size: int | None = None
    architecture: str = "unknown"
    sha256: str | None = None

def inspect_file(path):
    try:
        if not path.is_file():
            return FileInfo(path.name, "missing")
        before = path.stat()
        size = before.st_size
        with path.open("rb") as stream:
            dos = stream.read(64)
            architecture = "unrecognized"
            if len(dos) == 64 and dos[:2] == b"MZ":
                offset = struct.unpack_from("<I", dos, 60)[0]
                if 64 <= offset <= size - 26:
                    stream.seek(offset)
                    pe = stream.read(26)
                    if len(pe) == 26 and pe[:4] == b"PE\0\0":
                        machine = struct.unpack_from("<H", pe, 4)[0]
                        optional_size = struct.unpack_from("<H", pe, 20)[0]
                        magic = struct.unpack_from("<H", pe, 24)[0]
                        if 2 <= optional_size <= size - offset - 24:
                            architecture = {(0x14c,0x10b):"x86 PE32",(0x8664,0x20b):"x64 PE32+"}.get((machine,magic),"other PE")
            if size > MAX_HASH_BYTES:
                return FileInfo(path.name, "hash size limit", size, architecture)
            stream.seek(0)
            digest = hashlib.sha256()
            count = 0
            while chunk := stream.read(1024 * 1024):
                count += len(chunk)
                if count > MAX_HASH_BYTES:
                    return FileInfo(path.name, "hash size limit", size, architecture)
                digest.update(chunk)
        after = path.stat()
        if count != size or before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns:
            return FileInfo(path.name, "changed during scan", size, architecture)
        return FileInfo(path.name,"readable",size,architecture,digest.hexdigest())
    except OSError:
        return FileInfo(path.name,"inaccessible")

def inventory(folder):
    if not folder or not Path(folder).is_dir():
        raise ValueError("Choose an existing installation directory.")
    root = Path(folder)
    return {
        "schema": 1,
        "runtime_compatibility": "unverified",
        "files": [asdict(inspect_file(root / name)) for name in NAMES],
        "directories": {name: (root / name).is_dir() for name in ("main","zone","mods")},
    }

def format_report(report):
    lines = ["Installation inventory — read only"]
    for entry in report["files"]:
        lines.append(f'{entry["name"]}: {entry["status"]}')
        if entry["size"] is not None:
            lines.append(f'  Size: {entry["size"]:,} bytes | Header: {entry["architecture"]}')
        if entry["sha256"]:
            lines.append(f'  SHA-256: {entry["sha256"]}')
    lines.append("Directories: " + ", ".join(f"{k}={'present' if v else 'absent'}" for k,v in report["directories"].items()))
    lines.append("Runtime compatibility: UNVERIFIED")
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder")
    parser.add_argument("--json", action="store_true", help="Print path-free JSON inventory")
    args = parser.parse_args()
    try:
        report = inventory(args.folder)
    except (OSError,ValueError) as exc:
        parser.exit(2, f"Inventory failed: {exc}\n")
    print(json.dumps(report,indent=2) if args.json else format_report(report))

if __name__ == "__main__":
    main()
