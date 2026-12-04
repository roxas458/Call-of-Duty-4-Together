"""Local shared-canvas demo. Displays only abstract colored markers."""
import math
import queue
import tkinter as tk
from tkinter import ttk
from lobby_connection import LobbyConnection, validate_settings
from scene_state import WIDTH, HEIGHT, interpolate, interpolate_angle
from server import VERSION
from session_state import THEMES
from map_state import MAPS, fingerprint

COLORS = ("#79bdc7", "#dfb676", "#a9c49b", "#bb9bdb")

class Scene:
    def __init__(self, root):
        self.root = root
        root.title(f"COD4T {VERSION} | Shared canvas demo")
        self.name = tk.StringVar(value="Observer")
        self.port = tk.StringVar(value="27041")
        self.status = tk.StringVar(value="Offline")
        self.events = queue.Queue(maxsize=256)
        self.conn = None
        self.player_id = None
        self.revision = -1
        self.seq = 0
        self.targets = {}
        self.positions = {}
        self.keys = set()
        self.theme = 'forest'
        self.session_revision = -1
        self.map_id = 'grid'
        self.map_generation = 0
        self.pending_map = None
        self.acked_generation = -1
        bar = ttk.Frame(root, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="Name").pack(side="left")
        ttk.Entry(bar, textvariable=self.name, width=15).pack(side="left", padx=4)
        ttk.Label(bar, text="Port").pack(side="left")
        ttk.Entry(bar, textvariable=self.port, width=7).pack(side="left", padx=4)
        self.join_button = ttk.Button(bar, text="Join", command=self.join)
        self.join_button.pack(side="left")
        ttk.Button(bar, text="Leave", command=self.leave).pack(side="left")
        ttk.Label(root, textvariable=self.status, padding=8).pack(anchor="w")
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#17201e", highlightthickness=0)
        self.canvas.pack(padx=8)
        ttk.Label(root, text="Click the canvas, then use arrow keys to move your marker.", padding=8).pack()
        self.canvas.bind("<Button-1>", lambda event: self.canvas.focus_set())
        self.canvas.bind("<KeyPress>", lambda event: self.keys.add(event.keysym))
        self.canvas.bind("<KeyRelease>", lambda event: self.keys.discard(event.keysym))
        self.canvas.bind("<FocusOut>", lambda event: self.keys.clear())
        self.canvas.bind("<Unmap>", lambda event: self.keys.clear())
        root.protocol("WM_DELETE_WINDOW", self.exit)
        root.after(100, self.poll)
        root.after(33, self.render)
        root.after(100, self.move)

    def join(self):
        if self.conn is not None:
            return
        try:
            name, port = validate_settings(self.name.get(), self.port.get())
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.events = queue.Queue(maxsize=256)
        self.conn = LobbyConnection(self.events)
        self.conn.start(name, port)
        self.join_button.configure(state="disabled")
        self.status.set("Connecting…")
        conn = self.conn
        self.root.after(5000, lambda: self.timeout(conn))

    def timeout(self, conn):
        if self.conn is conn and self.player_id is None:
            self.leave("Handshake timeout")

    def leave(self, message="Offline"):
        if self.conn:
            self.conn.close()
        self.conn = None
        self.events = queue.Queue(maxsize=256)
        self.player_id = None
        self.revision = -1
        self.seq = 0
        self.theme = 'forest'
        self.session_revision = -1
        self.map_id = 'grid'
        self.map_generation = 0
        self.pending_map = None
        self.acked_generation = -1
        self.keys.clear()
        self.targets.clear()
        self.positions.clear()
        self.join_button.configure(state="normal")
        self.status.set(message)

    def poll(self):
        for _ in range(50):
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            kind = event.get("type")
            if kind == "welcome":
                self.player_id = event["id"]
                if self.conn:
                    self.conn.send({"type": "observe"})
                self.status.set(f"Connected as #{self.player_id}")
                self.canvas.focus_set()
            elif kind == "lobby":
                state = event["session"]
                if state["revision"] >= self.session_revision:
                    self.session_revision = state["revision"]
                    self.theme = state["theme"]
                    info = event["map"]
                    if info["current"] != self.map_id or info["generation"] != self.map_generation:
                        self.targets.clear()
                        self.positions.clear()
                    self.map_id = info["current"]
                    self.map_generation = info["generation"]
                    self.pending_map = info["pending"]
                    if self.pending_map and self.acked_generation != self.map_generation:
                        if self.pending_map in MAPS and fingerprint(self.pending_map) == info["fingerprint"]:
                            self.acked_generation = self.map_generation
                            self.conn.send({"type": "map_loaded", "generation": self.map_generation, "fingerprint": fingerprint(self.pending_map)})
                    if self.pending_map:
                        self.status.set("Loading " + self.pending_map)
            elif kind == "scene" and event["revision"] > self.revision and event["map_generation"] == self.map_generation and event["map_id"] == self.map_id:
                self.revision = event["revision"]
                self.targets = {m["id"]: m for m in event["markers"]}
                self.positions = {i: p for i, p in self.positions.items() if i in self.targets}
                self.status.set(f"Loading {self.pending_map}" if self.pending_map else f"{self.map_id} • {len(self.targets)} markers • revision {self.revision}")
            elif kind in ("error", "transport_error"):
                self.status.set(event.get("message", "Connection error"))
            elif kind == "disconnected":
                self.leave("Disconnected")
                break
        self.root.after(50, self.poll)

    def move(self):
        if self.conn and self.player_id is not None and self.pending_map is None and self.canvas.focus_get() == self.canvas:
            dx = int("Right" in self.keys) - int("Left" in self.keys)
            dy = int("Down" in self.keys) - int("Up" in self.keys)
            if dx or dy:
                self.seq += 1
                self.conn.send({"type": "marker_move", "dx": dx, "dy": dy, "seq": self.seq, "map_generation": self.map_generation})
        self.root.after(100, self.move)

    def render(self):
        self.canvas.delete("all")
        background, grid = THEMES[self.theme]
        self.canvas.configure(bg=background)
        for x in range(0, WIDTH, 40):
            self.canvas.create_line(x, 0, x, HEIGHT, fill=grid)
        for y in range(0, HEIGHT, 40):
            self.canvas.create_line(0, y, WIDTH, y, fill=grid)
        for x, y, radius in MAPS[self.map_id]["objects"]:
            self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius, outline="#a9c49b", width=2)
        for ident, marker in self.targets.items():
            x, y, angle = self.positions.get(ident, (marker["x"], marker["y"], marker["heading"]))
            x = interpolate(x, marker["x"], .25)
            y = interpolate(y, marker["y"], .25)
            angle = interpolate_angle(angle, marker["heading"], .25)
            self.positions[ident] = (x, y, angle)
            color = COLORS[(ident - 1) % len(COLORS)]
            self.canvas.create_oval(x-10, y-10, x+10, y+10, fill=color, outline="")
            a = math.radians(angle)
            self.canvas.create_line(x, y, x + 17*math.cos(a), y + 17*math.sin(a), fill=color, width=3)
            self.canvas.create_text(x, y-19, text=marker["name"] + (" (you)" if ident == self.player_id else ""), fill="#eeeeee")
        self.root.after(33, self.render)

    def exit(self):
        self.leave()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    Scene(root)
    root.mainloop()
