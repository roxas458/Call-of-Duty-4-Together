# IW3 shared-state proof of concept (2.1.0)

This is an original GSC module for a private multiplayer developer test map, not a single-player campaign mod. It tests a single server-owned revision counter and broadcasts the same value to all connected clients every five seconds. It contains no gameplay changes. The stock PC SDK and a legal local installation are required for an actual game test; neither is included in this repository.

## Developer integration contract

Use your own existing SDK test-map project. Place the supplied module at the virtual script path cod4t_probe.gsc in the test mod's script source tree and include it in that mod's build inputs according to your SDK configuration. From the test map's existing initialization function, invoke cod4t_probe::init() once after the map's normal initialization. Do not replace stock scripts or edit game archives. The probe guards against duplicate startup and stops on the documented game-ended notification. There is deliberately no automatically generated mod.ff: it requires the original tools and locally owned assets.

The module is independent of the Python network prototype. This is a feasibility check, not an engine bridge.

## Acceptance criteria

- The SDK compiles the original script with no unresolved functions.
- The private test map loads normally.
- Two clients connected to the same test server display the same shared revision.
- A newly joined client receives the next published revision, without a separate counter.
- Restarting the map initializes a new counter.
- No changes to the original installation or stock scripts.

Record the actual SDK/game version and any compile or runtime errors. Until these criteria are observed, status is UNVERIFIED. CI checks the source package only, not GSC compilation or execution.

## Campaign decision gate

The original single-player executable does not expose a verified second-player session through this module. Multiplayer success only verifies GSC execution and shared display state. Before claiming campaign support, validate the SDK's actual supported session and level interfaces and the availability of licensed level source. If unsupported, scope the project to a custom cooperative test environment rather than claim original campaign compatibility.

## References

- CoD4 modding handbook: https://wiki.zeroy.com/index.php?title=Call_of_Duty_4:_CoD_Script_Handbook
- CoD4x scripting guide (separate community multiplayer server, not proof of stock support): https://github.com/callofduty4x/CoD4x_Server/blob/master/scriptdocumentation/ScriptingGuide.md
