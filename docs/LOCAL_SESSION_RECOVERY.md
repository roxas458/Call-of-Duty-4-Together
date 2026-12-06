# Standalone canvas recovery regression tests

This release incorporates three localhost-only integration tests. They exercise abrupt TCP disconnection, observer cleanup, host succession, a new identity on rejoin, and fresh geometric marker state. A second test verifies that a departed participant's layout acknowledgement is removed and a new connection must acknowledge independently before the abstract layout changes.

A third test performs 24 sequential guest connection cycles, alternating abrupt and orderly disconnects; checks snapshot agreement, unique connection identity, host continuity, ping replies, and final cleanup. These are short local regression cycles, not a long-duration soak test.

The recovery branch passed all eight jobs (https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47603252931). Validate the final version-aligned release separately.

Run with `python -m unittest test_session_recovery -v`. The normal Validation workflow also discovers these tests. No production networking changes, original game files, engine hooks, or gameplay integration are introduced. A fresh identity is intentional; the test does not claim persistent identity recovery. The tests do not establish IW3 runtime compatibility.

## 2.6.1 final validation — 2026-12-06

The final version-aligned CI run 47604116544 completed all eight jobs successfully, including 122 Python tests and the Windows package checks: https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47604116544.

The tester reported successful launch and local connection of two Windows GUI instances. User-provided screenshots showed two instances of the 2.6.1 Canvas tab with two distinct named markers and matching relative positions after movement. This is a reported local GUI smoke test and visual evidence of shared geometric state; it is not a measurement of latency, remote connectivity, or original engine execution. Screenshots are not included in this repository.

The local prototype validation milestone is complete within this scope. Separately, neutral GSC syntax and raw asset packaging were validated in experimental branches, but neither proves IW3 runtime integration. The remaining engine decision gate is still unverified. No new gameplay or engine functionality is introduced by this documentation update; the version remains 2.6.1.
