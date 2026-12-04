"""COD4T local session manager, not an in-game launcher."""
import datetime
import pathlib
import queue
import subprocess
import sys
import threading
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from lobby_connection import LobbyConnection, validate_settings
from server import VERSION
from session_state import THEMES
from map_state import MAPS, fingerprint
from app_settings import Preferences, load, save, default_path, inspect_folder
from canvas_panel import CanvasPanel
from diagnostic_session import run_diagnostics, format_session, DiagnosticFailure


class Launcher:
    def __init__(self, root):
        self.root = root
        root.title(f"COD4 Together | {VERSION}")
        root.geometry("950x730")
        root.minsize(740, 610)
        self.events = queue.Queue(maxsize=256)
        self.connection = None
        self.retry_target = None
        self.retry_count = 0
        self.ever_connected = False
        self.latency = tk.StringVar(value='RTT: —')
        self.host = None
        self.generation = 0
        self.player_id = None
        self.ready = False
        self.pref_path = default_path()
        prefs = load(self.pref_path)
        self.name = tk.StringVar(value=prefs.name)
        self.port = tk.StringVar(value=str(prefs.port))
        self.game_dir = tk.StringVar(value=prefs.game_dir)
        self.palette = tk.StringVar(value=prefs.palette)
        self.status = tk.StringVar(value="Offline")
        self.count = tk.StringVar(value="Participants 0 / 4")
        self.session_title = tk.StringVar(value="Local session")
        self.theme = tk.StringVar(value="forest")
        self.phase_label = tk.StringVar(value="No session")
        self.session = {}
        self.session_revision = -1
        self.players = []
        self.map_state = {}
        self.map_choice = tk.StringVar(value='grid')
        self.map_status = tk.StringVar(value='Map: —')
        self.acked_generation = -1
        self.build()
        root.protocol("WM_DELETE_WINDOW", self.exit)
        root.after(100, self.poll)

    def build(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        bg, panel = THEMES[self.palette.get()]
        fg, accent = "#e7ebe3", "#a9c49b"
        self.root.configure(bg=bg)
        style.configure(".", background=bg, foreground=fg, font=("Segoe UI", 10))
        style.configure("TEntry", fieldbackground=panel, foreground=fg)
        style.configure("TButton", background=panel, padding=8)
        style.map("TButton", background=[("active", "#40544a"), ("disabled", bg)],
                  foreground=[("disabled", "#819087")])
        style.configure("Treeview", background=panel, fieldbackground=panel, foreground=fg, rowheight=32)
        style.configure("Treeview.Heading", background=panel, foreground=accent)
        outer = ttk.Frame(self.root, padding=22)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="CALL OF DUTY 4  /  TOGETHER", font=("Segoe UI", 20, "bold"), foreground=accent).pack(anchor="w")
        ttk.Label(outer, text=f"NETWORK PROTOTYPE  •  v{VERSION}  •  Local diagnostics").pack(anchor="w", pady=(3, 18))
        self.tabs = ttk.Notebook(outer)
        self.tabs.pack(fill="both", expand=True)
        home,lobby,scene,maps_page,prefs_page,diagnostics,logs = [ttk.Frame(self.tabs,padding=14) for _ in range(7)]
        for page,title in zip((home,lobby,scene,maps_page,prefs_page,diagnostics,logs),("Home","Lobby","Canvas","Maps","Settings","Diagnostics","Log")):
            self.tabs.add(page,text=title)
        ttk.Label(home,text="LOCAL COOPERATIVE PROTOTYPE",font=("Segoe UI",18,"bold")).pack(anchor="w",pady=12)
        ttk.Label(home,text="Up to four participants on one computer.\nLocal diagnostics and abstract shared canvas only.\nThe original game is not launched or modified.").pack(anchor="w",pady=8)
        ttk.Button(home,text="Open lobby",command=lambda:self.tabs.select(lobby)).pack(anchor="w",pady=5)
        ttk.Button(home,text="Installation diagnostics",command=lambda:self.tabs.select(diagnostics)).pack(anchor="w",pady=5)
        ttk.Label(home,textvariable=self.status).pack(anchor="w",pady=18)
        self.canvas_panel = CanvasPanel(scene,self.send)
        self.build_settings(prefs_page,diagnostics)
        outer = lobby
        settings = ttk.Frame(outer)
        settings.pack(fill="x")
        ttk.Label(settings, text="Nickname").grid(row=0, column=0, sticky="w")
        ttk.Label(settings, text="Local port").grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.name_input = ttk.Entry(settings, textvariable=self.name)
        self.name_input.grid(row=1, column=0, sticky="ew")
        self.port_input = ttk.Entry(settings, textvariable=self.port, width=9)
        self.port_input.grid(row=1, column=1, padx=(12, 0), sticky="w")
        settings.columnconfigure(0, weight=1)
        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=12)
        self.host_button = ttk.Button(controls, text="Create session", command=self.create)
        self.join_button = ttk.Button(controls, text="Join local session", command=self.join)
        self.leave_button = ttk.Button(controls, text="Disconnect", command=self.disconnect)
        for button in (self.host_button, self.join_button, self.leave_button):
            button.pack(side="left", padx=(0, 6))
        ttk.Label(outer, textvariable=self.status, foreground=accent).pack(anchor="w")
        ttk.Label(outer, textvariable=self.latency).pack(anchor="w")
        ttk.Separator(outer).pack(fill="x", pady=12)
        ttk.Label(outer, textvariable=self.count, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.table = ttk.Treeview(outer, columns=("id", "name", "ready"), show="headings", height=4)
        for column, title, width in (("id", "ID", 75), ("name", "Player", 260), ("ready", "Status", 150)):
            self.table.heading(column, text=title)
            self.table.column(column, width=width, stretch=(column == "name"))
        self.table.pack(fill="x", pady=8)
        actions = ttk.Frame(outer)
        actions.pack(fill="x")
        self.ready_button = ttk.Button(actions, text="Ready", command=self.toggle_ready)
        self.ping_button = ttk.Button(actions, text="Check connection", command=lambda: self.send({"type": "ping"}))
        self.ready_button.pack(side="left", padx=(0, 6))
        self.ping_button.pack(side="left")
        session_panel = ttk.Frame(outer)
        session_panel.pack(fill="x", pady=(12, 0))
        ttk.Label(session_panel, textvariable=self.phase_label).pack(anchor="w")
        config = ttk.Frame(session_panel)
        config.pack(fill="x", pady=4)
        self.title_input = ttk.Entry(config, textvariable=self.session_title)
        self.title_input.pack(side="left", fill="x", expand=True)
        self.theme_input = ttk.Combobox(config, values=tuple(THEMES), textvariable=self.theme, width=11, state="readonly")
        self.theme_input.pack(side="left", padx=5)
        self.apply_button = ttk.Button(config, text="Apply", command=self.configure_session)
        self.apply_button.pack(side="left")
        phase_controls = ttk.Frame(session_panel)
        phase_controls.pack(fill="x")
        self.phase_button = ttk.Button(phase_controls, text="Start demo session", command=self.toggle_phase)
        self.phase_button.pack(side="left", padx=(0, 6))
        self.sync_button = ttk.Button(phase_controls, text="Refresh state", command=lambda: self.send({"type": "session_sync"}))
        self.sync_button.pack(side="left")
        maps = ttk.Frame(maps_page)
        maps.pack(fill="x", pady=6)
        self.map_input = ttk.Combobox(maps, values=tuple(MAPS), textvariable=self.map_choice, width=12, state="readonly")
        self.map_input.pack(side="left")
        self.map_button = ttk.Button(maps, text="Change map", command=lambda: self.send({"type": "map_select", "map_id": self.map_choice.get()}))
        self.map_button.pack(side="left", padx=5)
        self.cancel_button = ttk.Button(maps, text="Cancel transition", command=lambda: self.send({"type": "map_cancel"}))
        self.cancel_button.pack(side="left")
        ttk.Label(maps_page, textvariable=self.map_status).pack(anchor="w")
        for key, entry in MAPS.items():
            ttk.Label(maps_page,text=f"{entry['title']}  •  {key}  •  {len(entry['objects'])} decorative shapes").pack(anchor="w",pady=8)
        ttk.Label(logs, text="SESSION LOG").pack(anchor="w", pady=(14, 4))
        self.log_box = tk.Text(logs, height=6, bg=panel, fg=fg, relief="flat", state="disabled", wrap="word")
        self.log_box.pack(fill="both", expand=True)
        self.refresh_controls(False, False)

    def build_settings(self,page,diagnostics):
        ttk.Label(page,text="Local preferences",font=("Segoe UI",14,"bold")).pack(anchor="w",pady=8)
        ttk.Label(page,text="Nickname and port are edited in Lobby.").pack(anchor="w")
        ttk.Label(page,text="Interface palette (applies after restart)").pack(anchor="w",pady=(15,4))
        ttk.Combobox(page,values=tuple(THEMES),textvariable=self.palette,state="readonly").pack(anchor="w")
        ttk.Button(page,text="Save preferences",command=self.save_preferences).pack(anchor="w",pady=15)
        ttk.Label(diagnostics,text="Installation folder • read only",font=("Segoe UI",14,"bold")).pack(anchor="w",pady=8)
        row=ttk.Frame(diagnostics)
        row.pack(fill="x")
        ttk.Entry(row,textvariable=self.game_dir).pack(side="left",fill="x",expand=True)
        ttk.Button(row,text="Browse",command=self.browse_folder).pack(side="left",padx=5)
        self.check_button=ttk.Button(diagnostics,text="Scan installation",command=self.check_folder)
        self.check_button.pack(anchor="w",pady=10)
        self.export_button=ttk.Button(diagnostics,text="Export JSON report",command=self.export_inventory,state="disabled")
        self.export_button.pack(anchor="w",pady=5)
        self.inventory_result=None
        self.scanned_folder=None
        self.inventory_queue=queue.Queue()
        self.diagnostic_result=tk.StringVar(value="No check performed.")
        report_frame=ttk.Frame(diagnostics)
        report_frame.pack(fill="both",expand=True,pady=8)
        self.report_text=tk.Text(report_frame,height=13,wrap="word",state="disabled")
        scrollbar=ttk.Scrollbar(report_frame,command=self.report_text.yview)
        self.report_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right",fill="y")
        self.report_text.pack(side="left",fill="both",expand=True)
        def refresh_report(*_):
            self.report_text.configure(state="normal")
            self.report_text.delete("1.0","end")
            self.report_text.insert("1.0",self.diagnostic_result.get())
            self.report_text.configure(state="disabled")
        self.diagnostic_result.trace_add("write",refresh_report)
        refresh_report()
        ttk.Label(diagnostics,text="Read-only inventory and profile matching. Runtime compatibility is unverified.").pack(anchor="w",pady=8)

    def browse_folder(self):
        folder=filedialog.askdirectory()
        if folder:
            self.game_dir.set(folder)

    def check_folder(self):
        folder=self.game_dir.get()
        self.scanned_folder=pathlib.Path(folder).resolve() if folder else None
        self.inventory_result=None
        self.check_button.configure(state="disabled")
        self.export_button.configure(state="disabled")
        self.diagnostic_result.set("Scanning selected directory…")
        def worker():
            try:
                report=run_diagnostics(folder)
                self.inventory_queue.put((report,None))
            except DiagnosticFailure as exc:
                self.inventory_queue.put((exc.report,None))
            except (OSError,ValueError) as exc:
                self.inventory_queue.put((None,str(exc)))
        threading.Thread(target=worker,daemon=True).start()
        self.root.after(100,self.poll_inventory)

    def poll_inventory(self):
        try:
            result,error=self.inventory_queue.get_nowait()
        except queue.Empty:
            self.root.after(100,self.poll_inventory)
            return
        self.inventory_result=result
        self.check_button.configure(state="normal")
        self.export_button.configure(state="normal" if result else "disabled")
        self.diagnostic_result.set(error if error else format_session(result))

    def export_inventory(self):
        if self.inventory_result is None:
            return
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON report","*.json")],initialfile="cod4t-installation.json")
        if not path:
            return
        # Avoid writing into the selected game folder or replacing a game file.
        try:
            destination=pathlib.Path(path).resolve()
            if destination.suffix.lower()!=".json" or destination.exists():
                raise ValueError("Choose a new JSON filename.")
            game=pathlib.Path(self.game_dir.get()).resolve()
            if destination.is_relative_to(game) or (self.scanned_folder is not None and destination.is_relative_to(self.scanned_folder)):
                raise ValueError("Save the report outside the game directory.")
            with destination.open("x",encoding="utf-8") as output:
                json.dump(self.inventory_result,output,indent=2)
            messagebox.showinfo("Diagnostics","Report exported locally.")
        except (OSError,ValueError) as exc:
            messagebox.showerror("Diagnostics",str(exc))

    def save_preferences(self):
        try:
            save(self.pref_path,Preferences(self.name.get(),self.port.get(),self.game_dir.get(),self.palette.get()))
            messagebox.showinfo("Settings","Saved. Restart to apply interface palette.")
        except (OSError,ValueError) as exc:
            messagebox.showerror("Settings",str(exc))

    def log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{datetime.datetime.now():%H:%M:%S}] {message}\n")
        if int(self.log_box.index("end-1c").split(".")[0]) > 200:
            self.log_box.delete("1.0", "2.0")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def refresh_controls(self, busy, connected):
        for widget in (self.host_button, self.join_button, self.name_input, self.port_input):
            widget.configure(state="disabled" if busy else "normal")
        self.leave_button.configure(state="normal" if busy else "disabled")
        for widget in (self.ready_button, self.ping_button):
            widget.configure(state="normal" if connected else "disabled")

        self.refresh_session_controls(connected)

    def refresh_session_controls(self, connected):
        host = connected and self.player_id is not None and self.session.get("host_id") == self.player_id
        waiting = self.session.get("phase") == "waiting"
        active = self.session.get("phase") == "active"
        can_start = len(self.players) >= 2 and all(p["ready"] for p in self.players)
        self.title_input.configure(state="normal" if host and waiting else "disabled")
        self.theme_input.configure(state="readonly" if host and waiting else "disabled")
        self.apply_button.configure(state="normal" if host and waiting else "disabled")
        self.phase_button.configure(text="Return to waiting" if active else "Start demo session",
                                    state="normal" if host and (active or waiting and can_start) else "disabled")
        self.sync_button.configure(state="normal" if connected else "disabled")
        pending = self.map_state.get("pending")
        self.map_input.configure(state="readonly" if host and not pending else "disabled")
        self.map_button.configure(state="normal" if host and not pending else "disabled")
        self.cancel_button.configure(state="normal" if host and pending else "disabled")
        if pending:
            self.phase_button.configure(state="disabled")

    def configure_session(self):
        self.send({"type": "session_config", "title": self.session_title.get(), "theme": self.theme.get()})

    def toggle_phase(self):
        self.send({"type": "session_phase", "phase": "waiting" if self.session.get("phase") == "active" else "active"})

    def settings(self):
        try:
            return validate_settings(self.name.get(), self.port.get())
        except ValueError as exc:
            messagebox.showerror("Settings", str(exc))
            return None

    def create(self):
        settings = self.settings()
        if settings is None:
            return
        name, port = settings
        self.refresh_controls(True, False)
        self.status.set("Starting local session…")
        self.generation += 1
        gen = self.generation
        try:
            self.host = subprocess.Popen(
                [sys.executable, "-u", str(pathlib.Path(__file__).with_name("server.py")), "--port", str(port)],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as exc:
            self.log(str(exc))
            self.disconnect()
            return
        import threading
        process = self.host
        events = self.events = queue.Queue(maxsize=256)

        def watch():
            for line in process.stdout:
                if " | local lobby | " in line:
                    item = {"type": "host_ready", "name": name, "port": port, "generation": gen}
                else:
                    item = {"type": "host_log", "message": line.strip(), "generation": gen}
                try:
                    events.put_nowait(item)
                except queue.Full:
                    break
            try:
                events.put_nowait({"type": "host_exit", "generation": gen})
            except queue.Full:
                pass
            process.stdout.close()
        threading.Thread(target=watch, daemon=True).start()
        self.root.after(5000, lambda: self.start_timeout(gen))

    def start_timeout(self, gen):
        if gen == self.generation and self.host is not None and self.connection is None:
            self.log("Server startup timed out.")
            self.disconnect()

    def join(self):
        settings = self.settings()
        if settings is None:
            return
        self.generation += 1
        self.events = queue.Queue(maxsize=256)
        self.retry_target = settings
        self.retry_count = 0
        self.ever_connected = False
        self.connect(*settings)

    def connect(self, name, port):
        self.status.set("Connecting to 127.0.0.1:" + str(port))
        self.refresh_controls(True, False)
        self.connection = LobbyConnection(self.events)
        self.connection.start(name, port)
        # The transport owns its handshake deadline, including retries.

    def send(self, message):
        if self.connection is not None and not self.connection.send(message):
            self.log("Connection unavailable.")

    def toggle_ready(self):
        self.send({"type": "ready", "value": not self.ready})

    def disconnect(self):
        self.retry_target = None
        self.retry_count = 0
        self.ever_connected = False
        self.generation += 1
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        if self.host is not None:
            process = self.host
            self.host = None
            if process.poll() is None:
                process.terminate()
            import threading
            def reap():
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            threading.Thread(target=reap, daemon=True).start()
        self.events = queue.Queue(maxsize=256)
        self.reset_view()
        self.status.set('Offline')
        self.refresh_controls(False, False)
        self.log('Session closed.')

    def reset_view(self):
        self.latency.set('RTT: —')
        self.player_id = None
        self.canvas_panel.reset()
        self.ready = False
        self.session = {}
        self.session_revision = -1
        self.players = []
        self.map_state = {}
        self.acked_generation = -1
        self.map_choice.set("grid")
        self.map_status.set("Map: —")
        self.session_title.set("Local session")
        self.theme.set("forest")
        self.phase_label.set("No session")
        self.table.delete(*self.table.get_children())
        self.count.set("Participants 0 / 4")
        self.ready_button.configure(text="Ready")

    def connection_lost(self):
        if self.host is not None or not self.ever_connected or self.retry_target is None or self.retry_count >= 3:
            self.disconnect()
            return
        self.retry_count += 1
        if self.connection is not None:
            self.connection.close()
            self.connection = None
        self.generation += 1
        gen = self.generation
        self.events = queue.Queue(maxsize=256)
        self.reset_view()
        self.refresh_controls(True, False)
        self.status.set(f"Reconnecting ({self.retry_count}/3)…")
        self.log("Connection lost; rejoining local lobby.")
        def retry():
            if gen == self.generation and self.retry_target is not None:
                self.connect(*self.retry_target)
        self.root.after(1000 * self.retry_count, retry)

    def poll(self):
        for _ in range(50):
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            kind = event.get("type")
            if event.get("generation", self.generation) != self.generation:
                continue
            if kind == "host_ready":
                self.log("Local server started.")
                self.connect(event["name"], event["port"])
            elif kind == "welcome":
                self.ever_connected = True
                # Reset retry budget only after a stable connection.
                gen = self.generation
                def stable():
                    if gen == self.generation and self.player_id is not None:
                        self.retry_count = 0
                self.root.after(10000,stable)
                self.player_id = event["id"]
                self.canvas_panel.ident = self.player_id
                self.send({"type":"observe"})
                self.status.set("Connected • Synchronizing")
                self.refresh_controls(True, False)
                self.log(f"Connected as player #{self.player_id}.")
            elif kind == "lobby":
                state = event["session"]
                if state["revision"] < self.session_revision:
                    continue
                changed = (state.get("title"), state.get("theme")) != (self.session.get("title"), self.session.get("theme"))
                self.session = state
                self.session_revision = state["revision"]
                if changed:
                    self.session_title.set(state["title"])
                    self.theme.set(state["theme"])
                role = "Host" if state["host_id"] == self.player_id else "Guest"
                self.phase_label.set(f'{state["phase"].upper()} | {role} | revision {self.session_revision}')
                self.table.delete(*self.table.get_children())
                players = self.players = event["players"]
                for player in players:
                    own = player["id"] == self.player_id
                    self.table.insert("", "end", values=(player["id"], player["name"] + (" [Host]" if player["id"] == state["host_id"] else "") + (" (you)" if own else ""), "Ready" if player["ready"] else "Waiting"))
                    if own:
                        self.ready = player["ready"]
                self.count.set(f"Participants {len(players)} / {event['capacity']}")
                self.ready_button.configure(text="Not ready" if self.ready else "Ready")
                self.map_state = event["map"]
                self.canvas_panel.lobby(event)
                pending = self.map_state["pending"]
                generation = self.map_state["generation"]
                if pending:
                    self.map_status.set(f'Loading {pending}: {len(self.map_state["loaded"])}/{len(players)} confirmed')
                    if generation != self.acked_generation and pending in MAPS and fingerprint(pending) == self.map_state["fingerprint"]:
                        self.acked_generation = generation
                        self.send({"type": "map_loaded", "generation": generation, "fingerprint": fingerprint(pending)})
                else:
                    self.map_status.set("Map: " + self.map_state["current"])
                self.status.set("Connected • Local session")
                self.refresh_controls(True, True)
                self.log(f"Lobby updated: {len(players)} participant(s).")
            elif kind == "scene":
                self.canvas_panel.snapshot(event)
            elif kind in ("error", "transport_error", "host_log"):
                self.log(event.get("message", "Unknown error"))
            elif kind == "pong":
                self.log("Server responded.")
            elif kind == "latency":
                self.latency.set(f"RTT: {event['ms']:.1f} ms")
            elif kind in ("disconnected", "host_exit"):
                if kind == "host_exit":
                    self.disconnect()
                else:
                    self.connection_lost()
                break
        self.root.after(100, self.poll)

    def exit(self):
        self.disconnect()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Launcher(root)
    root.mainloop()
