# Standalone canvas recovery regression tests

This release incorporates three localhost-only integration tests. They exercise abrupt TCP disconnection, observer cleanup, host succession, a new identity on rejoin, and fresh geometric marker state. A second test verifies that a departed participant's layout acknowledgement is removed and a new connection must acknowledge independently before the abstract layout changes.

A third test performs 24 sequential guest connection cycles, alternating abrupt and orderly disconnects; checks snapshot agreement, unique connection identity, host continuity, ping replies, and final cleanup. These are short local regression cycles, not a long-duration soak test.

The recovery branch passed all eight jobs (https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47603252931). Validate the final version-aligned release separately.

Run with `python -m unittest test_session_recovery -v`. The normal Validation workflow also discovers these tests. No production networking changes, original game files, engine hooks, or gameplay integration are introduced. A fresh identity is intentional; the test does not claim persistent identity recovery. The tests do not establish IW3 runtime compatibility.
