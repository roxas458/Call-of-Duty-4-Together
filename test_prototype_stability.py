import asyncio
import logging
import tempfile
import unittest
from pathlib import Path
from dedicated_server import Config, Dedicated
from session_persistence import SavedSession,SessionStore
from server import VERSION,send,receive

class RecoveryTests(unittest.TestCase):
    def test_backup_repairs_primary(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"session.json"
            store=SessionStore(path)
            old=SavedSession("Previous")
            store.save(old)
            store.save(SavedSession("Latest"))
            path.write_bytes(b"damaged")
            self.assertEqual(store.load(),(old,"backup"))
            self.assertTrue(store.save(old))
            self.assertEqual(SessionStore(path).load(),(old,"primary"))

    def test_missing_primary_repaired(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"session.json"
            store=SessionStore(path)
            state=SavedSession("Shared")
            store.save(state)
            path.unlink()
            self.assertTrue(store.save(state))
            self.assertEqual(SessionStore(path).load(),(state,"primary"))

class EmptyLobbyTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_settings_survive_empty_lobby(self):
        with tempfile.TemporaryDirectory() as root:
            service=Dedicated(Config(port=0),logging.getLogger("cod4t.stability"),Path(root)/"session.json")
            await service.start()
            writers=[]
            async def join():
                reader,writer=await asyncio.open_connection("127.0.0.1",service.server.sockets[0].getsockname()[1])
                writers.append(writer)
                await send(writer,{"type":"hello","version":VERSION,"name":"Tester"})
                await asyncio.wait_for(receive(reader),2)
                return reader,writer,await asyncio.wait_for(receive(reader),2)
            try:
                reader,writer,_=await join()
                await send(writer,{"type":"session_config","title":"Keep this","theme":"ocean"})
                await asyncio.wait_for(receive(reader),2)
                await send(writer,{"type":"leave"})
                await asyncio.wait_for(reader.read(),2)
                _,_,snapshot=await join()
                self.assertEqual(snapshot["session"]["title"],"Keep this")
                self.assertEqual(snapshot["session"]["theme"],"ocean")
            finally:
                await service.close()
                for writer in writers:
                    writer.close()
                    await writer.wait_closed()
