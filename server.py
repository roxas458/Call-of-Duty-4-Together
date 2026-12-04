"""Standalone local session prototype. No game integration."""
import argparse
import asyncio
import json
from dataclasses import dataclass

VERSION = '0.2.0'
LIMIT = 4096

async def send(writer, data):
    writer.write((json.dumps(data, ensure_ascii=False) + '\n').encode())
    await asyncio.wait_for(writer.drain(), 2)

async def receive(reader):
    raw = await reader.readline()
    if not raw:
        return None
    if len(raw) > LIMIT:
        raise ValueError('message too large')
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise ValueError('object required')
    return result

@dataclass
class Member:
    name: str
    writer: asyncio.StreamWriter
    ready: bool = False

class Lobby:
    def __init__(self):
        self.members = {}
        self.next_id = 1
        self.lock = asyncio.Lock()

    def snapshot(self):
        return {'type': 'lobby', 'players': [{'id': i, 'name': m.name, 'ready': m.ready} for i, m in self.members.items()], 'capacity': 4}

    async def broadcast(self):
        snapshot = self.snapshot()
        for member in list(self.members.values()):
            try:
                await send(member.writer, snapshot)
            except (OSError, asyncio.TimeoutError):
                member.writer.close()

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
                if len(self.members) >= 4:
                    await send(writer, {'type': 'error', 'message': 'lobby full'})
                    return
                ident = self.next_id
                self.next_id += 1
                self.members[ident] = Member(name.strip(), writer)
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
                    elif msg.get('type') == 'ping':
                        await send(writer, {'type': 'pong'})
                    else:
                        await send(writer, {'type': 'error', 'message': 'unknown command'})
        except (ValueError, OSError, asyncio.TimeoutError):
            pass
        finally:
            if ident is not None:
                async with self.lock:
                    self.members.pop(ident, None)
                    await self.broadcast()
            writer.close()
            try:
                await writer.wait_closed()
            except OSError:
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
