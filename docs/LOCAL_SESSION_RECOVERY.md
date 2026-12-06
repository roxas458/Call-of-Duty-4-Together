# Standalone canvas recovery regression tests

This isolated branch adds two localhost-only integration tests. They exercise abrupt TCP disconnection, observer cleanup, host succession, a new identity on rejoin, and fresh geometric marker state. A second test verifies that a departed participant's layout acknowledgement is removed and a new connection must acknowledge independently before the abstract layout changes.

Run with `python -m unittest test_session_recovery -v`. The normal Validation workflow also discovers these tests. No production networking changes, original game files, engine hooks, or gameplay integration are introduced. A fresh identity is intentional; the test does not claim persistent identity recovery. The tests do not establish IW3 runtime compatibility.
