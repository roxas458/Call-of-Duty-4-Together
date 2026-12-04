# COD4T 1.0.0 — Cooperative Prototype Release

First source-only release of the standalone local cooperative prototype.

## Included
- Graphical launcher with seven tabs, local session management and saved preferences.
- Up to four local participants; ready state and logical host transfer.
- Shared abstract canvas, three decorative layouts, coordinated transitions.
- Independent loopback-only server with JSON configuration, logging and local console.
- Read-only installation metadata checks and optional C++17 diagnostic source.
- 33 Python tests, two CTest checks and six CI configurations.

## Start
Extract the archive into a separate directory, install Python 3.10+ with Tkinter if needed, and run Start-COD4T.cmd on Windows. Create a session in Lobby and open a second launcher on the same PC. Join using the same port. Use Canvas to view the shared abstract scene. For an independent server, run Start-Dedicated.cmd and join instead of creating a session.

## Limitations
This is not a playable Call of Duty 4 cooperative mod. No integration with IW3, original maps, campaign progress, LAN or internet multiplayer, or original game content. No compiled executable included. The native probe does not establish runtime compatibility. Manual Windows GUI testing is still required.

## Verification
Version 0.9.0 passed all six CI jobs (run 47440448489). Check the validation result for the 1.0.0 commit independently before publishing it as tested. No release tag or GitHub Release is created by these source changes.
