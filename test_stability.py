import asyncio
import unittest
from server import Lobby, VERSION, LIMIT, send, receive
from lobby_connection import validate_settings

class ValidationTests(unittest.TestCase):
    def test_strict_settings(self):
        for name, port in ((None,27041),("Player",True),("Player",2.5)):
            with self.assertRaises(ValueError):
                validate_settings(name,port)

class StabilityTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.lobby=Lobby(map_timeout=.1)
        self.server=await asyncio.start_server(self.lobby.handle,"127.0.0.1",0,limit=LIMIT)
        self.port=self.server.sockets[0].getsockname()[1]
        self.writers=[]

    async def asyncTearDown(self):
        self.lobby.stop_map_timer()
        for w in self.writers:
            w.close()
            try:
                await w.wait_closed()
            except OSError:
                pass
        self.server.close()
        await asyncio.wait_for(self.server.wait_closed(),3)

    async def connect(self):
        r,w=await asyncio.open_connection("127.0.0.1",self.port)
        self.writers.append(w)
        return r,w

    async def read(self,r):
        return await asyncio.wait_for(receive(r),2)

    async def test_invalid_frame(self):
        for frame in (b'{"type":NaN}\n', b'[]\n', b'\xff\n'):
            r,w=await self.connect()
            w.write(frame)
            await w.drain()
            self.assertEqual(await asyncio.wait_for(r.read(),2),b'')
        self.assertEqual(len(self.lobby.members),0)

    async def test_map_timeout(self):
        r,w=await self.connect()
        await send(w,{"type":"hello","version":VERSION,"name":"Host"})
        await self.read(r)
        await self.read(r)
        await send(w,{"type":"map_select","map_id":"garden"})
        pending=await self.read(r)
        self.assertEqual(pending["map"]["pending"],"garden")
        result=await self.read(r)
        self.assertIsNone(result["map"]["pending"])
        self.assertEqual(result["map"]["current"],"grid")
        self.assertGreater(result["map"]["generation"],pending["map"]["generation"])

    async def test_unterminated_frame(self):
        reader=asyncio.StreamReader(limit=LIMIT)
        reader.feed_data(b'{"type":"hello"}')
        reader.feed_eof()
        with self.assertRaises(ValueError):
            await receive(reader)

class ClientFramingTests(unittest.TestCase):
    def test_incomplete_response_at_eof_is_reported(self):
        import json
        import queue
        from unittest.mock import patch, MagicMock
        from lobby_connection import LobbyConnection

        events = queue.Queue()
        connection = LobbyConnection(events)
        welcome = (json.dumps({"type": "welcome", "id": 1,
                               "version": VERSION}) + "\n").encode()
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.recv.side_effect = [welcome, b'{"type":"lobby"', b'']
        with patch("lobby_connection.socket.create_connection", return_value=sock):
            connection._run("Local", 27041)
        self.assertEqual(events.get_nowait()["type"], "welcome")
        error = events.get_nowait()
        self.assertEqual(error, {"type": "transport_error",
                                 "message": "Incomplete server response"})
        self.assertEqual(events.get_nowait(), {"type": "disconnected"})
        self.assertTrue(events.empty())

    def test_clean_eof_after_welcome(self):
        import json
        import queue
        from unittest.mock import patch, MagicMock
        from lobby_connection import LobbyConnection

        events = queue.Queue()
        connection = LobbyConnection(events)
        welcome = (json.dumps({"type": "welcome", "id": 1,
                               "version": VERSION}) + "\n").encode()
        sock = MagicMock()
        sock.__enter__.return_value = sock
        sock.recv.side_effect = [welcome, b'']
        with patch("lobby_connection.socket.create_connection", return_value=sock):
            connection._run("Local", 27041)
        self.assertEqual(events.get_nowait()["type"], "welcome")
        self.assertEqual(events.get_nowait(), {"type": "disconnected"})
        self.assertTrue(events.empty())
