"""Check the extracted Windows package using synthetic metadata only."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

with tempfile.TemporaryDirectory() as root:
    root=Path(root)
    app=root/"extracted package"
    with zipfile.ZipFile(sys.argv[1]) as archive:
        archive.extractall(app)
    fixture=root/"synthetic installation"
    fixture.mkdir()
    result=subprocess.run([sys.executable,str(app/"diagnostic_session.py"),str(fixture)],
                          cwd=app,capture_output=True,timeout=20,check=True)
    report=json.loads(result.stdout)
    assert report["native"]["status"]=="ok",report
    assert report["validation"]["status"]=="incomplete",report
    assert report["runtime_compatibility"]=="unverified"
    assert not list(fixture.iterdir())
    subprocess.run([sys.executable,"-c","import launcher, dedicated_server, client, scene_client"],
                   cwd=app,timeout=15,check=True)
    print("Extracted package smoke checks passed.")
