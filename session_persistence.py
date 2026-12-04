"""Versioned local settings snapshots for the standalone dedicated prototype."""
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib
import hmac
import json
import os
import tempfile
from session_state import THEMES
from map_state import MAPS

LIMIT=16384

@dataclass(frozen=True)
class SavedSession:
    title: str = "Local session"
    theme: str = "forest"
    map_id: str = "grid"

def canonical(data):
    return json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")

def validate(data):
    if not isinstance(data,dict) or set(data)!={"title","theme","map_id"}:
        raise ValueError("Invalid session settings.")
    title,theme,map_id=data["title"],data["theme"],data["map_id"]
    if not isinstance(title,str) or not title.strip() or len(title)>40 or not title.isprintable():
        raise ValueError("Invalid title.")
    if not isinstance(theme,str) or theme not in THEMES or not isinstance(map_id,str) or map_id not in MAPS:
        raise ValueError("Unknown theme or layout.")
    return SavedSession(title.strip(),theme,map_id)

def encode(state):
    payload={"schema":1,"settings":asdict(validate(asdict(state)))}
    return canonical({**payload,"sha256":hashlib.sha256(canonical(payload)).hexdigest()})+b"\n"

def decode(raw):
    if len(raw)>LIMIT:
        raise ValueError("Save exceeds size limit.")
    obj=json.loads(raw.decode("utf-8"))
    if not isinstance(obj,dict) or set(obj)!={"schema","settings","sha256"} or type(obj["schema"]) is not int or obj["schema"]!=1:
        raise ValueError("Invalid save schema.")
    checksum=obj["sha256"]
    expected=hashlib.sha256(canonical({"schema":1,"settings":obj["settings"]})).hexdigest()
    if not isinstance(checksum,str) or not hmac.compare_digest(checksum.encode("utf-8"),expected.encode("ascii")):
        raise ValueError("Save checksum mismatch.")
    return validate(obj["settings"])

def read(path):
    with path.open("rb") as stream:
        return decode(stream.read(LIMIT+1))

def atomic_write(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    name=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".cod4t-",delete=False) as out:
            name=Path(out.name)
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name,path)
    finally:
        if name is not None:
            name.unlink(missing_ok=True)

class SessionStore:
    def __init__(self,path):
        self.path=Path(path)
        self.backup=self.path.with_name(self.path.name+".bak")
        self.last=None

    def load(self):
        for path,status in ((self.path,"primary"),(self.backup,"backup")):
            try:
                state=read(path)
            except (OSError,ValueError,RecursionError):
                continue
            self.last=state
            return state,status
        self.last=None
        return None,"unavailable"

    def save(self,state,force=False):
        if not force and state==self.last:
            try:
                if read(self.path)==state:
                    return False
            except (OSError,ValueError,RecursionError):
                pass
            # A recovered backup or missing primary must be repaired.
        raw=encode(state)
        try:
            previous=read(self.path)
        except (OSError,ValueError,RecursionError):
            previous=None
        if previous is not None:
            atomic_write(self.backup,encode(previous))
        atomic_write(self.path,raw)
        self.last=state
        return True

def capture(lobby):
    return SavedSession(lobby.session.title,lobby.session.theme,lobby.maps.current)

def restore(lobby,state):
    if lobby.members or lobby.maps.pending is not None:
        raise ValueError("Restore requires an empty lobby.")
    state=validate(asdict(state))
    lobby.session.title=state.title
    lobby.session.theme=state.theme
    lobby.session.phase="waiting"
    lobby.session.host_id=None
    lobby.session.revision+=1
    lobby.maps.current=state.map_id
    lobby.maps.generation+=1
    lobby.maps.loaded.clear()
