"""Console client for the standalone local lobby."""
import argparse
import json
import socket
import threading
from server import VERSION


def main(name, port):
    with socket.create_connection(('127.0.0.1', port), timeout=5) as conn:
        conn.settimeout(None)
        def send(message):
            conn.sendall((json.dumps(message, ensure_ascii=False) + '\n').encode())
        def listen():
            try:
                with conn.makefile('r', encoding='utf-8') as stream:
                    for line in stream:
                        data = json.loads(line)
                        if data['type'] == 'lobby':
                            players = ', '.join(f"{p['name']} ({'ready' if p['ready'] else 'waiting'})" for p in data['players'])
                            print(f"\nLobby {len(data['players'])}/{data['capacity']}: {players}", flush=True)
                        else:
                            print('\n' + str(data), flush=True)
            except (OSError, ValueError):
                pass
        send({'type': 'hello', 'name': name, 'version': VERSION})
        threading.Thread(target=listen, daemon=True).start()
        print('Commands: ready, unready, ping, quit')
        try:
            while True:
                cmd = input('> ').strip().lower()
                if cmd in ('ready', 'unready'):
                    send({'type': 'ready', 'value': cmd == 'ready'})
                elif cmd == 'ping':
                    send({'type': 'ping'})
                elif cmd == 'quit':
                    send({'type': 'leave'})
                    break
        except (EOFError, KeyboardInterrupt, OSError):
            pass

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('--port', type=int, default=27041)
    args = parser.parse_args()
    try:
        main(args.name, args.port)
    except OSError as exc:
        print(f'Connection error: {exc}')
