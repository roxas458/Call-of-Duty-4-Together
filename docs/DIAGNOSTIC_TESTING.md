# Diagnostic testing

Run `py -3 -m unittest discover -v` and the existing CMake/CTest validation. When Python is found, the diagnostic_pipeline CTest checks the actual project-built helper against temporary synthetic files through inventory, bridge, validation and journal layers. No game files are required. The journal is per scan, bounded to 32 entries; adapter events are copied after scanning, so their elapsed times represent collection time rather than precise execution timing. No automatic uploads or persistent diagnostic log files. Use the GUI export for local reports. Failure reports use a fixed code rather than raw exception text.

Manual Windows checklist: open Diagnostics, scan a chosen legitimate installation, verify scrollable output and JSON export, check behavior with the helper absent or mismatched, and review the report before sharing. Real installation and runtime compatibility remain unverified.
