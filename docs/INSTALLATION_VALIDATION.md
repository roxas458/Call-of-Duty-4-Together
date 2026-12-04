# Installation Validation

1. Start the existing launcher on Windows using Start-COD4T.cmd and Python 3.10+ with Tkinter.
2. In Diagnostics, select a legitimate local game installation and choose Scan installation.
3. Export JSON report outside the game directory. Review before sharing. Only metadata and fingerprints are intended for export, not game binaries or installation paths.
4. If the optional native helper has not been built from trusted project sources, validation reports metadata_only or incomplete. This is expected. Native checks compare presence, readability, size and basic header indicators only.

Status values: metadata_consistent, metadata_only, incomplete, discrepancy, invalid_report. A report supplied by a user is not authenticated. No status certifies engine runtime compatibility. The compatibility registry remains empty until real evidence has been reviewed. Do not treat synthetic tests as real installation verification.

For developers, follow NATIVE.md to build the optional diagnostic helper. Its version must match the launcher. Offline validation: `py -3 installation_validation.py --report <file>`.
