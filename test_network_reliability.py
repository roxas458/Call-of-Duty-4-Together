import asyncio
import unittest
from lobby_connection import Heartbeat
from server import Lobby, VERSION, LIMIT, send, receive

class HeartbeatTests(unittest.TestCase):
    def test_roundtrip(self):
        heartbeat=Heartbeat()
        nonce=heartbeat.next_ping(10)
        self.assertIsNone(heartbeat.next_ping(11))
        self.assertIsNone(heartbeat.pong(nonce+1,11))
        self.assertEqual(heartbeat.pong(nonce,10.025),25.0)
        self.assertIsNone(heartbeat.next_ping(11))
        self.assertNotEqual(heartbeat.next_ping(12),nonce)

    def test_timeout(self):
        heartbeat=Heartbeat()
        heartbeat.next_ping(0)
        self.assertFalse(heartbeat.expired(7.9))
        self.assertTrue(heartbeat.expired(8))

    def test_boolean_nonce(self):
        heartbeat=Heartbeat()
        heartbeat.next_ping(0)
        self.assertIsNone(heartbeat.pong(True,1))

class ReliabilityTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejoin_snapshot_and_ping(self):
        lobby=Lobby()
        server=await asyncio.start_server(lobby.handle,"127.0.0.1",0,limit=LIMIT)
        port=server.sockets[0].getsockname()[1]
        writers=[]
        async def read(r):
            return await asyncio.wait_for(receive(r),2)
        async def join(name):
            r,w=await asyncio.open_connection("127.0.0.1",port)
            writers.append(w)
            await send(w,{"type":"hello","version":VERSION,"name":name})
            welcome=await read(r)
            snapshot=await read(r)
            return r,w,welcome,snapshot
        try:
            host,hw,_,_=await join("Host")
            guest,gw,first,_=await join("Guest")
            await read(host)
            await send(hw,{"type":"session_config","title":"Shared","theme":"ocean"})
            await read(host)
            await read(guest)
            await send(gw,{"type":"leave"})
            await read(host)
            guest2,gw2,second,state=await join("Guest")
            self.assertNotEqual(first["id"],second["id"])
            self.assertEqual(state["session"]["title"],"Shared")
            self.assertEqual(state["session"]["theme"],"ocean")
            await send(gw2,{"type":"ping","nonce":42})
            self.assertEqual(await read(guest2),{"type":"pong","nonce":42})
        finally:
            for w in writers:
                w.close()
                await w.wait_closed()
            server.close()
            await server.wait_closed()
            await asyncio.sleep(.05)
