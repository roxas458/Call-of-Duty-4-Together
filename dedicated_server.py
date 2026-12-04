"""Dedicated loopback-only server for the abstract canvas prototype."""
import argparse
import asyncio
from dataclasses import dataclass
import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import threading
import time
from collections import deque
from session_persistence import SessionStore, capture, restore
from server import Lobby, LIMIT, VERSION

@dataclass(frozen=True)
class Config:
    port: int = 27041
    capacity: int = 4
    log_file: str = "logs/dedicated.log"

def load_config(path):
    if path.stat().st_size > 16384:
        raise ValueError("configuration too large")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) - {"port", "capacity", "log_file"}:
        raise ValueError("invalid configuration keys")
    cfg = Config(**data)
    if type(cfg.port) is not int or not 1 <= cfg.port <= 65535:
        raise ValueError("port must be 1–65535")
    if type(cfg.capacity) is not int or not 2 <= cfg.capacity <= 4:
        raise ValueError("capacity must be 2–4")
    if not isinstance(cfg.log_file, str) or not cfg.log_file.strip():
        raise ValueError("log_file must be a nonempty path")
    return cfg

def create_logger(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("cod4t.dedicated")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    for handler in (logging.StreamHandler(), RotatingFileHandler(path, maxBytes=262144, backupCount=2, encoding="utf-8")):
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger

class Dedicated:
    def __init__(self, config, logger, session_file=None):
        self.config, self.logger = config, logger
        self.lobby = Lobby(config.capacity)
        self.store = SessionStore(session_file) if session_file is not None else None
        self.history = deque(maxlen=32)
        if self.store:
            self.lobby.on_snapshot = self.on_snapshot
        self.connections = {}
        self.accepted = 0
        self.finished = 0
        self.started = time.monotonic()
        self.stopping = asyncio.Event()
        self.server = None

    async def start(self):
        if self.store:
            self.restore_saved()
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", self.config.port, limit=LIMIT)
        self.logger.info("COD4T %s | local dedicated | port=%s capacity=%s", VERSION, self.server.sockets[0].getsockname()[1], self.config.capacity)

    async def handle(self, reader, writer):
        if self.stopping.is_set() or len(self.connections) >= self.config.capacity + 4:
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass
            return
        self.connections[writer] = asyncio.current_task()
        self.accepted += 1
        self.history.append({'event':'opened','accepted':self.accepted})
        self.logger.info("Connection opened | total=%s", self.accepted)
        try:
            await self.lobby.handle(reader, writer)
        finally:
            self.connections.pop(writer, None)
            self.finished += 1
            self.history.append({'event':'closed','finished':self.finished})
            self.logger.info("Connection closed | total=%s", self.finished)

    def on_snapshot(self):
        if self.lobby.members:
            self.autosave()
        elif self.store and self.store.last is not None:
            # Preserve the last saved settings when the last participant leaves.
            restore(self.lobby,self.store.last)

    def autosave(self, force=False):
        if not self.store or not self.lobby.members:
            return False
        try:
            return self.store.save(capture(self.lobby),force=force)
        except (OSError,ValueError,RecursionError):
            self.logger.warning('Session settings save failed.')
            return False

    def restore_saved(self):
        if not self.store or self.lobby.members or self.connections:
            self.logger.warning('Restore requires an enabled store and empty server.')
            return False
        state,source=self.store.load()
        if state is None:
            self.logger.info('No valid session settings found; using defaults.')
            return False
        restore(self.lobby,state)
        self.logger.info('Session settings restored from %s.',source)
        return True

    def status(self):
        return {"version": VERSION, "uptime_seconds": int(time.monotonic()-self.started),
                "participants": len(self.lobby.members), "capacity": self.config.capacity,
                "connections": len(self.connections), "accepted": self.accepted, "finished": self.finished,
                "phase": self.lobby.session.phase, "map": self.lobby.maps.current,
                "pending_map": self.lobby.maps.pending, "stopping": self.stopping.is_set(),
                "persistence_enabled": self.store is not None, "history": list(self.history)}

    def command(self, value):
        cmd = value.strip().lower()
        if cmd == "status":
            self.logger.info("%s", json.dumps(self.status()))
        elif cmd == "save":
            if not self.autosave(force=True):
                self.logger.warning("Save requires enabled persistence and an active participant.")
        elif cmd == "load":
            self.restore_saved()
        elif cmd == "help":
            self.logger.info("Commands: status, save, load, help, stop")
        elif cmd == "stop":
            self.stopping.set()
        elif cmd:
            self.logger.warning("Unknown command. Type help.")

    async def close(self):
        self.stopping.set()
        if self.server:
            self.server.close()
        items = list(self.connections.items())
        for writer, _ in items:
            writer.close()
        if items:
            _, pending = await asyncio.wait([task for _,task in items], timeout=3)
            for task in pending:
                task.cancel()
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
        self.lobby.stop_map_timer()
        if self.server:
            try:
                await asyncio.wait_for(self.server.wait_closed(), 3)
            except asyncio.TimeoutError:
                self.logger.warning('Listener close timed out.')
        self.logger.info('Dedicated server stopped.')

async def run(config, logger, console=True, session_file=None):
    service = Dedicated(config, logger, session_file)
    await service.start()
    loop = asyncio.get_running_loop()
    if console:
        def read_console():
            while True:
                try:
                    line = input()
                except (EOFError, OSError):
                    return
                try:
                    loop.call_soon_threadsafe(service.command, line)
                except RuntimeError:
                    return
                if line.strip().lower() == "stop":
                    return
        threading.Thread(target=read_console, daemon=True).start()
    try:
        await service.stopping.wait()
    finally:
        await service.close()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("dedicated.example.json"))
    parser.add_argument("--no-console", action="store_true")
    parser.add_argument("--session-file", type=Path, help="Opt-in local settings snapshot (separate from game files)")
    args = parser.parse_args()
    try:
        cfg = load_config(args.config)
        logger = create_logger(Path(cfg.log_file))
        asyncio.run(run(cfg, logger, not args.no_console, args.session_file))
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"Server error: {exc}\n")

if __name__ == "__main__":
    main()
