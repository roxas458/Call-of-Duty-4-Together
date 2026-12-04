"""Standalone local session prototype. No game integration."""
import argparse
import asyncio
import json
from dataclasses import dataclass, field
import time
from scene_state import Marker
from session_state import SessionState
from map_state import MapState

VERSION = '1.9.0'
LIMIT = 4096

async def send(writer, data):
    writer.write((json.dumps(data, ensure_ascii=False) + '\n').encode())
    await asyncio.wait_for(writer.drain(), 2)

def reject_constant(value):
    raise ValueError('nonfinite JSON value')

async def receive(reader):
    raw = await reader.readline()
    if not raw:
        return None
    if len(raw) > LIMIT or not raw.endswith(b'\n'):
        raise ValueError('message too large')
    try:
        result = json.loads(raw.decode('utf-8'), parse_constant=reject_constant)
    except (RecursionError, UnicodeError) as exc:
        raise ValueError('invalid JSON frame') from exc
    if not isinstance(result, dict):
        raise ValueError('object required')
    return result

@dataclass
class Member:
    name: str
    writer: asyncio.StreamWriter
    ready: bool = False
    observing: bool = False
    marker: Marker = field(default_factory=Marker)
    last_move: float = -1.0

class Lobby:
    def __init__(self, capacity=4, map_timeout=15.0):
        if type(capacity) is not int or not 2 <= capacity <= 4:
            raise ValueError('capacity must be 2–4')
        if not 0 < map_timeout <= 120:
            raise ValueError('invalid map timeout')
        self.map_timeout = map_timeout
        self.map_timer = None
        self.capacity = capacity
        self.members = {}
        self.next_id = 1
        self.scene_revision = 0
        self.session = SessionState()
        self.maps = MapState()
        self.lock = asyncio.Lock()
        self.on_snapshot = None

    def snapshot(self):
        return {'type': 'lobby', 'players': [{'id': i, 'name': m.name, 'ready': m.ready} for i, m in self.members.items()], 'capacity': self.capacity, 'session': self.session.snapshot(), 'map': self.maps.snapshot()}

    async def broadcast(self):
        self.session.revision += 1
        snapshot = self.snapshot()
        if self.on_snapshot is not None and self.members:
            self.on_snapshot()
        for member in list(self.members.values()):
            try:
                await send(member.writer, snapshot)
            except (OSError, asyncio.TimeoutError):
                member.writer.close()

    async def broadcast_scene(self):
        self.scene_revision += 1
        snapshot = {'type': 'scene', 'revision': self.scene_revision, 'map_id': self.maps.current, 'map_generation': self.maps.generation,
                    'markers': [m.marker.snapshot(i, m.name) for i, m in self.members.items()
                                if m.observing]}
        for member in list(self.members.values()):
            if member.observing:
                try:
                    await send(member.writer, snapshot)
                except (OSError, asyncio.TimeoutError):
                    member.writer.close()

    def stop_map_timer(self):
        if self.map_timer is not None:
            self.map_timer.cancel()
            self.map_timer = None

    async def expire_map(self, generation):
        try:
            await asyncio.sleep(self.map_timeout)
            async with self.lock:
                if self.maps.pending and self.maps.generation == generation:
                    self.maps.cancel(self.session.host_id, self.session.host_id)
                    await self.broadcast()
                    await self.broadcast_scene()
        except asyncio.CancelledError:
            pass
        finally:
            if self.map_timer is asyncio.current_task():
                self.map_timer = None

    def finish_map(self):
        if self.maps.finish_if_ready(self.members):
            self.stop_map_timer()
            for member in self.members.values():
                member.marker = Marker(seq=member.marker.seq)
                member.last_move = -1.0
                member.ready = False
            self.session.phase = 'waiting'
            return True
        return False

    async def handle(self, reader, writer):
        ident = None
        try:
            hello = await asyncio.wait_for(receive(reader), 5)
            if not hello or hello.get('type') != 'hello' or hello.get('version') != VERSION:
                await send(writer, {'type': 'error', 'message': 'protocol mismatch'})
                return
            name = hello.get('name')
            if not isinstance(name, str) or not name.strip() or len(name) > 24 or not name.isprintable():
                await send(writer, {'type': 'error', 'message': 'invalid name'})
                return
            async with self.lock:
                if len(self.members) >= self.capacity:
                    await send(writer, {'type': 'error', 'message': 'lobby full'})
                    return
                ident = self.next_id
                self.next_id += 1
                self.members[ident] = Member(name.strip(), writer)
                self.session.membership_changed(self.members)
                await send(writer, {'type': 'welcome', 'id': ident, 'version': VERSION})
                await self.broadcast()
            while True:
                msg = await receive(reader)
                if msg is None or msg.get('type') == 'leave':
                    break
                async with self.lock:
                    if msg.get('type') == 'ready' and isinstance(msg.get('value'), bool):
                        self.members[ident].ready = msg['value']
                        await self.broadcast()
                    elif msg.get('type') == 'session_config':
                        error = self.session.configure(ident, msg)
                        if error:
                            await send(writer, {'type': 'error', 'message': error})
                        else:
                            await self.broadcast()
                    elif msg.get('type') == 'session_phase':
                        error = ('map transition pending' if self.maps.pending else
                                 self.session.transition(ident, msg.get('phase'), self.members))
                        if error:
                            await send(writer, {'type': 'error', 'message': error})
                        else:
                            await self.broadcast()
                    elif msg.get('type') == 'session_sync':
                        await send(writer, self.snapshot())
                    elif msg.get('type') == 'map_select':
                        error = self.maps.select(ident, self.session.host_id, msg.get('map_id'))
                        if error:
                            await send(writer, {'type': 'error', 'message': error})
                        else:
                            await self.broadcast()
                            await self.broadcast_scene()
                            self.stop_map_timer()
                            self.map_timer = asyncio.create_task(self.expire_map(self.maps.generation))
                    elif msg.get('type') == 'map_loaded':
                        error = self.maps.acknowledge(ident, msg.get('generation'), msg.get('fingerprint'), self.members)
                        if error:
                            await send(writer, {'type': 'error', 'message': error})
                        else:
                            changed = self.finish_map()
                            await self.broadcast()
                            if changed:
                                await self.broadcast_scene()
                    elif msg.get('type') == 'map_cancel':
                        error = self.maps.cancel(ident, self.session.host_id)
                        if error:
                            await send(writer, {'type': 'error', 'message': error})
                        else:
                            await self.broadcast()
                            self.stop_map_timer()
                            await self.broadcast_scene()
                    elif msg.get('type') == 'observe':
                        self.members[ident].observing = True
                        await self.broadcast_scene()
                    elif msg.get('type') == 'marker_move':
                        member = self.members[ident]
                        now = time.monotonic()
                        if (member.observing and self.maps.pending is None and
                                type(msg.get('map_generation')) is int and msg['map_generation'] == self.maps.generation and
                                now - member.last_move >= 0.05 and member.marker.apply(msg)):
                            member.last_move = now
                            await self.broadcast_scene()
                        else:
                            await send(writer, {'type': 'error', 'message': 'marker update rejected'})
                    elif msg.get('type') == 'ping':
                        nonce = msg.get('nonce')
                        pong = {'type': 'pong'}
                        if type(nonce) is int and 0 <= nonce <= 2**31-1:
                            pong['nonce'] = nonce
                        await send(writer, pong)
                    else:
                        await send(writer, {'type': 'error', 'message': 'unknown command'})
        except (ValueError, OSError, asyncio.TimeoutError):
            pass
        finally:
            if ident is not None:
                async with self.lock:
                    removed = self.members.pop(ident, None)
                    self.session.membership_changed(self.members)
                    if not self.members:
                        self.maps.reset()
                        self.stop_map_timer()
                    changed = self.finish_map()
                    await self.broadcast()
                    if changed or (removed and removed.observing):
                        await self.broadcast_scene()
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), 2)
            except (OSError, asyncio.TimeoutError):
                pass

async def main(port):
    lobby = Lobby()
    server = await asyncio.start_server(lobby.handle, '127.0.0.1', port, limit=LIMIT)
    print(f'COD4T {VERSION} | local lobby | {server.sockets[0].getsockname()}', flush=True)
    async with server:
        await server.serve_forever()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=27041)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('port must be 1-65535')
    try:
        asyncio.run(main(args.port))
    except KeyboardInterrupt:
        pass
