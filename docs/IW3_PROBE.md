# IW3 shared session feasibility (2.3.0)

Original read-only GSC source for a private multiplayer developer test map. A single level-owned revision and aggregate participant count are published when the count changes or every five sampling ticks. The module reads the multiplayer framework's level.players array only after it exists; it does not create players, change gameplay, send data outside the engine, or replace stock code. Aggregate count changes are sampled, not an exact event log: simultaneous joins/leaves can leave the count unchanged. The array's membership semantics need verification in the actual game.

## Neutral shared world experiment

A level-owned world revision and logical indicator index (0, 1, 2) are included in every full display snapshot. The index advances in a fixed cycle after five sampling ticks without an intervening publication. Membership changes cause a fresh full snapshot; a new participant can observe the next publication without maintaining earlier state. These are logical values, not physical map entities; no world-object replication or gameplay integration is claimed.

For manual verification, copy the exact displayed COD4T lines separately from two clients during the same map run. Run `py -3 iw3_trace.py client-a.txt client-b.txt` to compare overlapping publication revisions. A match means those provided lines agree; no_overlap is inconclusive, mismatch indicates conflicting data. Do not mix map restarts or include other log text. The tool does not authenticate recordings or prove actual game execution.

## Developer integration contract

Use your own existing SDK test-map project and legal local installation. Place cod4t_probe.gsc at its virtual script path in the test mod's source tree and include it in that project's normal build inputs. Call cod4t_probe::init() once after the map and multiplayer framework initialization. Duplicate initialization is guarded. If level.players is absent, the monitor waits without emitting a fabricated zero. The game-ended notification is intended to stop the thread. No compiled mod.ff, original assets or stock scripts are included. The module is independent of the Python network prototype.

## Acceptance criteria

- SDK compiles the original module without unresolved functions.
- Private test map starts normally; duplicate init creates no duplicate stream.
- Two clients see identical revision and aggregate count at the next publication.
- Joining or leaving changes the count on a subsequent sample when membership changes.
- A replacement participant and an observer are checked separately to document the array's membership semantics.
- Restarting the map resets both revisions and initializes exactly one stream.
- Both clients see the same logical indicator and world revision; a late participant sees the complete next snapshot.
- Record overlapping display lines and compare them with iw3_trace.py.
- No changes to original game files or gameplay.

Record actual game/SDK version, observations and compiler errors. All engine criteria are currently UNVERIFIED. CI checks source presence and packaging, not GSC compilation or execution.

## Campaign decision gate

This experiment observes an already-existing multiplayer session; it does not create a second campaign player or bridge to the Python prototype. Multiplayer success alone cannot establish single-player campaign compatibility. Verify actual supported session and level interfaces and licensed level source availability before making campaign claims.

## References

- Multiplayer script event examples: https://github.com/volkv/CoD4-Default-GSC-Scripts/blob/master/maps/mp/gametypes/_gameobjects.gsc
- Multiplayer utility examples using level.players: https://github.com/dan2k3k4/bp-cod4/blob/master/maps/mp/_utility.gsc
- Community server scripting guide (separate CoD4x implementation): https://github.com/callofduty4x/CoD4x_Server/blob/master/scriptdocumentation/ScriptingGuide.md

For structured evidence review of the unchanged script in 2.4.0, see [Level Compatibility](LEVEL_COMPATIBILITY.md).
