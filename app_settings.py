"""Local preferences and read-only installation checks."""
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from lobby_connection import validate_settings

@dataclass
class Preferences:
    name: str = "Player"
    port: int = 27041
    game_dir: str = ""
    palette: str = "forest"

def default_path():
    return Path.home() / ".cod4t" / "preferences.json"

def load(path):
    try:
        if path.stat().st_size > 16384:
            return Preferences()
        data = json.loads(path.read_text(encoding="utf-8"))
        name, port = validate_settings(data["name"], data["port"])
        directory = data.get("game_dir", "")
        palette = data.get("palette", "forest")
        return Preferences(name, port, directory if isinstance(directory,str) else "",
                           palette if palette in ("forest","graphite","ocean") else "forest")
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return Preferences()

def save(path, prefs):
    name, port = validate_settings(prefs.name, prefs.port)
    if prefs.palette not in ("forest","graphite","ocean"):
        raise ValueError("Invalid palette")
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(asdict(Preferences(name,port,prefs.game_dir,prefs.palette)),ensure_ascii=False,indent=2),encoding="utf-8")
    temp.replace(path)

def inspect_folder(folder):
    root = Path(folder)
    if not folder or not root.is_dir():
        raise ValueError("Choose an existing directory.")
    lines = []
    for name in ("iw3sp.exe","iw3mp.exe"):
        candidate = root / name
        try:
            lines.append(f"{name}: {candidate.stat().st_size:,} bytes" if candidate.is_file() else f"{name}: missing")
        except OSError:
            lines.append(f"{name}: inaccessible")
    return "\n".join(lines) + "\nRuntime compatibility: UNVERIFIED."
