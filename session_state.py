"""Server-owned state for the standalone shared canvas."""
from dataclasses import dataclass

THEMES = {
    "forest": ("#17201e", "#293833"),
    "graphite": ("#20242a", "#343b45"),
    "ocean": ("#182b38", "#29495a"),
}

@dataclass
class SessionState:
    host_id: int | None = None
    phase: str = "waiting"
    title: str = "Local session"
    theme: str = "forest"
    revision: int = 0

    def snapshot(self):
        return {"host_id": self.host_id, "phase": self.phase, "title": self.title,
                "theme": self.theme, "revision": self.revision}

    def membership_changed(self, members):
        if not members:
            self.host_id = None
            self.phase = "waiting"
            self.title = "Local session"
            self.theme = "forest"
        elif self.host_id not in members:
            self.host_id = min(members)

    def configure(self, ident, message):
        if ident != self.host_id:
            return "host permission required"
        if self.phase != "waiting":
            return "configuration requires waiting phase"
        title, theme = message.get("title"), message.get("theme")
        if not isinstance(title, str) or not title.strip() or len(title) > 40 or not title.isprintable():
            return "invalid session title"
        if not isinstance(theme, str) or theme not in THEMES:
            return "invalid theme"
        self.title, self.theme = title.strip(), theme
        return None

    def transition(self, ident, phase, members):
        if ident != self.host_id:
            return "host permission required"
        if phase == "active" and self.phase == "waiting":
            if len(members) < 2 or not all(member.ready for member in members.values()):
                return "at least two ready participants required"
            self.phase = "active"
        elif phase == "waiting" and self.phase == "active":
            self.phase = "waiting"
            for member in members.values():
                member.ready = False
        else:
            return "invalid phase transition"
        return None
