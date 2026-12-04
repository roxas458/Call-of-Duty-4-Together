import asyncio
import unittest
from server import Lobby, VERSION, LIMIT, send, receive

class LobbyTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.lobby = Lobby()
        self.server = await asyncio.start_server(self.lobby.handle, '127.0.0.1', 0, limit=LIMIT)
        self.port = self.server.sockets[0].getsockname()[1]
        self.writers = []

    async def asyncTearDown(self):
        for writer in self.writers:
            writer.close()
            await writer.wait_closed()
        self.server.close()
        await self.server.wait_closed()
        await asyncio.sleep(.05)

    async def connect(self, name, version=VERSION):
        reader, writer = await asyncio.open_connection('127.0.0.1', self.port)
        self.writers.append(writer)
        await send(writer, {'type': 'hello', 'name': name, 'version': version})
        return reader, writer, await self.read(reader)

    async def read(self, reader):
        return await asyncio.wait_for(receive(reader), 2)

    async def test_join_ready_leave(self):
        r1, w1, h1 = await self.connect('Host')
        self.assertEqual(h1['type'], 'welcome')
        self.assertEqual(len((await self.read(r1))['players']), 1)
        r2, w2, h2 = await self.connect('Guest')
        self.assertNotEqual(h1['id'], h2['id'])
        self.assertEqual(len((await self.read(r1))['players']), 2)
        await self.read(r2)
        await send(w2, {'type': 'ready', 'value': True})
        self.assertTrue((await self.read(r1))['players'][1]['ready'])
        self.assertTrue((await self.read(r2))['players'][1]['ready'])
        await send(w2, {'type': 'leave'})
        self.assertEqual(len((await self.read(r1))['players']), 1)

    async def test_capacity(self):
        for i in range(4):
            r, w, msg = await self.connect(str(i))
            self.assertEqual(msg['type'], 'welcome')
        r, w, msg = await self.connect('extra')
        self.assertEqual(msg['message'], 'lobby full')

    async def test_wrong_version(self):
        r, w, msg = await self.connect('Guest', 'wrong')
        self.assertEqual(msg['message'], 'protocol mismatch')

    async def test_ping_and_invalid_command(self):
        r, w, msg = await self.connect('Guest')
        await self.read(r)
        await send(w, {'type': 'ping'})
        self.assertEqual((await self.read(r))['type'], 'pong')
        await send(w, {'type': 'ready', 'value': 'yes'})
        self.assertEqual((await self.read(r))['type'], 'error')

    async def test_invalid_name(self):
        r, w, msg = await self.connect('')
        self.assertEqual(msg['message'], 'invalid name')

if __name__ == '__main__':
    unittest.main()
