# COD4T 2.6.1 — Local Transport Stability

Source distribution of the experimental local session prototype. Not a playable campaign mod. No game integration or original game files included. The optional Windows validation artifact includes a compiled diagnostic helper.

## Windows validation artifact

The Validation workflow now builds a Windows x64 ZIP after all six matrix checks pass. It contains the Python sources, launch scripts and compiled read-only diagnostic helper; Python is still required. Download the artifact from the successful Actions run, extract the inner ZIP, and follow [Windows validation instructions](docs/WINDOWS_VALIDATION.md). No GitHub Release is created.

## Windows / Python 3.10+

Extract the source archive into a separate directory. Double-click `Start-COD4T.cmd` to launch the GUI (requires Python with Tkinter), or use the commands below. `Start-Dedicated.cmd` starts the independent local server with the example configuration. Neither script launches or modifies the original game.

Run `py -3 launcher.py` in the project directory (Tkinter is included in typical Windows Python installations). Open the Lobby tab, choose a nickname and port, then click Create session. The Canvas tab uses the same connection and participant ID. Maps contains host controls and layout status. Settings saves local preferences to ~/.cod4t/preferences.json; palette changes apply on restart. Diagnostics scans selected files read-only in a background thread, reports header architecture, size and SHA-256, and exports path-free JSON outside the game directory. Log shows network events. Open a second launcher on the same PC and click Join local session using the same port. Use Ready / Not ready and Check connection. Disconnect closes the connection; the launcher that created the session also stops its own server. No external dependencies.

Console mode remains available:
- `py -3 server.py`
- `py -3 client.py Host`
- `py -3 client.py Guest`

Commands: ready, unready, ping, quit. Maximum four participants; protocol 2.6.1 requires matching clients. Loopback only (127.0.0.1); no LAN or internet support. Do not expose the port publicly.

## Local session stability

Three regression tests cover abrupt disconnect, logical host succession, fresh observer identity, geometric layout acknowledgement after rejoin, and 24 sequential connection/cleanup cycles (12 abrupt, 12 orderly). These validate the existing localhost prototype; they are not new engine functionality or long-duration load testing. See [recovery validation](docs/LOCAL_SESSION_RECOVERY.md).

## Connection reliability

The local client reports an incomplete server response if EOF arrives with an unfinished JSON frame. A clean EOF remains a normal disconnect. Two regression tests cover both cases.

The GUI transport sends a heartbeat every two seconds when connected and detects an unanswered probe after eight seconds. RTT is displayed in milliseconds; only matching probe replies count. The guest launcher rejoins a still-running local server after unexpected connection loss, with up to three retries. Host-owned server exit is terminal. No remote networking or session identity restoration.

## Dedicated local server

Run `py -3 dedicated_server.py --config dedicated.example.json` in a separate terminal. In the launcher use Join local session, not Create session, with the matching port. The dedicated process remains running independently of the launcher. Settings include port, capacity (2–4) and log filename; bind is fixed at 127.0.0.1. Use the local terminal commands status, help and stop. Logs rotate at 256 KiB with two backups. No remote administration, LAN or Internet access. Ctrl+C or stop closes the listener and connected sockets. The launcher-owned server remains available with its default capacity of four.

## Optional dedicated settings persistence

Run `py -3 dedicated_server.py --config dedicated.example.json --session-file saves/session.json` in the separate prototype directory. The dedicated server saves changed title, theme and committed abstract layout while members are connected, restores settings on startup or local `load` when empty, and keeps one previous valid backup. Recovered backups repair a missing or invalid primary on the next save; saved settings survive an empty dedicated lobby. `save` forces a snapshot while occupied. No participant identity, readiness, marker position, pending transition or active phase is saved. Local status includes the latest 32 anonymous connection events in memory. Server port/capacity remain in the separate existing config. See [persistence guide](docs/SESSION_PERSISTENCE.md).

## Shared session state

The first connected participant becomes the logical host. Only that participant can edit the shared title and abstract canvas theme while waiting, start the demo phase (at least two participants, all ready), or return to waiting (clears ready flags). The next oldest connected participant becomes host if the current one leaves and the server remains running. The launcher owning the server process still stops it on exit; role transfer does not migrate the server itself. New or returning participants receive the latest session snapshot, including the active phase if applicable, but get a new ID and a fresh ready flag. Guest launcher reconnects up to three times after unexpected loss of an established connection (1/2/3-second delays). It rejoins with a new ID and current shared snapshot, not saved personal state. No persistent identity or saved progress. Manual disconnect cancels retries. The retry budget resets only after ten seconds of an established connection. Without opt-in dedicated persistence, all session settings reset when the last participant leaves. The active phase is a shared label, not a game launch or a gate for the standalone canvas demo.

## Abstract map synchronization

The host can choose grid, garden or mosaic in the launcher. Every connected GUI client checks its local layout fingerprint and acknowledges the pending generation; the server commits only when all connected participants confirm. This confirms matching local layout metadata, not actual rendering success. A pending transition suspends marker updates and session phase changes; the host can cancel it. An unconfirmed transition is automatically cancelled after 15 seconds. A disconnect removes that participant from the barrier, and a new connection joins the barrier. A committed map resets marker coordinates and ready flags, preserving movement sequence counters, and returns to waiting. The console client also acknowledges matching map metadata automatically. Shapes are static decoration from the same deterministic layout registry, not physical or interactive objects. No original game maps are used.

## Shared canvas demo

Start `py -3 server.py`, then open two instances of `py -3 scene_client.py` on the same PC. Choose different names and the same port, join, click the canvas and use arrow keys to move colored markers. The server validates movement increments and sequence numbers, caps update frequency, and sends revisioned snapshots to subscribed clients. Clients smooth positions and angles; no game world or game process is used. Each demo participant consumes one of four lobby slots. The standalone demo remains available, but the integrated Canvas tab shares the launcher's existing participant slot.

## Installation inventory

Run `py -3 installation.py "C:\\Games\\Call of Duty 4" --json` or use the Diagnostics tab. The inventory includes expected file/directory names, sizes, basic PE header indicators and SHA-256 fingerprints (up to 256 MiB per file). It does not contain the installation path or upload data. A versioned registry now supports exact inventory matching, but ships empty. No game build is verified. A valid header or matching fingerprints do not prove runtime compatibility.

## Compatibility layer

The GUI uses a read-only DiagnosticAdapter and a strictly validated local compatibility_registry.json. The assessment distinguishes incomplete inventories, unexpected headers, unknown builds, inventory matches and unavailable registries. No assessment claims runtime compatibility. See [compatibility documentation](docs/COMPATIBILITY.md).

## Diagnostic adapter architecture

A single-use AdapterManager coordinates the Python inventory and optional native probe, records lifecycle events, and reports declared and available diagnostic capabilities. A missing or failed native helper leaves Python diagnostics available. The GUI and exported JSON include the diagnostic monitor. See [adapter documentation](docs/ADAPTERS.md). No runtime engine adapter exists.

## Installation validation

The Diagnostics tab now includes metadata completeness checks and Python/C++ consistency results. Use the existing Export JSON report button to save a path-free report outside the game directory. Alternatively use `py -3 installation_validation.py --folder "C:\\Games\\Call of Duty 4"` or inspect a previously exported JSON report with `--report <file>`. A metadata match is not proof of runtime support. See [installation validation guide](docs/INSTALLATION_VALIDATION.md).

## Diagnostic sessions

The GUI includes a scrollable report, bounded local diagnostic events and a summary of incomplete or inconsistent metadata. Export works for successful and failed diagnostic sessions. The journal stores component/status labels and elapsed time, not raw filesystem paths or exception text. CLI: `py -3 diagnostic_session.py <installation-directory>`. The full Python/C++ pipeline is exercised with synthetic fixtures in CTest when Python is available. See [diagnostic testing guide](docs/DIAGNOSTIC_TESTING.md). No runtime integration.

## IW3 script feasibility experiment

An original neutral GSC shared revision, sampled participant count and logical indicator display module is included in iw3_test/cod4t_probe.gsc for a private developer test map. See [SDK integration and acceptance criteria](docs/IW3_PROBE.md). The offline iw3_trace.py tool compares manually captured snapshot lines. This source is not compiled or executed by CI and does not implement campaign co-op or connect the Python prototype to the engine.

## Level compatibility evidence review

Generate a blank developer-map review with iw3_level_review.py --template and compare two recorded client traces after actual SDK testing. Source fingerprints, observation statuses and overlap consistency are checked offline. See [level review guide](docs/LEVEL_COMPATIBILITY.md). No campaign map support is verified.

## SDK feasibility source kit

The Validation workflow now packages a separate source-only SDK feasibility artifact with original GSC, review tools, a blank evidence record, documentation and checksums. No SDK or compiled game scripts are bundled. See [alpha preparation and acceptance gate](docs/ALPHA_PREPARATION.md). This is not a playable alpha.

## Native bridge

The optional project-built C++ probe now supports versioned JSON metadata exchange. The GUI checks it at build/native/Release or build/native, and falls back to Python diagnostics if unavailable. The helper is invoked directly with a five-second timeout per request. See [bridge documentation](docs/NATIVE_BRIDGE.md). No game process access.

## Native diagnostic foundation

A standalone C++17 probe inspects installation metadata without launching or modifying the game. It reports file presence, size, basic executable header and Windows version resource. A positive result is not proof of compatibility. See [native documentation](docs/NATIVE.md) for optional developer build and checks. The source checkout does not bundle an executable; the Windows validation ZIP includes the probe.

## Verification

Run `py -3 -m unittest discover -v` (122 Python tests defined). GitHub Actions validation checks Python 3.10/3.13 and the native CMake/CTest project on Windows and Ubuntu; the Windows validation job publishes a temporary Actions artifact after successful checks. See [validation checklist](docs/VALIDATION.md). Graphical smoke test requires a desktop and must be performed separately. No standalone launcher executable included. Version 1.0.0 CI run 47440880267 succeeded. Version 1.3.0 CI run 47441763613 succeeded. Version 1.4.0 CI run 47442129371 succeeded. Version 1.7.0 CI run 47442813514 succeeded. Versions 1.8.0 and 1.9.0 CI runs 47443421482 and 47443681290 succeeded. Version 2.0.0 CI run 47444213657 succeeded. Version 2.2.0 CI run 47488755271 succeeded. Version 2.3.0 CI run 47488938833 succeeded. The isolated recovery regression branch passed all eight jobs in run 47603252931, including 24 connection cycles. The final 2.6.0 package passed run 47603571786. The transport framing experiment passed all eight jobs in run 47603855355. Validate the final 2.6.1 package independently.

## Release notes

See [RELEASE_NOTES.md](RELEASE_NOTES.md) for the first source-only prototype release and its limitations.

## Scope

Standalone graphical session manager, not an in-game interface. No original game assets, process injection, campaign synchronization or game launching. Compatibility with the IW3 engine is unverified. No runtime integration has been implemented.
