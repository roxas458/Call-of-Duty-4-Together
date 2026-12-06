"""Regression tests for the standalone localhost shared canvas."""
import asyncio
import unittest

from map_state import fingerprint
from scene_state import WIDTH, HEIGHT
from server import Lobby, VERSION, LIMIT, send, receive


class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.lobby = Lobby()
        self.server = await asyncio.start_server(
            self.lobby.handle, "127.0.0.1", 0, limit=LIMIT)
        self.port = self.server.sockets[0].getsockname()[1]
        self.writers = []

    async def asyncTearDown(self):
        for writer in self.writers:
            writer.close()
        for writer in self.writers:
            try:
                await asyncio.wait_for(writer.wait_closed(), 2)
            except (OSError, asyncio.TimeoutError):
                pass
        self.server.close()
        await self.server.wait_closed()
        for _ in range(100):
            if not self.lobby.members:
                break
            await asyncio.sleep(.01)
        self.lobby.stop_map_timer()

    async def read(self, reader, kind):
        event = await asyncio.wait_for(receive(reader), 3)
        self.assertIsNotNone(event)
        self.assertEqual(event["type"], kind)
        return event

    async def join(self, name):
        reader, writer = await asyncio.open_connection("127.0.0.1", self.port)
        self.writers.append(writer)
        await send(writer, {"type": "hello", "version": VERSION, "name": name})
        welcome = await self.read(reader, "welcome")
        snapshot = await self.read(reader, "lobby")
        return reader, writer, welcome["id"], snapshot

    async def test_abrupt_disconnect_and_fresh_observer(self):
        a, wa, aid, _ = await self.join("First")
        b, wb, bid, joined = await self.join("Second")
        self.assertEqual(await self.read(a, "lobby"), joined)
        await send(wa, {"type": "observe"})
        await self.read(a, "scene")
        await send(wb, {"type": "observe"})
        self.assertEqual(await self.read(a, "scene"), await self.read(b, "scene"))
        await send(wa, {"type": "marker_move", "map_generation": 0,
                        "seq": 1, "dx": 1, "dy": 0})
        moved = await self.read(a, "scene")
        self.assertEqual(moved, await self.read(b, "scene"))
        wa.transport.abort()
        remaining = await self.read(b, "lobby")
        self.assertEqual(remaining["session"]["host_id"], bid)
        scene = await self.read(b, "scene")
        self.assertEqual([m["id"] for m in scene["markers"]], [bid])
        c, wc, cid, rejoined = await self.join("First")
        self.assertNotEqual(cid, aid)
        self.assertEqual(rejoined, await self.read(b, "lobby"))
        await send(wc, {"type": "observe"})
        restored = await self.read(c, "scene")
        self.assertEqual(restored, await self.read(b, "scene"))
        self.assertGreater(restored["revision"], moved["revision"])
        self.assertEqual({m["id"] for m in restored["markers"]}, {bid, cid})
        marker = next(m for m in restored["markers"] if m["id"] == cid)
        self.assertEqual((marker["x"], marker["y"], marker["seq"]),
                         (WIDTH / 2, HEIGHT / 2, 0))

    async def test_rejoin_during_layout_transition(self):
        a, wa, aid, _ = await self.join("First")
        b, wb, bid, joined = await self.join("Second")
        self.assertEqual(await self.read(a, "lobby"), joined)
        await send(wa, {"type": "map_select", "map_id": "garden"})
        pending = await self.read(a, "lobby")
        self.assertEqual(pending, await self.read(b, "lobby"))
        generation = pending["map"]["generation"]
        digest = fingerprint("garden")
        ack = {"type": "map_loaded", "generation": generation, "fingerprint": digest}
        await send(wb, ack)
        partial = await self.read(a, "lobby")
        self.assertEqual(partial, await self.read(b, "lobby"))
        self.assertEqual(partial["map"]["loaded"], [bid])
        wb.transport.abort()
        remaining = await self.read(a, "lobby")
        self.assertEqual(remaining["map"]["pending"], "garden")
        self.assertEqual(remaining["map"]["loaded"], [])
        c, wc, cid, joined_again = await self.join("Second")
        self.assertNotEqual(cid, bid)
        self.assertEqual(joined_again, await self.read(a, "lobby"))
        await send(wa, ack)
        partial = await self.read(a, "lobby")
        self.assertEqual(partial, await self.read(c, "lobby"))
        self.assertEqual(partial["map"]["loaded"], [aid])
        self.assertEqual(partial["map"]["current"], "grid")
        await send(wc, ack)
        final = await self.read(c, "lobby")
        self.assertEqual(final, await self.read(a, "lobby"))
        self.assertEqual(final["map"]["current"], "garden")
        self.assertIsNone(final["map"]["pending"])
        self.assertEqual(final["map"]["loaded"], [])
        await send(wc, {"type": "session_sync"})
        self.assertEqual(await self.read(c, "lobby"), final)

    async def test_repeated_local_connection_cycles(self):
        host, hw, hid, initial = await self.join("Host")
        await send(hw, {"type": "observe"})
        scene = await self.read(host, "scene")
        scene_revision = scene["revision"]
        session_revision = initial["session"]["revision"]
        seen_ids = {hid}
        for cycle in range(24):
            guest, gw, gid, joined = await self.join("Guest")
            self.assertNotIn(gid, seen_ids)
            seen_ids.add(gid)
            self.assertEqual(joined, await self.read(host, "lobby"))
            self.assertGreater(joined["session"]["revision"], session_revision)
            self.assertEqual(joined["session"]["host_id"], hid)
            await send(gw, {"type": "observe"})
            scene = await self.read(guest, "scene")
            self.assertEqual(scene, await self.read(host, "scene"))
            self.assertGreater(scene["revision"], scene_revision)
            self.assertEqual({m["id"] for m in scene["markers"]}, {hid, gid})
            nonce = cycle + 1
            await send(gw, {"type": "ping", "nonce": nonce})
            self.assertEqual(await self.read(guest, "pong"),
                             {"type": "pong", "nonce": nonce})
            await send(gw, {"type": "session_sync"})
            self.assertEqual(await self.read(guest, "lobby"), joined)
            if cycle % 2:
                await send(gw, {"type": "leave"})
            else:
                gw.transport.abort()
            remaining = await self.read(host, "lobby")
            self.assertEqual([m["id"] for m in remaining["players"]], [hid])
            self.assertEqual(remaining["session"]["host_id"], hid)
            self.assertGreater(remaining["session"]["revision"],
                               joined["session"]["revision"])
            cleared = await self.read(host, "scene")
            self.assertEqual([m["id"] for m in cleared["markers"]], [hid])
            self.assertGreater(cleared["revision"], scene["revision"])
            self.assertEqual(set(self.lobby.members), {hid})
            scene_revision = cleared["revision"]
            session_revision = remaining["session"]["revision"]
        await send(hw, {"type": "leave"})
        self.assertEqual(await asyncio.wait_for(receive(host), 3), None)
        self.assertEqual(self.lobby.members, {})
        self.assertIsNone(self.lobby.session.host_id)
        self.assertIsNone(self.lobby.maps.pending)
