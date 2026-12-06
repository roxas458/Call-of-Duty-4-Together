# Changelog

## 2.6.1 — Local Transport Stability

- Report truncated local server responses at EOF rather than silently discarding an unfinished frame.
- Preserve normal disconnect behavior for clean EOF.
- Two regression tests, 122 Python tests defined. Experimental branch passed all eight jobs in run 47603855355.
- Version-aligned diagnostic helper and packaging. Standalone localhost prototype only; no IW3 runtime integration.

## 2.6.0 — Local Network Stability

- Three tested regression scenarios for the standalone localhost canvas: disconnect and rejoin, layout transition recovery, and 24 repeated connection cycles.
- 120 Python tests defined; recovery branch passed eight CI jobs in run 47603252931.
- Version-aligned diagnostic helper and packaging configuration. No new runtime networking behavior, IW3 integration, or playable campaign mod.

## 2.5.0 — Cooperative Alpha Preparation

- Separate reproducible SDK feasibility source kit and integrity verification.
- Blank evidence template tied to the exact original GSC source.
- Independent CI artifact job and five packaging tests.
- Explicit pre-alpha acceptance gate; no verified runtime or campaign integration.

## 2.4.0 — Level Compatibility

- Offline developer-map evidence review with source fingerprint, six explicit observation fields and paired trace consistency checks.
- Nine regression tests and updated Windows package contents.
- Decision gate for further runtime work. No real level compatibility or campaign support established.

## 2.3.0 — Shared World Prototype (feasibility source)

- Level-owned logical indicator cycle and independent world revision in complete GSC display snapshots.
- Offline comparison of overlapping manually captured client display lines, with validation and explicit no-overlap status.
- Nine additional Python tests and updated Windows packaging.
- No physical entity replication, GSC compilation or actual campaign integration verified.

## 2.2.0 — Engine Session Integration (feasibility source)

- Extend the original GSC display to sample the existing multiplayer participant array and publish aggregate count changes with a shared revision.
- Guard missing framework state and document sampled membership semantics and actual engine acceptance criteria.
- Two additional source-contract tests; updated Windows packaging version.
- No GSC compilation, campaign integration or engine execution verified.

## 2.1.0 — IW3 Script Feasibility

- Original GSC module for a shared revision display in a private multiplayer developer test map.
- Documented SDK integration contract and engine acceptance criteria, with explicit campaign decision gate.
- Source packaging checks; no game assets or compiled GSC included.
- Actual game execution remains unverified.

## 2.0.0 — Prototype Stabilization

- Retain dedicated saved settings when all participants leave; repair damaged or missing primary saves after backup recovery.
- Strict JSON decoding and welcome validation; reconnect budget resets only after a stable interval.
- Wait for a lobby snapshot before enabling session controls; prevent report export into the scanned installation directory even after the selection changes.
- Three regression tests, updated documentation and Windows x64 artifact configuration.
- Still a standalone local diagnostic/network prototype, not an integrated campaign mod.

## 1.9.0 — Session Persistence

- Opt-in dedicated settings snapshots with schema and SHA-256 integrity check, atomic file replacement and previous valid backup.
- Autosave of changed settings and restore on startup or empty-server local command.
- Bounded anonymous connection history in memory, separate existing server config.
- Eight new tests and updated Windows packaging.
- No player identity, campaign progress or runtime game integration.

## 1.8.0 — Network Reliability

- Heartbeat, monotonic round-trip measurement, bounded response timeout.
- Guest launcher retries unexpected disconnects and refreshes the current shared snapshot with a new identity.
- Manual disconnect cancels retries; server ownership and loopback scope unchanged.
- Four regression tests; Windows artifact version updated to 1.8.0.
- No original game runtime integration or persistent identity restoration.

## 1.7.0 — Windows Validation Build

- Windows x64 package job gated on six CI matrix checks.
- ZIP with explicit file allowlist, compiled read-only C++ probe and SHA-256 manifest.
- Extracted-package diagnostic smoke test using synthetic inputs and import checks.
- Windows validation instructions; Python 3.10+ remains required.
- No game integration, original game files or public GitHub Release.

## 1.6.0 — Diagnostic & Integration Testing

- Bounded per-scan diagnostic journal, structured failure report and validation summary.
- Scrollable GUI report and existing local JSON export integration.
- Six Python regression tests and one conditional full-pipeline CTest using the compiled helper and synthetic fixtures.
- Protocol and helper version 1.6.0. No actual game integration or release binary.

## 1.5.0 — Installation Validation

- Validate installation report schema, fingerprints, directory metadata and optional native cross-check.
- Detect missing metadata, inconsistent file size/header/presence and malformed reports.
- Launcher and JSON export integrate validation summary; CLI supports offline report review.
- Ten regression tests; protocol and native helper 1.5.0.
- No real installation verified, no runtime integration and no registry profiles added.

## 1.4.0 — Engine Adapter Architecture

- Unified read-only diagnostic adapter interface, lifecycle manager and capability monitor.
- Ordered bounded diagnostic events and optional native fallback.
- Launcher and JSON export integrate adapter status.
- Eight regression tests; protocol and native helper 1.4.0.
- No game runtime integration or verified engine support.

## 1.3.0 — Native Bridge Foundation

- Versioned JSON capability and read-only inventory messages from the C++ probe.
- Optional Python subprocess adapter, strict response checks, timeout and missing-helper handling.
- GUI diagnostics and report include native status and available file-version resources.
- Six Python regression tests, one native capability check and one conditional cross-language CTest integration check.
- Protocol 1.3.0; no original game process integration or release binary.

## 1.2.0 — Engine Compatibility Layer

- Diagnostic adapter interface and strictly validated, versioned inventory fingerprint registry (empty by default).
- Fail-closed assessment of incomplete, unknown, malformed or matching inventories.
- GUI and JSON report show assessment without claiming runtime compatibility.
- Seven synthetic regression tests; protocol and native version 1.2.0.
- No engine runtime adapter, game integration or verified game profiles.

## 1.1.0 — Installation & Compatibility

- Read-only local installation inventory with bounded SHA-256 hashing and basic PE header indicators.
- Background GUI scan and opt-in JSON export without full installation paths.
- CLI inventory mode and five synthetic regression tests.
- Protocol and native banner updated to 1.1.0; 1.0.0 CI success recorded.
- No verified game runtime integration or compatible-build allowlist.

## 1.0.0 — Cooperative Prototype Release (source)

- Unified version 1.0.0 across local protocol, CMake and native diagnostic banner.
- Windows start scripts for GUI and local dedicated server.
- First source release documentation, installation steps and known limitations.
- Previous 0.9.0 CI completed successfully in all six configurations; 1.0.0 validation pending at the time of commit.
- No game integration, compiled release binary, LAN or Internet support.

## 0.9.0 — Stability & Testing

- Strict JSON framing and preferences validation; preserve disconnect notification on full client event queue.
- Automatic map confirmation timeout and console client acknowledgement.
- Dedicated listener shutdown reordered to close active connections first.
- Updated diagnostic version and MinGW Unicode entry point.
- Four regression tests and cross-platform validation workflow; results must be checked separately.
- No gameplay integration or release build.

## 0.8.0 — Dedicated Server

- Independent loopback-only dedicated server process for the abstract canvas.
- Validated JSON settings: port, capacity (2–4), rotating log file.
- Local console status/help/stop, connection counters and bounded shutdown.
- Four additional tests; protocol 0.8.0.
- No game runtime integration, remote administration or release build.

## 0.7.0 — Cooperative Interface

- Seven tabs: Home, Lobby, Canvas, Maps, Settings, Diagnostics, Log.
- Embedded abstract canvas shares the launcher connection and participant ID.
- Saved nickname, port, directory and interface palette; read-only filename/size checks.
- Four preference/diagnostic tests added; protocol 0.7.0.
- No game runtime integration, executable build or release.

## 0.6.0 — Map Synchronization

- Three deterministic abstract canvas layouts and shared decorative geometry.
- Host-only map selection, generation and layout fingerprint confirmation barrier.
- Cancellation, membership changes and coordinate reset on committed transition.
- GUI controls and four additional tests; protocol 0.6.0.
- Local-only prototype; no original game map loading or release build.

## 0.5.0 — Shared Session State

- Revisioned server-owned title, canvas theme, host role and waiting/active phase.
- Host-only settings and phase transitions; readiness validation and reset.
- Logical host reassignment and full snapshot on join or explicit refresh.
- Launcher session controls and shared canvas theme selection.
- Three unit tests and one integration test added; protocol 0.5.0.
- Local-only demo; no game integration, persistent identities, server migration or release build.

## 0.4.0 — Player Synchronization (abstract canvas)

- Separate local 2D shared marker canvas and observer subscription.
- Server-owned bounded coordinates, heading and monotonically increasing movement sequence.
- Revisioned snapshots, rate limiting, disconnect cleanup, and client-side interpolation.
- Four marker unit tests and one two-client integration test added; protocol 0.4.0.
- No gameplay integration, executable build or release.

## 0.3.0 — Native Engine Integration (foundation)

- C++17 read-only installation metadata probe and CMake project.
- Single-player and multiplayer executable presence, size, basic PE32 header, and Windows version resource reporting.
- Synthetic fixture checks and CTest configuration.
- Native developer documentation; protocol version bumped to 0.3.0.
- No runtime integration, compiled release or verified engine compatibility.

## 0.2.0 — Cooperative Lobby

- Graphical Tkinter local session manager with host/join controls.
- Participant table, ready status, connection check and timestamped log.
- Input validation, startup and handshake timeouts, worker-thread event queue.
- Local server subprocess lifecycle management.
- Three new validation tests; matching protocol version required.
- No game integration, executable build or release.

## 0.1.0 — Network Foundation

- Standalone local TCP lobby (up to four clients).
- Participant IDs, ready states, protocol version checks and disconnect handling.
- Five local automated tests.
- No game integration or release build yet.
