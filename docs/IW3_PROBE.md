# IW3 shared session feasibility (2.2.0)

Original read-only GSC source for a private multiplayer developer test map. A single level-owned revision and aggregate participant count are published when the count changes or every five sampling ticks. The module reads the multiplayer framework's level.players array only after it exists; it does not create players, change gameplay, send data outside the engine, or replace stock code. Aggregate count changes are sampled, not an exact event log: simultaneous joins/leaves can leave the count unchanged. The array's membership semantics need verification in the actual game.

## Developer integration contract

Use your own existing SDK test-map project and legal local installation. Place cod4t_probe.gsc at its virtual script path in the test mod's source tree and include it in that project's normal build inputs. Call cod4t_probe::init() once after the map and multiplayer framework initialization. Duplicate initialization is guarded. If level.players is absent, the monitor waits without emitting a fabricated zero. The game-ended notification is intended to stop the thread. No compiled mod.ff, original assets or stock scripts are included. The module is independent of the Python network prototype.

## Acceptance criteria

- SDK compiles the original module without unresolved functions.
- Private test map starts normally; duplicate init creates no duplicate stream.
- Two clients see identical revision and aggregate count at the next publication.
- Joining or leaving changes the count on a subsequent sample when membership changes.
- A replacement participant and an observer are checked separately to document the array's membership semantics.
- Restarting the map resets the revision and initializes exactly one stream.
- No changes to original game files or gameplay.

Record actual game/SDK version, observations and compiler errors. All engine criteria are currently UNVERIFIED. CI checks source presence and packaging, not GSC compilation or execution.

## Campaign decision gate

This experiment observes an already-existing multiplayer session; it does not create a second campaign player or bridge to the Python prototype. Multiplayer success alone cannot establish single-player campaign compatibility. Verify actual supported session and level interfaces and licensed level source availability before making campaign claims.

## References

- Multiplayer script event examples: https://github.com/volkv/CoD4-Default-GSC-Scripts/blob/master/maps/mp/gametypes/_gameobjects.gsc
- Multiplayer utility examples using level.players: https://github.com/dan2k3k4/bp-cod4/blob/master/maps/mp/_utility.gsc
- Community server scripting guide (separate CoD4x implementation): https://github.com/callofduty4x/CoD4x_Server/blob/master/scriptdocumentation/ScriptingGuide.md
