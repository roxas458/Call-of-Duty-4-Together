import asyncio
import unittest
from scene_state import Marker, MAX_STEP, WIDTH, interpolate, interpolate_angle
from server import Lobby, VERSION, LIMIT, send, receive

class MarkerTests(unittest.TestCase):
    def test_move(self):
        marker = Marker()
        self.assertTrue(marker.apply({"seq": 1, "dx": 1, "dy": 0}))
        self.assertEqual(marker.x, WIDTH / 2 + MAX_STEP)

    def test_reject_stale_and_invalid(self):
        marker = Marker()
        self.assertTrue(marker.apply({"seq": 2, "dx": 0, "dy": 1}))
        for update in ({"seq": 2, "dx": 1, "dy": 0}, {"seq": 3, "dx": float("nan"), "dy": 0}, {"seq": 3, "dx": True, "dy": 0}, {"seq": 3, "dx": 2, "dy": 0}):
            self.assertFalse(marker.apply(update))
        self.assertEqual(marker.seq, 2)

    def test_bound_and_diagonal(self):
        marker = Marker(x=WIDTH-13)
        marker.apply({"seq": 1, "dx": 1, "dy": 1})
        self.assertEqual(marker.x, WIDTH-12)
        self.assertLessEqual(marker.y-180, MAX_STEP)

    def test_interpolation(self):
        self.assertEqual(interpolate(0, 10, .5), 5)
        self.assertEqual(interpolate_angle(350, 10, .5), 0)

class SceneIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_two_observers(self):
        lobby = Lobby()
        server = await asyncio.start_server(lobby.handle, "127.0.0.1", 0, limit=LIMIT)
        port = server.sockets[0].getsockname()[1]
        writers = []
        async def read(r):
            return await asyncio.wait_for(receive(r), 2)
        async def connect(name):
            r, w = await asyncio.open_connection("127.0.0.1", port)
            writers.append(w)
            await send(w, {"type": "hello", "name": name, "version": VERSION})
            welcome = await read(r)
            await read(r)
            return r, w, welcome["id"]
        try:
            r1, w1, id1 = await connect("One")
            r2, w2, id2 = await connect("Two")
            await read(r1)
            await send(w1, {"type": "observe"})
            self.assertEqual(len((await read(r1))["markers"]), 1)
            await send(w2, {"type": "observe"})
            first = await read(r1)
            self.assertEqual(len(first["markers"]), 2)
            self.assertEqual(first, await read(r2))
            await send(w2, {"type": "marker_move", "map_generation": 0, "seq": 1, "dx": 1, "dy": 0})
            moved = await read(r1)
            self.assertEqual(moved, await read(r2))
            self.assertGreater(moved["revision"], first["revision"])
            self.assertEqual(next(m for m in moved["markers"] if m["id"] == id2)["x"], WIDTH/2+MAX_STEP)
            await send(w2, {"type": "leave"})
            self.assertEqual((await read(r1))["type"], "lobby")
            remaining = await read(r1)
            self.assertEqual([m["id"] for m in remaining["markers"]], [id1])
        finally:
            for writer in writers:
                writer.close()
                await writer.wait_closed()
            server.close()
            await server.wait_closed()
            await asyncio.sleep(.05)
