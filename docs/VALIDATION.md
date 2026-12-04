# Validation checklist

- Run Python unittest discovery; record failures, not just test count.
- Compile native probe and run CTest on Windows and Ubuntu (synthetic inputs only).
- Manual Windows UI: start two launchers, join local session, verify readiness, host change, canvas updates, layout selection, disconnect, preferences, and installation file presence check.
- Dedicated terminal: start separately, connect locally, run status, stop; confirm clients close.
- Verify map confirmation timeout using a client that does not acknowledge.
- No actual game integration or LAN/internet support. No release until verification results are reviewed.
