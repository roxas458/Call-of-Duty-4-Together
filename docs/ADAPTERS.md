# Diagnostic adapter architecture

AdapterManager coordinates two read-only components: PythonAdapter (inventory, SHA-256, profile assessment) and NativeAdapter (optional project-built metadata probe). Each scan has independent lifecycle state: idle, running, ready, unavailable, timeout or error. Overall state is complete, degraded or error. Ready means the diagnostic component returned a report, not that game files are valid or that the game is supported. Events contain sequence numbers, adapter identifiers and states; no installation path. The monitor exposes declared and available diagnostic capabilities. An optional failure does not invalidate Python inventory. A primary failure stops the scan. Use a new manager for each scan.

The GUI runs the manager in its existing background worker. All runtime engine functions remain unimplemented; runtime_integration is always false. Tests use synthetic inputs and mocked optional probes only.
