# Compatibility layer

`DiagnosticAdapter.inspect(folder)` returns a read-only inventory. `InstallationAdapter` is the only production adapter. `assess` compares both expected file fingerprints and basic architecture indicators to a local versioned registry. A profile identifies a previously recorded inventory only. The registry ships empty and synthetic test fingerprints are never installed as production profiles.

Status values: invalid_inventory, incomplete, unexpected_header, unknown_build, inventory_match, registry_unavailable. All statuses retain runtime_compatibility=unverified. No executable loading, runtime integration or game changes are implemented.

Before adding a real profile, review a legitimate local installation inventory and document its provenance. Never infer engine support from a matching hash. The GUI exports a local JSON report only on user request. No game binaries are required for automated tests.
