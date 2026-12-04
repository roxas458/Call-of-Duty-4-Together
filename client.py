"""Console client for the standalone local lobby."""
import argparse
import json
import socket
import threading
from server import VERSION
from map_state import MAPS, fingerprint
from lobby_connection import validate_settings


def main(name, port):
    name, port = validate_settings(name, port)
    with socket.create_connection(('127.0.0.1', port), timeout=5) as conn:
        conn.settimeout(None)
        lock = threading.Lock()
        def send(message):
            with lock:
                conn.sendall((json.dumps(message, ensure_ascii=False) + '\n').encode())
        def listen():
            acknowledged = -1
            try:
                with conn.makefile('r', encoding='utf-8') as stream:
                    for line in stream:
                        data = json.loads(line)
                        if data['type'] == 'lobby':
                            info = data["map"]
                            pending = info["pending"]
                            if pending in MAPS and info["generation"] != acknowledged and fingerprint(pending) == info["fingerprint"]:
                                send({"type":"map_loaded","generation":info["generation"],"fingerprint":fingerprint(pending)})
                                acknowledged = info["generation"]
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
    except (OSError, ValueError) as exc:
        print(f'Connection error: {exc}')
