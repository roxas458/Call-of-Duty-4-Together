"""Abstract shared canvas layouts, unrelated to the original game."""
from dataclasses import dataclass, field
import hashlib
import json

MAPS = {
    "grid": {"title": "Open Grid", "objects": []},
    "garden": {"title": "Geometry Garden", "objects": [[100,90,22],[520,90,22],[100,270,22],[520,270,22]]},
    "mosaic": {"title": "Color Mosaic", "objects": [[160,120,26],[480,240,26],[480,120,15],[160,240,15]]},
}

def fingerprint(map_id):
    return hashlib.sha256(json.dumps(MAPS[map_id], sort_keys=True, separators=(",", ":")).encode()).hexdigest()

@dataclass
class MapState:
    current: str = "grid"
    pending: str | None = None
    generation: int = 0
    loaded: set = field(default_factory=set)

    def snapshot(self):
        return {"current": self.current, "pending": self.pending,
                "generation": self.generation, "loaded": sorted(self.loaded),
                "fingerprint": fingerprint(self.pending or self.current)}

    def select(self, ident, host, map_id):
        if ident != host:
            return "host permission required"
        if not isinstance(map_id, str) or map_id not in MAPS:
            return "unknown map"
        if self.pending is not None or map_id == self.current:
            return "map unchanged or transition pending"
        self.generation += 1
        self.pending = map_id
        self.loaded.clear()
        return None

    def acknowledge(self, ident, generation, digest, members):
        if self.pending is None or type(generation) is not int or generation != self.generation:
            return "stale map confirmation"
        if ident not in members or digest != fingerprint(self.pending):
            return "map fingerprint mismatch"
        self.loaded.add(ident)
        return None

    def finish_if_ready(self, members):
        self.loaded.intersection_update(members)
        if self.pending is not None and members and self.loaded == set(members):
            self.current = self.pending
            self.pending = None
            self.loaded.clear()
            return True
        return False

    def cancel(self, ident, host):
        if ident != host or self.pending is None:
            return "no authorized pending transition"
        self.pending = None
        self.generation += 1
        self.loaded.clear()
        return None

    def reset(self):
        self.current = "grid"
        self.pending = None
        self.generation += 1
        self.loaded.clear()
