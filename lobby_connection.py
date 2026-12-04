"""Threaded, bounded local-only transport for the graphical lobby."""
import json
import queue
import socket
import threading
from server import VERSION, LIMIT


def validate_settings(name, port):
    if not isinstance(name, str):
        raise ValueError('Name must be text.')
    name = name.strip()
    if not name or len(name) > 24 or not name.isprintable():
        raise ValueError("Name must contain 1–24 printable characters.")
    if type(port) not in (int, str):
        raise ValueError('Port must be an integer.')
    try:
        port = int(port)
    except (ValueError, TypeError):
        raise ValueError("Port must be an integer.") from None
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    return name, port


class LobbyConnection:
    def __init__(self, events):
        self.events = events
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        self.conn = None
        self.thread = None

    def start(self, name, port):
        name, port = validate_settings(name, port)
        self.thread = threading.Thread(target=self._run, args=(name, port), daemon=True)
        self.thread.start()

    def _emit(self, data):
        try:
            self.events.put_nowait(data)
        except queue.Full:
            self.stop_event.set()

    def _run(self, name, port):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=3) as sock:
                sock.settimeout(0.5)
                with self.lock:
                    if self.stop_event.is_set():
                        return
                    self.conn = sock
                    sock.sendall((json.dumps({"type": "hello", "name": name, "version": VERSION}) + "\n").encode())
                buffer = bytearray()
                while not self.stop_event.is_set():
                    try:
                        chunk = sock.recv(LIMIT)
                    except socket.timeout:
                        continue
                    if not chunk:
                        break
                    buffer.extend(chunk)
                    while b"\n" in buffer:
                        raw, _, remainder = buffer.partition(b"\n")
                        buffer = bytearray(remainder)
                        if len(raw) >= LIMIT:
                            raise ValueError("Oversized server response")
                        msg = json.loads(raw)
                        if not isinstance(msg, dict):
                            raise ValueError("Invalid server response")
                        self._emit(msg)
                    if len(buffer) >= LIMIT:
                        raise ValueError("Oversized server response")
        except (OSError, ValueError) as exc:
            if not self.stop_event.is_set():
                self._emit({"type": "transport_error", "message": str(exc)})
        finally:
            with self.lock:
                self.conn = None
            try:
                self.events.put_nowait({"type": "disconnected"})
            except queue.Full:
                try:
                    self.events.get_nowait()
                except queue.Empty:
                    pass
                self.events.put_nowait({"type": "disconnected"})

    def send(self, message):
        with self.lock:
            if self.conn is None or self.stop_event.is_set():
                return False
            try:
                self.conn.sendall((json.dumps(message) + "\n").encode())
                return True
            except OSError:
                self.stop_event.set()
                return False

    def close(self):
        self.stop_event.set()
        with self.lock:
            if self.conn is not None:
                try:
                    self.conn.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
