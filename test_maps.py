import asyncio
import unittest
from map_state import MapState, fingerprint
from server import Lobby, VERSION, LIMIT, send, receive

class MapTests(unittest.TestCase):
    def test_selection_permissions(self):
        state = MapState()
        self.assertIsNotNone(state.select(2, 1, "garden"))
        self.assertIsNotNone(state.select(1, 1, "invalid"))
        self.assertIsNone(state.select(1, 1, "garden"))
        self.assertIsNotNone(state.select(1, 1, "mosaic"))

    def test_confirmation_barrier(self):
        state = MapState()
        state.select(1, 1, "garden")
        self.assertIsNotNone(state.acknowledge(1, 0, fingerprint("garden"), {1, 2}))
        self.assertIsNotNone(state.acknowledge(1, 1, "invalid", {1, 2}))
        self.assertIsNone(state.acknowledge(1, 1, fingerprint("garden"), {1, 2}))
        self.assertFalse(state.finish_if_ready({1, 2}))
        self.assertIsNone(state.acknowledge(2, 1, fingerprint("garden"), {1, 2}))
        self.assertTrue(state.finish_if_ready({1, 2}))
        self.assertEqual(state.current, "garden")

    def test_cancel_and_departure(self):
        state = MapState()
        state.select(1, 1, "garden")
        self.assertIsNotNone(state.cancel(2, 1))
        self.assertIsNone(state.cancel(1, 1))
        self.assertEqual(state.current, "grid")
        state.select(1, 1, "mosaic")
        state.acknowledge(1, state.generation, fingerprint("mosaic"), {1, 2})
        self.assertTrue(state.finish_if_ready({1}))

class MapNetworkTests(unittest.IsolatedAsyncioTestCase):
    async def test_two_client_transition(self):
        lobby = Lobby()
        server = await asyncio.start_server(lobby.handle, "127.0.0.1", 0, limit=LIMIT)
        port = server.sockets[0].getsockname()[1]
        writers = []
        async def read(r):
            return await asyncio.wait_for(receive(r), 2)
        async def join(name):
            r, w = await asyncio.open_connection("127.0.0.1", port)
            writers.append(w)
            await send(w, {"type": "hello", "name": name, "version": VERSION})
            await read(r)
            return r, w, await read(r)
        try:
            r1, w1, _ = await join("Host")
            r2, w2, _ = await join("Guest")
            await read(r1)
            await send(w1, {"type": "map_select", "map_id": "garden"})
            pending = await read(r1)
            self.assertEqual(pending, await read(r2))
            self.assertEqual(pending["map"]["current"], "grid")
            msg = {"type": "map_loaded", "generation": pending["map"]["generation"],
                   "fingerprint": fingerprint("garden")}
            await send(w1, msg)
            first = await read(r1)
            self.assertEqual(first, await read(r2))
            self.assertEqual(first["map"]["pending"], "garden")
            await send(w2, msg)
            done = await read(r1)
            self.assertEqual(done, await read(r2))
            self.assertEqual(done["map"]["current"], "garden")
            self.assertIsNone(done["map"]["pending"])
        finally:
            for writer in writers:
                writer.close()
                await writer.wait_closed()
            server.close()
            await server.wait_closed()
            await asyncio.sleep(.05)
