"""CTest integration: execute the compiled helper against synthetic files."""
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from native_bridge import scan_native

with tempfile.TemporaryDirectory() as root:
    Path(root,"iw3sp.exe").write_bytes(b"synthetic")
    result=scan_native(root,Path(sys.argv[1]))
    assert result["status"] == "ok", result
    assert result["runtime_compatibility"] == "unverified"
    sp,mp=result["files"]
    assert sp["present"] and sp["readable"] and not sp["pe32"]
    assert sp["bytes"] == 9
    assert not mp["present"]
