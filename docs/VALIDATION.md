# Validation checklist

For 2.0.0 verify primary repair after backup recovery, retention of saved settings across an empty dedicated lobby, strict handshake behavior and Windows artifact packaging. Manual GUI and real installation checks remain required.

For 1.9.0 verify opt-in settings snapshots, checksum rejection, valid backup fallback, unchanged write suppression, empty-lobby restore and restart. Windows archive includes the persistence module. Manual real installation validation remains outstanding.

For 1.7.0 confirm all six matrix jobs and the Windows package job pass; download the ZIP artifact only after successful packaging. The extracted-package smoke test verifies the actual native helper on synthetic metadata. Manual desktop and real installation verification are still required.

For 1.6.0 verify bounded event retention, structured error export, native fallback and discrepancy reporting, and the real-helper synthetic pipeline CTest. Verify the scrollable Windows GUI manually. No runtime engine testing is implied.

Version 1.4.0 [CI succeeded](https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47442129371). For 1.5.0 verify completeness checks, malformed reports, cross-check discrepancies, optional native fallback and bounded report import. Real installation verification requires a user-provided diagnostic report; it has not been performed.

Version 1.3.0 [CI succeeded](https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47441763613). For 1.4.0 verify adapter lifecycle, ordered events, missing-helper fallback, primary failure and exported monitoring data. Manual GUI verification remains outstanding.

For 1.3.0, verify native capability/version mismatch handling, timeout, missing helper fallback, and CTest cross-language JSON exchange on synthetic fixtures. A compiled helper and Python 3.10+ are required for the conditional integration test.

For 1.2.0, verify that the empty registry produces unknown_build for complete synthetic inventories, malformed registries fail closed, exact matching fingerprints never claim runtime compatibility, and the GUI displays the assessment. Real installation and manual GUI verification remain outstanding.

Version 1.0.0 commit 31b0aa2bdc3a0e6ae90be927dca2e9cd7edd5e6e: [CI success](https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47440880267). For 1.1.0, verify the installation inventory against synthetic fixtures and a user-selected legitimate installation; verify no files are modified and the export contains no installation path. Compatibility remains unverified.

Previous commit 90fa4932b1049d9b8f6fa5439b2fe13f74787cc8 (0.9.0): all six jobs passed in [GitHub Actions run 47440448489](https://github.com/roxas458/Call-of-Duty-4-Together/actions/runs/47440448489). This does not certify a later commit or the graphical application.

- Run Python unittest discovery; record failures, not just test count.
- Compile native probe and run CTest on Windows and Ubuntu (synthetic inputs only).
- Manual Windows UI: start two launchers, join local session, verify readiness, host change, canvas updates, layout selection, disconnect, preferences, and installation file presence check.
- Dedicated terminal: start separately, connect locally, run status, stop; confirm clients close.
- Verify map confirmation timeout using a client that does not acknowledge.
- No actual game integration or LAN/internet support. Review 1.0.0 CI and manual smoke checks before marking a release verified.

For 2.5.0 verify the separate SDK source kit, reproducibility, manifest checks and blank evidence record. All runtime checks remain unverified.
