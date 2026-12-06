# SDK-less neutral raw asset experiment

Isolated feasibility experiment using OpenAssetTools at pinned revision 65ecd2256b9d056013f157a84c176872f040b29e. CI builds the open-source tools and attempts to package only the project's existing original neutral GSC display source as an IW3 raw asset. The toolchain is external and its build may fail; no original game data or official SDK is required for this attempt. A successful link demonstrates asset packaging only, not GSC compilation, automatic script initialization, game compatibility or campaign co-op. The output is not an installable mod. Do not copy it into the original game directory. Main remains unchanged.

References: https://openassettools.dev/reference/zone-file.html and https://openassettools.dev/guide/folder-structure.html.

## Verified packaging milestone — 2026-12-06

Successful experimental CI run: https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47599908615 (commit 8a7fe8337fb2541fbce56a77a534813d365b027c).

The pinned OpenAssetTools build with local portability fixes completed. The Linker produced the neutral raw asset FastFile, the Unlinker recognized the IW3 zone and reported zero warnings and zero errors, and the recovered GSC matched the original byte for byte. Both source SHA-256 values were c098f5028dff23e1576c97bca6b2a8185d1d9f6c67acddbc44881eb53bbab596. The CI artifact is 15966478660; it has limited retention. The ordinary Validation workflow 47599908650 also succeeded.

## Decision gate

Packaging and syntax checks are demonstrated; original IW3 runtime execution remains unverified. A further packaging iteration does not establish runtime integration. The experiment contains only a neutral display script, not a playable campaign, multiplayer modification, or installable game mod. Do not mark the cooperative alpha complete. A real licensed runtime and a suitable neutral developer test environment would be needed to establish engine execution; neither is available in this CI environment. The stable main branch remains unchanged. No game files need to be downloaded or modified for the completed offline checks.

## Local baseline compatibility observations — 2026-12-06

User-provided screenshots show the multiplayer menu reporting version 1.7.568 and the Mods menu listing ModWarfare. The user reports that selecting the existing ModWarfare entry and launching it returned to the main menu without an error. This records a stock installation baseline, not an independently witnessed automated runtime test. No screenshot or personal installation path is published here.

| Observation | Evidence | Result |
| --- | --- | --- |
| Multiplayer main menu startup | User screenshot | Observed |
| Multiplayer version label | User screenshot | 1.7.568 |
| Existing ModWarfare listing | User screenshot | Observed |
| Existing ModWarfare launch | User report | Reported no error |
| COD4T raw asset loading in IW3 | None | Untested |
| COD4T GSC execution | None | Untested |

Runtime compatibility status: baseline_observed_only. The successful offline archive round-trip remains separate evidence. No new game package is installed or loaded, and neither runtime integration nor campaign compatibility has been established. Further neutral runtime testing requires an appropriate developer test environment; the menu observations alone do not satisfy that requirement.
