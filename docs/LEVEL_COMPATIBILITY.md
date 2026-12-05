# Level Compatibility — 2.4.0

This release adds an offline evidence review for a private SDK developer map, not a port of an original campaign level. The original GSC display source remains unchanged. The available interface and real map execution are not verified.

Generate a blank evidence record with `py -3 iw3_level_review.py --template > level-review.json`. It includes the SHA-256 of the current original GSC source, game and SDK version labels, a developer map label, and six observations initially marked untested. Use only a separately owned developer test project and follow IW3_PROBE.md. Record actual observations (pass, fail, untested); do not mark a check passed based on CI alone. Capture two separate client display traces from the same map run. Run `py -3 iw3_level_review.py --review level-review.json --left client-a.txt --right client-b.txt`.

Results: source_mismatch, review_failed, evidence_incomplete, reported_test_consistent. The last status requires all six reported checks, metadata, matching source digest and at least two overlapping consistent snapshot revisions. These are self-reported observations and unauthenticated text, not proof of actual game execution.

Decision gate: do not label this a campaign alpha until there is actual verified in-engine functionality and evidence of compatible session and level interfaces. No original maps, compiled game scripts or game assets are shipped. No changes to the game installation. The existing network prototype remains separate.
