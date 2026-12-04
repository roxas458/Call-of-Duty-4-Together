# Native Bridge Foundation

The bridge runs the separately built project helper, not any original game executable. It uses `--bridge-info` followed by `--json <installation-directory>` with schema 1 and matching COD4T version. JSON reports contain expected filenames, header flags, file sizes and Windows file version resources, when present. Runtime compatibility remains unverified.

Build using CMake into build/native (see NATIVE.md); the GUI looks for the optional helper in build/native/Release and build/native. If it is absent or fails, Python installation diagnostics remain available. No game files are changed. Only use a helper built from trusted project sources. Timeout is five seconds per invocation; returned JSON is checked for size and schema. No runtime engine communication is implemented.

CTest includes a cross-language test when Python 3.10+ is found; it uses only synthetic files. Manual Windows GUI validation remains required.
