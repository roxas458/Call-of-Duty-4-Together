import asyncio
import unittest
from types import SimpleNamespace
from session_state import SessionState
from server import Lobby, VERSION, LIMIT, send, receive

class SessionUnitTests(unittest.TestCase):
    def setUp(self):
        self.state = SessionState()
        self.members = {1: SimpleNamespace(ready=True), 2: SimpleNamespace(ready=False)}
        self.state.membership_changed(self.members)

    def test_permissions_and_validation(self):
        self.assertIsNotNone(self.state.configure(2, {"title": "Shared", "theme": "ocean"}))
        self.assertIsNotNone(self.state.configure(1, {"title": "Shared", "theme": []}))
        self.assertIsNone(self.state.configure(1, {"title": "Shared", "theme": "ocean"}))
        self.assertEqual(self.state.snapshot()["theme"], "ocean")

    def test_phase_transitions(self):
        self.assertIsNotNone(self.state.transition(1, "active", self.members))
        self.members[2].ready = True
        self.assertIsNotNone(self.state.transition(2, "active", self.members))
        self.assertIsNone(self.state.transition(1, "active", self.members))
        self.assertIsNotNone(self.state.configure(1, {"title": "New", "theme": "forest"}))
        self.assertIsNone(self.state.transition(1, "waiting", self.members))
        self.assertFalse(any(member.ready for member in self.members.values()))

    def test_host_transfer_and_reset(self):
        self.state.configure(1, {"title": "Shared", "theme": "ocean"})
        self.members.pop(1)
        self.state.membership_changed(self.members)
        self.assertEqual(self.state.host_id, 2)
        self.assertEqual(self.state.title, "Shared")
        self.state.membership_changed({})
        self.assertIsNone(self.state.host_id)
        self.assertEqual(self.state.theme, "forest")

class SessionIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_shared_state_and_rejoin(self):
        lobby = Lobby()
        server = await asyncio.start_server(lobby.handle, "127.0.0.1", 0, limit=LIMIT)
        port = server.sockets[0].getsockname()[1]
        writers = []
        async def read(reader):
            return await asyncio.wait_for(receive(reader), 2)
        async def join(name):
            r, w = await asyncio.open_connection("127.0.0.1", port)
            writers.append(w)
            await send(w, {"type": "hello", "name": name, "version": VERSION})
            welcome = await read(r)
            return r, w, welcome["id"], await read(r)
        try:
            r1, w1, id1, first = await join("One")
            self.assertEqual(first["session"]["host_id"], id1)
            r2, w2, id2, joined = await join("Two")
            self.assertEqual(joined, await read(r1))
            await send(w2, {"type": "session_config", "title": "Unauthorized", "theme": "forest"})
            self.assertEqual((await read(r2))["type"], "error")
            await send(w1, {"type": "session_config", "title": "Shared", "theme": "ocean"})
            updated = await read(r1)
            self.assertEqual(updated, await read(r2))
            self.assertGreater(updated["session"]["revision"], joined["session"]["revision"])
            await send(w1, {"type": "ready", "value": True})
            await read(r1); await read(r2)
            await send(w2, {"type": "ready", "value": True})
            await read(r1); await read(r2)
            await send(w1, {"type": "session_phase", "phase": "active"})
            active = await read(r1)
            self.assertEqual(active, await read(r2))
            self.assertEqual(active["session"]["phase"], "active")
            await send(w1, {"type": "leave"})
            transferred = await read(r2)
            self.assertEqual(transferred["session"]["host_id"], id2)
            r3, w3, id3, rejoined = await join("One")
            self.assertEqual(rejoined, await read(r2))
            self.assertNotEqual(id1, id3)
            self.assertEqual(rejoined["session"]["title"], "Shared")
            self.assertEqual(rejoined["session"]["theme"], "ocean")
            self.assertEqual(rejoined["session"]["phase"], "active")
            await send(w3, {"type": "session_sync"})
            self.assertEqual(await read(r3), rejoined)
        finally:
            for writer in writers:
                writer.close()
                await writer.wait_closed()
            server.close()
            await server.wait_closed()
            await asyncio.sleep(.05)
