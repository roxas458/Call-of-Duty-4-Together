"""Real compiled helper, synthetic fixtures, full diagnostic pipeline."""
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from diagnostic_session import run_diagnostics
from test_diagnostic_session import fixture
from native_bridge import scan_native

probe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as root:
    original=fixture(root)
    with patch("engine_adapters.scan_native",side_effect=lambda folder:scan_native(folder,probe)):
        result=run_diagnostics(root)
    assert result["validation"]["status"]=="metadata_consistent",result
    assert result["diagnostic_session"]["status"]=="metadata_checked"
    assert result["runtime_compatibility"]=="unverified"
    assert Path(root,"iw3sp.exe").read_bytes()==original
