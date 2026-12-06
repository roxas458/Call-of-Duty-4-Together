"""Threaded, bounded local-only transport for the graphical lobby."""
import json
import queue
import socket
import threading
import time
from server import VERSION, LIMIT, reject_constant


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
                welcomed = False
                heartbeat = Heartbeat()
                handshake_deadline = time.monotonic() + 5
                while not self.stop_event.is_set():
                    now = time.monotonic()
                    if not welcomed and now >= handshake_deadline:
                        raise ValueError("Handshake timed out.")
                    if welcomed:
                        if heartbeat.expired(now):
                            raise ValueError("Heartbeat timed out.")
                        nonce = heartbeat.next_ping(now)
                        if nonce is not None and not self.send({"type":"ping","nonce":nonce}):
                            raise OSError("Heartbeat send failed.")
                    try:
                        chunk = sock.recv(LIMIT)
                    except socket.timeout:
                        continue
                    if not chunk:
                        if buffer and not self.stop_event.is_set():
                            raise ValueError("Incomplete server response")
                        break
                    buffer.extend(chunk)
                    while b"\n" in buffer:
                        raw, _, remainder = buffer.partition(b"\n")
                        buffer = bytearray(remainder)
                        if len(raw) >= LIMIT:
                            raise ValueError("Oversized server response")
                        msg = json.loads(raw.decode('utf-8'),parse_constant=reject_constant)
                        if not isinstance(msg, dict):
                            raise ValueError("Invalid server response")
                        if msg.get("type") == "welcome":
                            if welcomed or msg.get("version") != VERSION or type(msg.get("id")) is not int or msg["id"] <= 0:
                                raise ValueError("Invalid welcome response.")
                            welcomed = True
                        elif not welcomed and msg.get("type") != "error":
                            raise ValueError("Unexpected response before welcome.")
                        if msg.get("type") == "pong" and "nonce" in msg:
                            latency = heartbeat.pong(msg["nonce"],time.monotonic())
                            if latency is not None:
                                self._emit({"type":"latency","ms":latency})
                        else:
                            self._emit(msg)
                    if len(buffer) >= LIMIT:
                        raise ValueError("Oversized server response")
        except (OSError, ValueError, RecursionError) as exc:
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


class Heartbeat:
    """One outstanding probe; measured using the client's monotonic clock."""
    def __init__(self, interval=2.0, timeout=8.0):
        self.interval,self.timeout=interval,timeout
        self.last_sent=None
        self.pending=None
        self.sequence=0

    def next_ping(self, now):
        if self.pending is not None or (self.last_sent is not None and now-self.last_sent<self.interval):
            return None
        self.sequence=(self.sequence+1)%(2**31)
        self.last_sent=now
        self.pending=self.sequence
        return self.pending

    def expired(self, now):
        return self.pending is not None and now-self.last_sent>=self.timeout

    def pong(self, nonce, now):
        if type(nonce) is not int or self.pending is None or nonce!=self.pending:
            return None
        self.pending=None
        return max(0,round((now-self.last_sent)*1000,1))
