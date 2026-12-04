# COD4T 0.3.0 — Native Engine Integration (foundation)

Experimental local session prototype. No game integration or playable campaign yet.

## Windows / Python 3.10+

Run `py -3 launcher.py` in the project directory (Tkinter is included in typical Windows Python installations). Choose a nickname and port, then click Create session. Open a second launcher on the same PC and click Join local session using the same port. Use Ready / Not ready and Check connection. Disconnect closes the connection; the launcher that created the session also stops its own server. No external dependencies.

Console mode remains available:
- `py -3 server.py`
- `py -3 client.py Host`
- `py -3 client.py Guest`

Commands: ready, unready, ping, quit. Maximum four participants; protocol 0.3.0 requires matching clients. Loopback only (127.0.0.1); no LAN or internet support. Do not expose the port publicly.

## Native diagnostic foundation

A standalone C++17 probe inspects installation metadata without launching or modifying the game. It reports file presence, size, basic executable header and Windows version resource. A positive result is not proof of compatibility. See [native documentation](docs/NATIVE.md) for optional developer build and checks. No executable is bundled.

## Verification

Run `py -3 -m unittest -v` (five existing network tests and three settings tests). Graphical smoke test requires a desktop and must be performed separately. No executable build or release included.

## Scope

Standalone graphical session manager, not an in-game interface. No original game assets, process injection, campaign synchronization or game launching. Compatibility with the IW3 engine is unverified. No runtime integration has been implemented.
