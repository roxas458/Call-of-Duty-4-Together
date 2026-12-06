# COD4T 2.6.0 — Windows validation package

The GitHub Actions Validation workflow builds the x64 read-only probe and packages it together with the Python launcher, dedicated server and diagnostic modules. Packaging runs only after the Python and native matrix jobs succeed. The archive is verified against its SHA-256 manifest and extracted for a synthetic diagnostic smoke test. It is an Actions artifact, not a GitHub Release.

Requirements: 64-bit Windows, Python 3.10+ with Tkinter and Python Launcher. The archive contains the compiled C++ helper but not a bundled Python interpreter. Extract into a separate directory, not into the game directory.

1. Run Start-COD4T.cmd.
2. Open Diagnostics, select the existing installation directory, and choose Scan installation.
3. Review the report and export JSON outside the game directory if desired.
4. To check the local prototype, open a second launcher on the same PC and join the same local port.
5. For a separate local server use Start-Dedicated.cmd.

No game is launched or modified. No original campaign, LAN, Internet play or runtime integration is included. Real Windows GUI behavior and actual installation compatibility remain unverified. Report metadata is not proof of authenticity or support.

The archive includes an experimental GSC source module. It is not compiled by the validation workflow. See IW3_PROBE.md for the separate SDK test.

For a later manual developer-map test, iw3_trace.py compares exact captured display lines from two clients in one map run.

The offline level evidence review is documented in LEVEL_COMPATIBILITY.md. It does not validate game runtime compatibility.

For SDK testing use the separate SDK-Feasibility artifact; see ALPHA_PREPARATION.md in that kit.
