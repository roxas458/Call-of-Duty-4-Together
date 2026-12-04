import asyncio
import json
import logging
from pathlib import Path
import tempfile
import unittest
from dedicated_server import Config, Dedicated, load_config
from server import Lobby, VERSION, send, receive

class ConfigTests(unittest.TestCase):
    def test_load(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"config.json"
            path.write_text(json.dumps({"port":27042,"capacity":3}),encoding="utf-8")
            self.assertEqual(load_config(path),Config(27042,3))

    def test_invalid(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"config.json"
            for data in ({"port":0},{"capacity":5},{"capacity":True},{"bind":"0.0.0.0"},[]):
                path.write_text(json.dumps(data),encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_config(path)

    def test_capacity(self):
        self.assertEqual(Lobby(2).snapshot()["capacity"],2)
        with self.assertRaises(ValueError):
            Lobby(5)

class DedicatedTests(unittest.IsolatedAsyncioTestCase):
    async def test_lifecycle(self):
        logger=logging.getLogger("cod4t.test")
        service=Dedicated(Config(port=0,capacity=2),logger)
        await service.start()
        port=service.server.sockets[0].getsockname()[1]
        writers=[]
        try:
            for index in range(3):
                r,w=await asyncio.open_connection("127.0.0.1",port)
                writers.append(w)
                await send(w,{"type":"hello","name":f"P{index}","version":VERSION})
                reply=await asyncio.wait_for(receive(r),2)
                self.assertEqual(reply["type"],"welcome" if index<2 else "error")
            self.assertEqual(service.status()["participants"],2)
            service.command("stop")
            self.assertTrue(service.stopping.is_set())
        finally:
            await service.close()
            for w in writers:
                w.close()
                await w.wait_closed()
        self.assertEqual(service.status()["participants"],0)
        self.assertEqual(service.status()["connections"],0)
