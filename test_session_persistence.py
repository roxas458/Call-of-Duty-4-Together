import asyncio
import logging
import tempfile
import unittest
from pathlib import Path
from session_persistence import SavedSession,SessionStore,encode,decode,capture,restore
from server import Lobby,VERSION,send,receive
from dedicated_server import Config,Dedicated

class StoreTests(unittest.TestCase):
    def test_roundtrip(self):
        state=SavedSession("Shared","ocean","garden")
        self.assertEqual(decode(encode(state)),state)

    def test_tamper(self):
        raw=encode(SavedSession("Shared")).replace(b"Shared",b"Edited")
        with self.assertRaises(ValueError):
            decode(raw)

    def test_invalid_layout(self):
        with self.assertRaises(ValueError):
            encode(SavedSession(map_id="unknown"))

    def test_backup(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"session.json"
            store=SessionStore(path)
            first=SavedSession("First")
            store.save(first)
            store.save(SavedSession("Second"))
            path.write_bytes(b"bad")
            self.assertEqual(SessionStore(path).load(),(first,"backup"))

    def test_unchanged(self):
        with tempfile.TemporaryDirectory() as root:
            store=SessionStore(Path(root)/"session.json")
            self.assertTrue(store.save(SavedSession()))
            self.assertFalse(store.save(SavedSession()))
            self.assertFalse(store.backup.exists())

    def test_restore(self):
        lobby=Lobby()
        state=SavedSession("Shared","ocean","mosaic")
        restore(lobby,state)
        self.assertEqual(capture(lobby),state)
        self.assertEqual(lobby.session.phase,"waiting")
        self.assertIsNone(lobby.session.host_id)

    def test_restore_occupied(self):
        lobby=Lobby()
        lobby.members[1]=object()
        with self.assertRaises(ValueError):
            restore(lobby,SavedSession())

class PersistenceIntegration(unittest.IsolatedAsyncioTestCase):
    async def test_dedicated_restart(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"settings.json"
            logger=logging.getLogger("cod4t.persistence.test")
            first=Dedicated(Config(port=0),logger,path)
            await first.start()
            writer=None
            try:
                port=first.server.sockets[0].getsockname()[1]
                reader,writer=await asyncio.open_connection("127.0.0.1",port)
                await send(writer,{"type":"hello","version":VERSION,"name":"Host"})
                await asyncio.wait_for(receive(reader),2)
                await asyncio.wait_for(receive(reader),2)
                await send(writer,{"type":"session_config","title":"Saved","theme":"ocean"})
                await asyncio.wait_for(receive(reader),2)
                self.assertEqual(SessionStore(path).load()[0].title,"Saved")
            finally:
                await first.close()
                if writer:
                    writer.close()
                    await writer.wait_closed()
            second=Dedicated(Config(port=0),logger,path)
            await second.start()
            try:
                self.assertEqual(second.lobby.session.title,"Saved")
                self.assertEqual(second.lobby.session.theme,"ocean")
                self.assertEqual(second.lobby.session.phase,"waiting")
                self.assertEqual(len(second.lobby.members),0)
            finally:
                await second.close()
